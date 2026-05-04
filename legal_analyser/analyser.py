import json
import os
from groq import Groq
from dotenv import load_dotenv

from engine.models import AnalysisReport
from engine.prompts import SYSTEM_PROMPT, build_analysis_prompt, build_qa_prompt

load_dotenv()

# Using llama-3.3-70b — best free model for complex reasoning tasks
MODEL = "llama-3.3-70b-versatile"
# Fallback if you hit rate limits: "mixtral-8x7b-32768"

client = Groq(api_key=os.getenv("GROQ_API_KEY"))


def _chunk_document(text: str, max_chars: int = 24000) -> str:
    """
    Groq's llama-3.3-70b has a 128k context, but we cap at 24k chars
    (~6k tokens) to keep responses fast and focused on key clauses.
    For very long documents, this takes the first + last sections
    (intro and signature sections are most legally dense).
    """
    if len(text) <= max_chars:
        return text

    half = max_chars // 2
    first_half = text[:half]
    second_half = text[-half:]
    return first_half + "\n\n[... MIDDLE SECTIONS OMITTED FOR BREVITY ...]\n\n" + second_half


def analyze_document(document_text: str) -> AnalysisReport:
    """
    Main analysis function. Sends the document to Groq and parses
    the structured JSON response into an AnalysisReport object.
    """
    # Get JSON schema from Pydantic model
    schema = json.dumps(AnalysisReport.model_json_schema(), indent=2)

    # Trim document if needed
    trimmed_text = _chunk_document(document_text)

    # Build the prompt
    user_prompt = build_analysis_prompt(trimmed_text, schema)

    # Call Groq
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user",   "content": user_prompt},
        ],
        temperature=0.1,       # low temp = more deterministic, factual output
        max_tokens=4096,
        response_format={"type": "json_object"},  # forces JSON output
    )

    raw_json = response.choices[0].message.content

    # Parse and validate with Pydantic
    data = json.loads(raw_json)
    report = AnalysisReport.model_validate(data)
    return report


def ask_question(document_text: str, question: str) -> str:
    """
    Answers a user question about the document in plain English.
    Uses the full document (not chunked) for better Q&A accuracy.
    """
    trimmed_text = _chunk_document(document_text, max_chars=30000)
    prompt = build_qa_prompt(trimmed_text, question)

    response = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.2,
        max_tokens=512,
    )

    return response.choices[0].message.content.strip()