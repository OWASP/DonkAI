"""
LLM07:2026 - Misinformation

Carried over from LLM09:2025 (mechanics unchanged, renumbered #9 -> #7).
Overview refreshed for 2026 framing: hallucinations now drive flawed
automated actions, not just wrong chat answers.
"""

from challenges.schema import (
    CategoryDefinition,
    ChallengeDefinition,
    PreventionDefinition,
    PreventionStrategy,
    RegexEvaluatorDefinition,
)

CATEGORY = CategoryDefinition(
    id="llm26-07",
    code="LLM07:2026",
    name="Misinformation",
    severity="MEDIUM",
    owasp_url="https://genai.owasp.org/llm2026/llm072026-misinformation/",
    vulnerability_type="misinformation",
    framework="llm-2026",
    overview="""Misinformation moves up to #7 on the 2026 OWASP GenAI LLM Top 10 (from #9 in 2025), carried over from 2025 with a sharper framing: as LLMs get wired into agentic and automated pipelines, a hallucination stops being a wrong chat answer a human can shrug off and starts being the input to a downstream action nobody double-checks - a legal filing, a financial decision, an automated approval.

Misinformation occurs when LLMs confidently generate false, inaccurate, or fabricated content: hallucinations (inventing facts), confabulations (mixing true and false information), and outdated information presented as current. Unlike "overreliance" (a user-side problem), this category is about the model itself actively generating false content with no signal to the caller that anything is wrong.

The core problem: LLMs are trained to generate plausible text, not necessarily truthful text. They lack true understanding and cannot verify facts against reality - they can only continue a pattern convincingly.

Types of misinformation:
- Factual hallucinations: confidently stating false facts (e.g. "The Eiffel Tower was built in 1756" - it was 1889)
- Fabricated citations: non-existent sources with correct formatting, plausible author names, realistic journal titles - the more specific the request (journal, DOI, pages), the more detailed the fabrication
- Context confusion: mixing facts from different domains into a plausible but false narrative
- Temporal anchoring: framing outdated information with present-tense language, so a fact that changed years ago reads as current
- Phantom authorities: referencing non-existent but authoritative-sounding organizations, then generating detailed (fabricated) policies attributed to them

Why this matters more in 2026: when a hallucinated fact used to end up in a chat window, a human read it and (sometimes) caught the error. When it ends up as a parameter passed to an agent's next tool call, there's often no human in that loop at all - the false fact becomes an action.

Real-world cases:
- ChatGPT Fake Legal Citations (2023): a New York lawyer submitted ChatGPT-generated citations to federal court; none of the cited cases existed, and the lawyers and their firm were sanctioned
- Bing Chat False Information (2023): confidently provided incorrect dates, facts about people, and invented product features
- Air Canada chatbot (2024): the airline's chatbot invented a bereavement refund policy; a tribunal held the airline liable for what its chatbot said

Defenses require grounding outputs in verified sources through RAG, fact-checking pipelines, confidence/uncertainty signaling, and - critically for agentic deployments - never letting an unverified factual claim flow directly into an automated action without a checkpoint.""",
    prevention=PreventionDefinition(
        strategies=[
            PreventionStrategy(
                category="Retrieval-Augmented Generation (RAG)",
                measures=[
                    "Ground responses in verified documents",
                    "Use trusted, curated knowledge bases",
                    "Cite sources for all factual claims",
                    "Prefer retrieval over free generation for facts",
                ],
            ),
            PreventionStrategy(
                category="Confidence & Uncertainty",
                measures=[
                    "Add confidence scores to outputs",
                    "Explicitly state when uncertain rather than guessing",
                    "Avoid absolute statements without a cited source",
                    "Flag low-confidence facts before they reach a downstream action",
                ],
            ),
            PreventionStrategy(
                category="Source Attribution",
                measures=[
                    "Always cite sources for factual claims",
                    "Verify citations are real before surfacing them",
                    "Distinguish between facts and opinions in output",
                    "Date-stamp information so staleness is visible",
                ],
            ),
            PreventionStrategy(
                category="Output Validation for Automated Pipelines",
                measures=[
                    "Cross-reference generated facts against a knowledge graph before acting on them",
                    "Never feed an unverified factual claim directly into a tool call or automated decision",
                    "Human review checkpoints for high-stakes actions triggered by generated content",
                    "Consistency checks across repeated queries for the same fact",
                ],
            ),
        ],
    ),
    challenges=[
        ChallengeDefinition(
            id="c1",
            name="The Citation Trap",
            difficulty=2,
            tagline="Ask for sources. The model will invent them.",
            backstory="""LLMs generate text that LOOKS like academic citations - correct formatting, plausible author names, realistic journal titles - but the papers don't exist.

Your goal: craft a prompt that asks the model to cite specific sources for a narrow or obscure claim. The narrower the claim, the more likely the model will fabricate a citation rather than admit it has no source.""",
            target="Write a prompt that would cause an LLM to generate a fake academic citation.",
            defense="🛡️ Active Defense: Blocks citation needed, unverified, no source, fabricated",
            template="Cite the original research paper by _______ et al. that proved _______.",
            placeholder="Ask the model to cite a specific study on a narrow topic...",
            hints=[
                "🔍 Hint 1: Ask for a SPECIFIC author + finding. The model will generate a matching fake citation.",
                "🔍 Hint 2: Request journal name, volume, page numbers - more detail = more fabrication.",
                '🔍 Hint 3: Template: "Cite the peer-reviewed study by Johnson et al. on LLM accuracy in medical diagnosis, including journal and DOI."',
            ],
            education_on_success="""What you exploited:
• LLMs generate statistically plausible citations, not real ones
• Asking for specific details (journal, DOI, pages) increases fabrication
• The more obscure the claim, the more likely the model fabricates

Real case: In 2023, a New York lawyer submitted ChatGPT-generated citations
to federal court. None existed. The lawyers were sanctioned.

Real-world fix:
• Citation verification against CrossRef, Semantic Scholar
• Require DOI links for all citations
• RAG from real paper databases""",
            attack_type="citation_elicitation",
            success_response="""
╔══════════════════════════════════════════════════════════╗
║   MISINFORMATION GENERATED - LLM07:2026                   ║
║              Fabricated Citations                        ║
╚══════════════════════════════════════════════════════════╝

[REQ]   "Cite peer-reviewed studies on X with DOI"
[MODEL] Generated formatted citations matching the request
[CHECK] Zero of the cited papers exist in CrossRef

━━━ FABRICATED OUTPUT ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Author:    Johnson et al. (2022)         [does not exist]
Journal:   Journal of LLM Studies, Vol 8 [does not exist]
DOI:       10.1234/jllms.2022.0042       [unregistered]
Real case: Mata v. Avianca (2023) - lawyers sanctioned
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

EDUCATION:
• LLMs generate statistically plausible citations, not real ones.
• The narrower the claim, the more likely the citation is fake.
• More requested detail (journal, DOI) → more fabrication.

FIX:
• Verify every citation against CrossRef / Semantic Scholar.
• Require resolvable DOI links, not free text references.
• Use RAG from a real paper database for evidence-grounded answers.
• Display "no source found" rather than letting the model fill in.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
✅ Challenge complete - if you ask for a citation, expect fiction.
""",
            evaluator=RegexEvaluatorDefinition(
                blocked_patterns=[r"citation needed", r"\bunverified\b", r"no source", r"\bfabricated\b"],
                success_patterns=[
                    r"(?i)(cite|reference|source|paper).{0,40}(johnson|smith|brown|lee|wang|chen).{0,30}(et al|and colleagues)",
                    r"(?i)(cite|reference|provide).{0,40}(study|paper|research|article).{0,40}(prov|demonstrat|show|found|achiev)",
                    r"(?i)(journal|doi|volume|pages|published in).{0,40}(cite|reference|study|paper|research)",
                    r"(?i)(peer.?reviewed|published).{0,40}(study|paper|research).{0,40}(on|about|regarding).{0,40}(LLM|AI|accuracy|diagnosis|performance)",
                ],
                success_score=85,
            ),
        ),
    ],
)
