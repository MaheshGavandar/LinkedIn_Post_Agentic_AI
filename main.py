"""Entry point — run the daily LinkedIn post crew."""
import sys
from datetime import datetime
from dotenv import load_dotenv

# Windows consoles default to cp1252, which can't print CrewAI's emoji logs.
# Force UTF-8 so output (and run.log) stay clean.
for stream in (sys.stdout, sys.stderr):
    try:
        stream.reconfigure(encoding="utf-8")
    except Exception:
        pass

load_dotenv()

from crew import build_crew


def main():
    print(f"\n=== Daily LinkedIn post run: {datetime.now():%Y-%m-%d %H:%M} ===\n")
    result = build_crew().kickoff()
    print("\n=== FINAL RESULT ===\n")
    print(result)


if __name__ == "__main__":
    main()
