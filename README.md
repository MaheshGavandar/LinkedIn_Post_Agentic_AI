# Daily LinkedIn Post — Multi-Agent (CrewAI + Ollama)

A free, multi-agent app that writes and publishes a LinkedIn post every day.

**Agents:** Researcher → Writer → Editor/Publisher (they collaborate in sequence).
**LLM:** local & free via [Ollama](https://ollama.com).
**Posting:** via a Make.com / Buffer webhook (no LinkedIn API approval needed).
**Schedule:** Windows Task Scheduler (Ollama runs locally, so the schedule is local too).

---

## 1. Setup (one time)

```powershell
# from d:\sandbox\Agentic_AI
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Pull a free local model (≈4.7 GB)
ollama pull llama3.1

# Create your config
copy .env.example .env
```

Edit `.env` — at first just leave `PUBLISH=false` so it only prints the post.

## 2. Test it (dry run — nothing is posted)

```powershell
python main.py
```

You'll see the three agents work, then the final post printed at the bottom.

## 3. Watch it live — animated dashboard 🎬

```powershell
.\.venv\Scripts\python.exe app.py
```

Open **http://localhost:5000** and click **▶ Run Agents**. You'll see:

- The three agents light up in sequence (idle → working → done ✓).
- Animated connectors showing work flowing between agents.
- A live "thinking" console per agent (token-by-token streaming).
- A LinkedIn-style **post preview** that types itself out at the end.

Nothing is posted from the dashboard unless `PUBLISH=true` in `.env`.

## 4. Wire up posting (when ready)

1. In **Make.com**, create a scenario:
   - Trigger: **Custom Webhook** → copy its URL.
   - Action: **LinkedIn → Create a Post**, mapping the post text to the webhook's `text` field.
2. Put the webhook URL in `.env` as `LINKEDIN_WEBHOOK_URL`.
3. Set `PUBLISH=true` in `.env`.
4. Run `python main.py` again — now it actually posts.

   (Buffer or Zapier work the same way — any service that accepts a webhook and posts to LinkedIn.)

## 5. Run it daily (Windows Task Scheduler)

1. Open **Task Scheduler** → **Create Basic Task**.
2. Trigger: **Daily**, pick a time (e.g. 9:00 AM).
3. Action: **Start a program** → browse to `run_daily.bat` in this folder.
4. Done. Output is appended to `run.log`.

> Your PC must be on at the scheduled time (Ollama runs locally). If you want it to
> run in the cloud 24/7, switch the LLM to a free cloud one (Gemini/Groq) and use
> GitHub Actions instead — ask and I'll set that up.

## Customize

- **Topic:** edit `POST_THEME` in `.env`.
- **Agent personalities / instructions:** edit `crew.py`.
- **Different model:** `ollama pull <model>` then set `OLLAMA_MODEL` in `.env`.
