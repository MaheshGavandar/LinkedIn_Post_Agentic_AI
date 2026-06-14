"""Defines the multi-agent crew that researches, writes, edits, and publishes
a daily LinkedIn post about the latest AI news (Anthropic/Claude, OpenAI,
LangChain/LangGraph, MCP, agentic AI).
"""
import os
from crewai import Agent, Task, Crew, Process, LLM
from tools import publish_to_linkedin, fetch_ai_news, get_ai_news


def build_llm() -> LLM:
    """Local, free LLM served by Ollama."""
    return LLM(
        model=os.getenv("OLLAMA_MODEL", "ollama/llama3.1"),
        base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
        temperature=0.7,
        stream=True,  # emit LLMStreamChunkEvent so the dashboard can show live "thinking"
    )


def build_crew() -> Crew:
    llm = build_llm()
    theme = os.getenv(
        "POST_THEME",
        "the latest in AI: Claude/Anthropic, OpenAI, LangChain, LangGraph, MCP, agentic AI",
    )

    # Fetch real, current headlines now so the post is grounded in actual news
    # (reliable regardless of how well the local model calls tools).
    news = get_ai_news()

    researcher = Agent(
        role="AI News Researcher",
        goal="Pick the single most interesting, recent AI story to post about today.",
        backstory=(
            "A sharp AI-industry analyst who scans the day's headlines about "
            "Anthropic/Claude, OpenAI, LangChain, LangGraph, MCP and agentic AI, "
            "and zeroes in on the one development worth talking about. "
            "Only uses real, sourced news — never invents facts or statistics."
        ),
        llm=llm,
        tools=[fetch_ai_news],
        verbose=True,
    )

    writer = Agent(
        role="LinkedIn Writer",
        goal="Write an engaging, authentic LinkedIn post about the chosen AI story.",
        backstory=(
            "A tech ghostwriter who explains AI developments in a warm, first-person "
            "professional voice. Avoids hype and clichés. Knows LinkedIn posts do best "
            "with a strong hook, short punchy lines, a clear take, and a question at the end. "
            "Sticks strictly to the facts from the research brief."
        ),
        llm=llm,
        verbose=True,
    )

    editor = Agent(
        role="Editor & Publisher",
        goal="Polish the post, add 3-5 relevant hashtags, then publish it.",
        backstory=(
            "A meticulous editor who keeps posts under 1300 characters, removes fluff, "
            "fixes tone, and then uses the publishing tool to send the final version."
        ),
        llm=llm,
        tools=[publish_to_linkedin],
        verbose=True,
    )

    research_task = Task(
        description=(
            "Here are today's REAL AI headlines:\n\n"
            f"{news}\n\n"
            "From this list, pick ONE story that is the most interesting and relevant to "
            f"an audience following {theme}. "
            "Output a short brief with: the chosen headline, its source and link, and "
            "2-3 bullets on why it matters. Use ONLY facts present in the headline above — "
            "do not invent numbers, quotes, or details."
        ),
        expected_output="A brief naming one real story with source link and why-it-matters bullets.",
        agent=researcher,
    )

    write_task = Task(
        description=(
            "Using the research brief, write a LinkedIn post about that AI story. "
            "Strong first-line hook, 100-220 words, short lines, a clear personal take, "
            "and end with an engaging question. First person, authentic, no buzzword soup. "
            "Stick to the facts in the brief — no invented statistics. No hashtags yet."
        ),
        expected_output="A complete LinkedIn post draft grounded in the real story.",
        agent=writer,
        context=[research_task],
    )

    publish_task = Task(
        description=(
            "Edit the draft for clarity and tone, keep it under 1300 characters, "
            "append 3-5 relevant hashtags (e.g. #AI #Claude #OpenAI #LangChain #AgenticAI), "
            "then call the 'Publish to LinkedIn' tool with the final text. "
            "Report the tool's result."
        ),
        expected_output="The final published post text and the publishing result.",
        agent=editor,
        context=[write_task],
    )

    return Crew(
        agents=[researcher, writer, editor],
        tasks=[research_task, write_task, publish_task],
        process=Process.sequential,
        verbose=True,
    )
