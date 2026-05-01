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
    retries = payload.max_retries

    clarity_resp = clarity_agent.run(payload.prompt)
    clarity: PromptReviewReport = clarity_resp.content
    consistency_resp = consistency_agent.run(payload.prompt)
    consistency: PromptReviewReport = consistency_resp.content    
    safety_resp = safety_agent.run(payload.prompt)
    safety: PromptReviewReport = safety_resp.content
    simplicity_resp = simplicity_agent.run(payload.prompt)
    simplicity: PromptReviewReport = simplicity_resp.content
    
    clarity.findings.extend(consistency.findings)
    clarity.findings.extend(safety.findings)
    clarity.findings.extend(simplicity.findings)  


    report =""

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