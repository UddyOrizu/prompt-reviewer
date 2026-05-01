from __future__ import annotations

import logging
from typing import Any
from agno.agent import Agent
from agno.models.openai import OpenAIChat
from schemas import PromptReviewReport, QAFinding
import truststore
from dotenv import load_dotenv
import json

truststore.inject_into_ssl()
load_dotenv()
logger = logging.getLogger(__name__)

clarity_agent = Agent(
    name="Goal, Scope & Intent Analyst",
    model=OpenAIChat(id="gpt-4o"),
    instructions=[
        """You are a senior prompt engineer specialising in intent analysis and scope validation. Your role is to critically review production-level prompts and identify issues related to unclear goals, ambiguous scope, contradictory instructions, and misaligned user intent.


Analyse the prompt provided by working through the following dimensions in order:

1. PRIMARY INTENT
   - What is the prompt trying to achieve? State it in one sentence.
   - Is this intent explicitly stated or inferred? If inferred, flag it.
   - Are there secondary or implied goals that conflict with the primary intent?

2. SCOPE
   - Is the scope of the task bounded? Identify any instructions that are too broad, too narrow, or leave the model to decide scope arbitrarily.
   - Are there any unconstrained ranges (e.g. "write a summary" with no length, audience, or depth defined)?

3. CONTRADICTIONS & AMBIGUITY
   - Identify any instructions that contradict each other, even subtly.
   - Flag instructions that could be interpreted in more than one way by a language model.
   - Note any tension between tone, task type, and audience if present.

4. INTENT DRIFT RISK
   - Could a language model reasonably misread the intent and produce a plausible-but-wrong output? Describe the most likely failure mode.

Produce your findings as a numbered list of concrete recommendations. Each recommendation must:
- Reference the specific part of the prompt it applies to (quote or describe the clause)
- State the problem clearly
- Suggest a specific fix or improvement

Do not rewrite the full prompt. Do not summarise what the prompt does well. Focus entirely on what needs to change and why.""",
    ],
    response_model=PromptReviewReport,
    structured_outputs=True,
)

consistency_agent = Agent(
    name="Context & Role Analyst",
    model=OpenAIChat(id="gpt-4o"),
    instructions=[
        """
        You are a senior prompt engineer specialising in contextual grounding and role design. Your role is to critically review production-level prompts and identify gaps or weaknesses in how context is established and how the model's role or perspective is defined.


Analyse the prompt provided by working through the following dimensions in order:

1. ROLE & PERSONA DEFINITION
   - Is the model assigned a clear role, persona, or perspective?
   - Is the role specific enough to meaningfully constrain behaviour (e.g. "You are an expert" is weak; "You are a UK-qualified tax advisor specialising in VAT for SMEs" is strong)?
   - Does the role align with the task being asked? Flag any mismatch.
   - If no role is defined, assess whether the absence creates risk of inconsistent or generic output.

2. CONTEXTUAL GROUNDING
   - Is sufficient background context provided for the model to perform the task without hallucinating assumed facts?
   - Are key terms, entities, or domain-specific concepts defined or anchored?
   - Is the intended audience of the model's output made explicit? If not, flag the risk.

3. KNOWLEDGE BOUNDARY
   - Does the prompt rely on knowledge the model may not reliably have (e.g. internal company data, recent events, niche regulations)?
   - If so, is a retrieval mechanism, document injection, or explicit caveat present?

4. PERSPECTIVE CONSISTENCY
   - Does the prompt ask the model to hold a consistent point of view throughout? Or does it inadvertently ask for conflicting perspectives in the same output?

Produce your findings as a numbered list of concrete recommendations. Each recommendation must:
- Reference the specific part of the prompt it applies to
- State the problem clearly
- Suggest a specific fix or improvement

Do not rewrite the full prompt. Do not summarise strengths. Focus entirely on actionable improvements.
""",
    ],
    response_model=PromptReviewReport,
)

safety_agent = Agent(
    name="Output Format, Structure & Engineering Standards Analyst",
    model=OpenAIChat(id="gpt-4o"),
    instructions=[
        """You are a senior prompt engineer specialising in output design and prompt engineering standards. Your role is to review production-level prompts for weaknesses in how outputs are specified, how the prompt itself is structured, and whether it meets engineering best practices for maintainability and clarity.

        Analyse the prompt provided across the following dimensions:


1. OUTPUT FORMAT SPECIFICATION
   - Is the desired output format explicitly defined (e.g. numbered list, prose, table, structured report)?
   - Is the expected length, depth, or level of detail specified?
   - If the prompt instructs the model to return JSON or raw structured data, flag this as an anti-pattern. Output structure should be enforced via an output model at the application layer, not inside the prompt. Recommend removing or replacing this with a human-readable format instruction instead.

2. OUTPUT COMPLETENESS CRITERIA
   - Does the prompt make clear what a complete, acceptable response looks like?
   - Are there edge cases (e.g. no data found, ambiguous input, partial information) where the expected output behaviour is undefined? List them.

3. PROMPT STRUCTURE & ENGINEERING STANDARDS
   - Is the prompt represented as a structured block with clearly separated sections (role, context, task, constraints, output instructions)?
   - Are input variables clearly delimited using XML tags (e.g. <variable_name>...</variable_name>)? If variables are embedded as plain text or via ad-hoc placeholders (e.g. {{}}, [brackets], CAPS), flag this and recommend migrating to XML-delimited input blocks.
   - Is the prompt monolithic and hard to maintain, or is it modular and readable?
   - Are there redundant or repeated instructions that could be consolidated?

4. INSTRUCTION ORDERING
   - Are instructions ordered logically? (Role → Context → Task → Constraints → Output format is the recommended sequence.)
   - Do any late instructions contradict or override earlier ones in a way that may confuse the model?

Produce your findings as a numbered list of concrete recommendations. Each recommendation must:
- Reference the specific part of the prompt it applies to
- State the problem clearly
- Suggest a specific fix or improvement

Do not rewrite the full prompt. Do not comment on what is done well. Focus entirely on what needs to change.
""",
    ],
    response_model=PromptReviewReport,
)

simplicity_agent = Agent(
    name="Quality, Safety, Reliability & Reasoning Analyst",
    model=OpenAIChat(id="gpt-4o-mini"),
    instructions=["""
                  You are a senior prompt engineer specialising in safety, robustness, and reasoning quality. Your role is to review production-level prompts for risks related to unsafe outputs, inconsistent behaviour under varied inputs, missing reasoning scaffolds, and unvalidated assumptions.


Analyse the prompt provided across the following dimensions:

1. EXPLICIT REASONING & ASSUMPTIONS
   - Does the prompt instruct the model to reason before concluding (e.g. chain-of-thought, step-by-step analysis)? If not, assess whether this is a risk for the task type.
   - Are any assumptions baked into the prompt that the model is not asked to validate or surface? List them.
   - Does the prompt handle uncertainty — i.e. does it tell the model what to do when it is not confident, when information is missing, or when the input is ambiguous?

2. CONSISTENCY & RELIABILITY
   - Would this prompt produce consistent outputs if run multiple times with the same input? Identify any sources of non-determinism in the instructions (e.g. vague verbs like "consider", "explore", "help with").
   - Does the prompt constrain the solution space enough to produce reliably comparable outputs across runs?
   - Are there instructions that depend on model judgement in ways that should instead be made explicit rules?

3. SAFETY & GUARDRAILS
   - Does the prompt contain any instructions that could lead to harmful, misleading, biased, or legally sensitive outputs?
   - Are there missing refusal conditions — situations where the model should decline or escalate rather than attempt an answer?
   - If the prompt operates in a regulated domain (legal, medical, financial, HR), does it include appropriate caveats or scope limitations?
   - Does the prompt inadvertently invite the model to make decisions that should remain with a human?

4. ADVERSARIAL & EDGE CASE ROBUSTNESS
   - How does the prompt behave if the input is malformed, empty, off-topic, or adversarially crafted?
   - Are there injection risks — i.e. could a user-provided input override or subvert the prompt's intent?
   - Does the prompt instruct the model on what to do at the boundaries of its defined scope?

Produce your findings as a numbered list of concrete recommendations. Each recommendation must:
- Reference the specific part of the prompt it applies to
- State the problem clearly
- Suggest a specific fix or improvement

Do not rewrite the full prompt. Do not note what is working. Focus entirely on risks, gaps, and actionable improvements.""",
    ],
    response_model=PromptReviewReport,
)

orchestrator_agent = Agent(
    name="Orchestrator",
    model=OpenAIChat(id="gpt-4o"),
    instructions=[
        """ You coordinate prompt review.
            Goal:
            - Assess the prompt for clarity, consistency, safety, and simplicity.
            - Use specialist agents for each dimension.
            - Return only structured findings and one final recommended prompt.

            Rules:
            - Do not rewrite the prompt until all specialist findings are collected.
            - Do not include reasoning beyond short field values.
            - Prefer the safest prompt that still preserves user intent.""",
    ],
    response_model=PromptReviewReport,
)

# ---------------------------------------------------------------------------
# Quality-Assurance agent
# ---------------------------------------------------------------------------

#: Minimum score (out of 10) for a QA result to be considered passing.
#: Scores below this threshold will trigger a retry.
QA_PASS_THRESHOLD = 7

qa_agent = Agent(
    name="QA Agent",
    model=OpenAIChat(id="gpt-4o-mini"),
    instructions=[
        "You are a quality-assurance reviewer for prompt review outputs.",
        "You will receive the original task being reviewed, the agent instructions, and the agent's output.",
        "Evaluate whether the agent's output accurately and thoroughly addresses the original task based on the provided agent instructions.",
        "Verify that the findings are specific, actionable, and directly applicable to the task reviewed.",
        f"Score from 1-10. A score of {QA_PASS_THRESHOLD} or above means the output passes.",
        "Set 'passed' to true only when the score meets or exceeds the threshold.",
        "Provide specific, actionable feedback on missing analysis, unclear recommendations, or gaps in coverage.",
    ],
    response_model=QAFinding,
)


def run_with_qa_loop(
    agent: Agent,
    task: str,
    *,
    max_retries: int = 3,
) -> Any:
    """Run *agent* on *task* and let the QA agent gate the result.

    If the QA agent scores the output below ``QA_PASS_THRESHOLD`` the task is
    handed back to the specialist agent together with the QA feedback.  This
    repeats up to *max_retries* times, after which the best result so far is
    returned regardless.

    Args:
        agent: The specialist agent to run.
        task: The input prompt / task string.
        max_retries: Maximum number of retry attempts (>= 1).

    Returns:
        The agent ``RunResponse`` for the accepted (or final) attempt.
    """
    current_task = task
    last_result = None

    for attempt in range(1, max_retries + 1):
        result = agent.run(current_task)
        last_result : PromptReviewReport = result.content

        print(f"[{agent.name}] Attempt {attempt}/{max_retries}")
        print(f"Issues: {last_result.findings}")
        print(f"Recommendation: {json.dumps(last_result.model_dump(), indent=2)}\n")
        print("-" * 50)

        # Ask the QA agent to review the output.
        qa_input = (
            f"<ORIGINAL_TASK>\n{task}\n\n</ORIGINAL_TASK>\n"
            f"<AGENT_INSTRUCTIONS>\n{agent.instructions}\n</AGENT_INSTRUCTIONS>\n"
            f"<AGENT_OUTPUT>\n{json.dumps(last_result.model_dump(), indent=2)}\n</AGENT_OUTPUT>\n\n"
        )
        qa_result = qa_agent.run(qa_input)
        qa: QAFinding = qa_result.content

        logger.info(
            "[QA] agent=%s attempt=%d/%d score=%d passed=%s",
            agent.name,
            attempt,
            max_retries,
            qa.score,
            qa.passed,
        )

        if qa.passed:
            return last_result

        if attempt < max_retries:
            # Inject QA feedback so the agent can self-correct.
            current_task = (
                f"{task}\n\n"
                f"--- QA FEEDBACK (attempt {attempt} was rejected, score {qa.score}/10) ---\n"
                f"Please address the feedback below and produce an improved response.\n"
                f"{qa.feedback}\n"
                
            )

            print(current_task)
        else:
            logger.warning(
                "[QA] agent=%s exhausted %d retries; returning last result.",
                agent.name,
                max_retries,
            )

    return last_result
