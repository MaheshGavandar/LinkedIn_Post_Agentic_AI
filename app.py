"""Animated web dashboard for the LinkedIn multi-agent crew.

Hooks into CrewAI's event bus and streams live events (agent start/finish,
tool usage, token-by-token "thinking", final result) to the browser via SSE.
"""
import os
import sys
import json
import queue
import threading

from dotenv import load_dotenv
from flask import Flask, Response, render_template, jsonify

load_dotenv()

# Windows console emoji safety (CrewAI's default logger prints emoji).
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass

from crewai.events import (
    BaseEventListener,
    CrewKickoffStartedEvent,
    CrewKickoffCompletedEvent,
    AgentExecutionStartedEvent,
    AgentExecutionCompletedEvent,
    ToolUsageStartedEvent,
    ToolUsageFinishedEvent,
    LLMStreamChunkEvent,
)
from crew import build_crew

# ---------------------------------------------------------------------------
# Event plumbing: a global queue the SSE endpoint drains.
# ---------------------------------------------------------------------------
EVENTS: "queue.Queue[dict]" = queue.Queue()
_state = {"running": False, "current_role": None}


def push(event: dict) -> None:
    EVENTS.put(event)


class DashboardListener(BaseEventListener):
    """Translates CrewAI events into simple dicts for the frontend."""

    def setup_listeners(self, bus):
        @bus.on(CrewKickoffStartedEvent)
        def _(source, event):
            push({"type": "crew_start"})

        @bus.on(AgentExecutionStartedEvent)
        def _(source, event):
            role = getattr(event.agent, "role", "Agent")
            _state["current_role"] = role
            push({"type": "agent_start", "role": role})

        @bus.on(LLMStreamChunkEvent)
        def _(source, event):
            push({
                "type": "chunk",
                "role": _state["current_role"],
                "chunk": event.chunk,
            })

        @bus.on(AgentExecutionCompletedEvent)
        def _(source, event):
            role = getattr(event.agent, "role", "Agent")
            push({"type": "agent_done", "role": role, "output": event.output})

        @bus.on(ToolUsageStartedEvent)
        def _(source, event):
            push({
                "type": "tool_start",
                "role": event.agent_role or _state["current_role"],
                "tool": event.tool_name,
            })

        @bus.on(ToolUsageFinishedEvent)
        def _(source, event):
            push({
                "type": "tool_done",
                "role": event.agent_role or _state["current_role"],
                "tool": event.tool_name,
                "output": str(event.output),
            })

        @bus.on(CrewKickoffCompletedEvent)
        def _(source, event):
            push({"type": "crew_done", "output": str(event.output)})


# Register once on import.
DashboardListener()

app = Flask(__name__)


@app.route("/")
def index():
    agents = [
        {"id": "researcher", "role": "AI News Researcher",
         "name": "AI News Researcher", "icon": "🔍",
         "desc": "Fetches today's AI news"},
        {"id": "writer", "role": "LinkedIn Writer",
         "name": "Writer", "icon": "✍️",
         "desc": "Drafts the post"},
        {"id": "editor", "role": "Editor & Publisher",
         "name": "Editor & Publisher", "icon": "🚀",
         "desc": "Polishes & publishes"},
    ]
    return render_template("index.html", agents=agents,
                           theme=os.getenv("POST_THEME", ""))


def _run_crew():
    try:
        build_crew().kickoff()
    except Exception as e:
        push({"type": "error", "message": str(e)})
    finally:
        _state["running"] = False


@app.route("/run", methods=["POST"])
def run():
    if _state["running"]:
        return jsonify({"status": "already_running"}), 409
    # Drain any stale events from a previous run.
    while not EVENTS.empty():
        try:
            EVENTS.get_nowait()
        except queue.Empty:
            break
    _state["running"] = True
    threading.Thread(target=_run_crew, daemon=True).start()
    return jsonify({"status": "started"})


@app.route("/stream")
def stream():
    def gen():
        yield "retry: 2000\n\n"
        while True:
            try:
                ev = EVENTS.get(timeout=15)
                yield f"data: {json.dumps(ev)}\n\n"
            except queue.Empty:
                yield ": keepalive\n\n"  # comment keeps the connection open

    return Response(gen(), mimetype="text/event-stream",
                    headers={"Cache-Control": "no-cache",
                             "X-Accel-Buffering": "no"})


if __name__ == "__main__":
    print("\n  Dashboard:  http://localhost:5000\n")
    app.run(host="127.0.0.1", port=5000, threaded=True, debug=False)
