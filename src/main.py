import json
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from schemas import PromptReviewRequest, PromptReviewResponse, PromptReviewReport
from agents import (
    clarity_agent,
    consistency_agent,
    safety_agent,
    simplicity_agent,
    orchestrator_agent,
    run_with_qa_loop,
)
import truststore
from dotenv import load_dotenv

truststore.inject_into_ssl()
load_dotenv()
app = FastAPI(title="Prompt Review API", version="1.0.0")

STATIC_DIR = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

@app.get("/", include_in_schema=False)
async def root():
    return FileResponse(STATIC_DIR / "index.html")

@app.get("/health")
async def health():
    return {"status": "ok"}

@app.post("/v1/prompt-review", response_model=PromptReviewResponse)
async def prompt_review(payload: PromptReviewRequest):
    # Build a enriched task description that includes domain and strictness
    # so every agent receives the same grounded context.
    context_lines = [f"<PROMPT_TO_REVIEW>\n{payload.prompt}\n</PROMPT_TO_REVIEW>"]
    
    context_lines.append(
        f"<REVIEW_STRICTNESS> {payload.strictness} "
        f"({'flag only clear-cut issues' if payload.strictness == 'low' else 'flag all issues including minor ones' if payload.strictness == 'high' else 'flag significant issues'})"
        f"</REVIEW_STRICTNESS>"
    )
    agent_task = "\n".join(context_lines)

    clarity: PromptReviewReport = run_with_qa_loop(
        clarity_agent, agent_task, max_retries=payload.max_retries
    )
    consistency: PromptReviewReport = run_with_qa_loop(
        consistency_agent, agent_task, max_retries=payload.max_retries
    )
    safety: PromptReviewReport = run_with_qa_loop(
        safety_agent, agent_task, max_retries=payload.max_retries
    )
    simplicity: PromptReviewReport = run_with_qa_loop(
        simplicity_agent, agent_task, max_retries=payload.max_retries
    )

    clarity.findings.extend(consistency.findings)
    clarity.findings.extend(safety.findings)
    clarity.findings.extend(simplicity.findings)

    report = ""

    # loop through findings and create a report in markdown format
    for finding in clarity.findings:
        report += f"## {finding.review_category}: {finding.issue}\n"
        if finding.extract_from_prompt:
            report += f"- **Extract from Prompt**: {finding.extract_from_prompt}\n"
        report += f"- **Reason**: {finding.reason}\n"
        report += f"- **Recommendation**: {finding.recommendation}\n\n"

    return PromptReviewResponse(
        original_prompt=payload.prompt,
        findings=clarity.findings,
        full_report=report
    )