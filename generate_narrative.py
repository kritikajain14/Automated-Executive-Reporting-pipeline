"""
generate_narrative.py

Takes the pre-computed KPI numbers from output/kpi_summary.json
and prompts Google Gemini to turn them into an executive-ready summary.

Run with:
    python generate_narrative.py
"""

import importlib
import json
import os


def load_dotenv(*args, **kwargs):
    """Load environment variables from a .env file if python-dotenv is installed."""
    try:
        dotenv = importlib.import_module("dotenv")
        return dotenv.load_dotenv(*args, **kwargs)
    except ModuleNotFoundError:
        return False


def create_gemini_client(api_key):
    """Create the Google Gemini client."""
    try:
        genai_module = importlib.import_module("google.genai")
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            "The 'google-genai' package is required. "
            "Install it with 'pip install google-genai'."
        ) from exc

    return genai_module.Client(api_key=api_key)


def main():
    # Load variables from .env
    load_dotenv()

    # Get Gemini API key
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise RuntimeError(
            "The GEMINI_API_KEY environment variable is required. "
            "Add it to your .env file."
        )

    # Create Gemini client
    client = create_gemini_client(api_key)

    # Load KPI summary
    with open("output/kpi_summary.json", "r", encoding="utf-8") as f:
        kpis = json.load(f)

    SYSTEM_PROMPT = """You are a data analyst writing a weekly executive summary
for a D2C consumer brand's leadership team. You will be given pre-computed
KPI data as JSON.

Rules:

- Only state facts that are directly supported by the numbers given.
- Never invent a cause you cannot see in the data.
- If you infer a likely cause, label it clearly as a hypothesis
  ("likely due to...", "worth investigating whether...").
- Lead with the single most important story in the data, not just a list
  of numbers.
- Write 150-220 words.
- Use plain business English.
- Do not use bullet points.
- Do not use markdown headers.
- Close with one concrete, specific recommended action tied to the data.
"""

    USER_PROMPT = f"""Here is this week's KPI data for NovaWell
(Week {kpis['report_week']}):

{json.dumps(kpis, indent=2)}

Write the executive summary narrative."""

    # Send request to Gemini
    response = client.models.generate_content(
        model="gemini-3.5-flash",
        contents=f"""
{SYSTEM_PROMPT}

{USER_PROMPT}
""",
    )

    # Extract Gemini response
    narrative = response.text

    # Save narrative
    with open("output/narrative.txt", "w", encoding="utf-8") as f:
        f.write(narrative)

    # Display narrative
    print(narrative)


if __name__ == "__main__":
    main()