"""Command-line runner for the ADK agent.

  .venv\Scripts\python run_agent.py 1          # Q1  worst on-time airports (Databricks, needs DATABRICKS_* env vars)
  .venv\Scripts\python run_agent.py 2          # Q2  hydraulic faults (PostgreSQL)
  .venv\Scripts\python run_agent.py 3          # Q3  answered from Context Center only (no SQL)
  .venv\Scripts\python run_agent.py "any question"
"""
import asyncio
import sys

from google.adk.runners import InMemoryRunner
from google.genai import types

from airline_agent.agent import root_agent

QUESTIONS = {
    "1": "Which destination airports had the worst on-time performance in November 2026? Present it as the reporting guidance says.",
    "2": "Which aircraft had the most hydraulic faults, and which manual section applies?",
    "3": "What counts as an on-time arrival, what is the target, and how should I present it in a report?",
}


async def main(question: str):
    runner = InMemoryRunner(agent=root_agent, app_name="airline_demo")
    session = await runner.session_service.create_session(app_name="airline_demo", user_id="demo")
    print("QUESTION:", question, "\n")
    async for ev in runner.run_async(user_id="demo", session_id=session.id,
                                     new_message=types.Content(role="user", parts=[types.Part(text=question)])):
        for part in (ev.content.parts if ev.content else []):
            if part.function_call:
                print(f"  -> tool {part.function_call.name}({str(dict(part.function_call.args))[:110]})")
            elif part.text and ev.is_final_response():
                print("\nANSWER:\n" + part.text)
    await root_agent.tools[0].close()


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else "3"
    asyncio.run(main(QUESTIONS.get(arg, arg)))
