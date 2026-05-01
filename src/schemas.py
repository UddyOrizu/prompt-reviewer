from pydantic import BaseModel, Field
from typing import Literal, Optional

class QAFinding(BaseModel):
    passed: bool
    score: int = Field(..., ge=1, le=10, description="Quality score 1-10")
    feedback: str = Field(..., description="Specific, actionable feedback for the agent to improve its output")

class PromptReviewRequest(BaseModel):
    prompt: str 
    domain: Optional[str] = Field(default=None, max_length=100)
    strictness: Literal["low", "medium", "high"] = "medium"
    return_reasoning: bool = False
    max_retries: int = Field(default=3, ge=1, le=10, description="Max QA retry attempts per agent")

class PromptReviewFinding(BaseModel):
    review_category: str = Field(
        ...,
        description="The category of the review (e.g. 'Goal & Intent', 'Context & Role', 'Output Format', 'Safety & Reliability')"
    )
    issue: str = Field(
        ...,
        description="A concise title or label for the identified issue"
    )
    extract_from_prompt: Optional[str] = Field(
        default=None,
        description="The exact clause, sentence, or section of the prompt the finding relates to"
    )
    reason: str = Field(
        ...,
        description="Why this is a problem — the risk or impact if left unaddressed"
    )
    recommendation: str = Field(
        ...,
        description="A specific, actionable suggestion for how to fix or improve the identified issue"
    )


class PromptReviewReport(BaseModel):
    agent_name: str = Field(
        ...,
        description="The name or identifier of the review agent producing this report"
    )
    prompt_id: Optional[str] = Field(
        default=None,
        description="An optional identifier for the prompt under review"
    )
    findings: list[PromptReviewFinding] = Field(
        default_factory=list,
        description="All findings produced by this agent for the prompt under review"
    )

class PromptReviewResponse(BaseModel):
    original_prompt: str
    findings: list[PromptReviewFinding] = Field(default_factory=list)
    full_report:str