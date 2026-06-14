"""Custom tools for the LinkedIn crew."""
import os
import re
import html
import json
import email.utils
import xml.etree.ElementTree as ET

import requests
from crewai.tools import tool

DEFAULT_TOPICS = (
    "Anthropic Claude, OpenAI, AI news, "
    "LangChain LangGraph, Model Context Protocol MCP, agentic AI"
)
_UA = {"User-Agent": "Mozilla/5.0 (compatible; AgenticAI/1.0)"}


def _strip_html(s: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", s or "")).strip()


def get_ai_news(topics: str = "", per_topic: int = 3, limit: int = 12) -> str:
    """Fetch the latest real AI headlines from Google News RSS (free, no API key).

    Returns a dated, sourced, linked list the agents can build a post on.
    """
    topic_list = [t.strip() for t in (topics or os.getenv("NEWS_TOPICS")
                  or DEFAULT_TOPICS).split(",") if t.strip()]
    items, seen = [], set()

    for topic in topic_list:
        url = ("https://news.google.com/rss/search?q="
               + requests.utils.quote(topic) + "&hl=en-US&gl=US&ceid=US:en")
        try:
            r = requests.get(url, headers=_UA, timeout=20)
            r.raise_for_status()
            root = ET.fromstring(r.content)
            for it in root.findall("./channel/item")[:per_topic]:
                title = (it.findtext("title") or "").strip()
                key = title.lower()
                if not title or key in seen:
                    continue
                seen.add(key)
                pub = it.findtext("pubDate") or ""
                try:
                    dt = email.utils.parsedate_to_datetime(pub)
                except Exception:
                    dt = None
                items.append({
                    "topic": topic,
                    "title": title,
                    "source": (it.findtext("source") or "").strip(),
                    "link": (it.findtext("link") or "").strip(),
                    "date": dt,
                })
        except Exception as e:
            items.append({"topic": topic, "title": f"[could not fetch '{topic}': {e}]",
                          "source": "", "link": "", "date": None})

    items.sort(key=lambda x: x["date"].timestamp() if x["date"] else 0, reverse=True)
    if not items:
        return "No news could be fetched (check your internet connection)."

    lines = ["LATEST AI NEWS (most recent first):"]
    for it in items[:limit]:
        d = it["date"].strftime("%Y-%m-%d") if it["date"] else "n/a"
        src = f" — {it['source']}" if it["source"] else ""
        lines.append(f"- [{it['topic']}] {it['title']}{src} ({d})\n  {it['link']}")
    return "\n".join(lines)


@tool("Fetch latest AI news")
def fetch_ai_news(topics: str = "") -> str:
    """Get today's latest AI news headlines (Anthropic/Claude, OpenAI, LangChain,
    LangGraph, MCP, agentic AI) with sources and links. Use this before writing
    so the post is based on a real, current development."""
    return get_ai_news(topics)


@tool("Publish to LinkedIn")
def publish_to_linkedin(post_text: str) -> str:
    """Publish the final, edited post text to LinkedIn via a Make.com/Buffer webhook.
    Pass the complete post (including hashtags) as `post_text`.
    """
    webhook_url = os.getenv("LINKEDIN_WEBHOOK_URL", "").strip()
    publish = os.getenv("PUBLISH", "false").lower() == "true"

    if not publish:
        return (
            "DRY RUN (PUBLISH=false) — not sent. Post that WOULD be published:\n\n"
            + post_text
        )

    if not webhook_url:
        return "ERROR: PUBLISH=true but LINKEDIN_WEBHOOK_URL is empty. Set it in .env."

    try:
        resp = requests.post(
            webhook_url,
            data=json.dumps({"text": post_text}),
            headers={"Content-Type": "application/json"},
            timeout=30,
        )
        resp.raise_for_status()
        return f"Published successfully. Webhook responded {resp.status_code}: {resp.text[:200]}"
    except requests.RequestException as e:
        return f"ERROR publishing to webhook: {e}"
