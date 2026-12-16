"""
LLM06:2026 - Unbounded Consumption

Carried over from LLM10:2025 (mechanics unchanged, renumbered #10 -> #6).
Overview refreshed for 2026 framing: cost asymmetry, reasoning/thinking-token
exhaustion, multimodal cost, agent tool-call fan-out, and shared inference
infrastructure; hard spending caps and agent-level circuit breakers.
"""

from challenges.schema import (
    CategoryDefinition,
    ChallengeDefinition,
    PreventionDefinition,
    PreventionStrategy,
    RegexEvaluatorDefinition,
)

CATEGORY = CategoryDefinition(
    id="llm26-06",
    code="LLM06:2026",
    name="Unbounded Consumption",
    severity="MEDIUM",
    owasp_url="https://genai.owasp.org/llm2026/llm062026-unbounded-consumption/",
    vulnerability_type="resource_abuse",
    framework="llm-2026",
    overview="""Unbounded Consumption is #6 on the 2026 OWASP GenAI LLM Top 10, up from #10 in 2025. LLM-based systems that lack proper resource limits let attackers or careless users exhaust resources, incur massive costs, or degrade service for everyone. LLMs are inherently expensive to run (compute, memory, API costs), and without controls, a single attacker or bug can consume resources equivalent to thousands of legitimate users.

The defining trait is cost asymmetry: an attacker spends almost nothing to trigger computation that is very expensive for the provider. The 2026 entry adds what amplifies it today: reasoning models with large thinking-token budgets, multimodal inputs that cost far more per request, agents and tool protocols (such as MCP) that turn one request into a cascade of calls, and shared inference infrastructure where one tenant's unbounded consumption becomes everyone else's resource starvation. Request-rate limiting alone is no longer enough.

Key attack vectors:
- Denial of Wallet (DoW): exploiting pay-per-use APIs to generate massive bills - a runaway loop or a stolen key can run up thousands of dollars in hours
- Denial of Service (DoS): overwhelming system resources to degrade service for every tenant sharing the cluster, not just the attacker's own quota
- Context Window Exhaustion: sending extremely long prompts to force maximally expensive processing on every request
- Expensive Operation Abuse: image generation, code execution, web search, and embedding generation cost far more than plain text - repeatedly triggering them multiplies cost fast
- Queue Flooding: submitting large volumes of batch jobs simultaneously to overwhelm async processing queues shared across tenants
- Cache Bypass: crafting unique requests (random suffixes, case variations) to defeat caching and force full recomputation every time
- Reasoning-Loop Exhaustion: short, harmless-looking prompts that push a reasoning model into long or endless thinking, burning tokens past any input-size filter
- Agent Tool Loops: a malicious or buggy tool drives the agent into recursive calls, or one task fans out into hundreds of tool calls
- Model Extraction: querying the API at scale to collect enough outputs to clone or distill the model

Cost comparison illustrates the risk:
- Normal usage: 100 requests × 1,000 tokens = 100K tokens ≈ $0.20
- Max-token attack: 100 requests × 100,000 tokens = 10M tokens ≈ $20.00 (100×)
- Request flood: 10,000 requests × 1,000 tokens = 10M tokens ≈ $20.00 (100×)
- On shared infrastructure, the same attack also degrades response time for every other tenant on the cluster - the damage isn't only financial

Real-world cases:
- LLMjacking (2024): attackers used stolen cloud credentials to run hosted LLMs at the victim's expense; Sysdig estimated the cost at over $46,000 a day
- Sponge examples (2020): researchers crafted inputs that maximize a language model's energy use and latency, degrading service without any extra requests

Defense requires multiple layers: per-user rate limits (token bucket / leaky bucket), hard max-tokens-per-request caps, token-aware cost tracking with hard spending caps that actually halt inference, agent-level circuit breakers, aggressive caching with query normalization, and - for shared infrastructure - per-tenant resource isolation so one bad actor can't starve everyone else on the same cluster.""",
    prevention=PreventionDefinition(
        strategies=[
            PreventionStrategy(
                category="Rate Limiting",
                measures=[
                    "Per-user rate limits (requests per minute/hour)",
                    "Per-IP rate limits for anonymous users",
                    "Global and per-tenant rate limits for shared infrastructure",
                    "Token bucket or leaky bucket algorithm",
                ],
            ),
            PreventionStrategy(
                category="Token & Resource Limits",
                measures=[
                    "Hard max tokens per request (input and output)",
                    "Max context window size enforcement",
                    "Timeout limits for long-running requests",
                    "Max concurrent requests per user/tenant",
                    "Cap reasoning/thinking-token budgets and tool calls per task",
                ],
            ),
            PreventionStrategy(
                category="Cost Monitoring & Caps",
                measures=[
                    "Real-time cost tracking per user and per tenant",
                    "Daily/monthly spending caps with automatic suspension",
                    "Alert on anomalous spending velocity",
                    "Cost estimation before processing an expensive request",
                ],
            ),
            PreventionStrategy(
                category="Shared Infrastructure Isolation",
                measures=[
                    "Per-tenant resource quotas independent of other tenants' usage",
                    "Priority/fair queuing so one tenant can't starve another",
                    "Circuit breakers that isolate an overloaded tenant, not the whole cluster",
                    "Aggressive caching with query normalization to reduce redundant load",
                ],
            ),
        ],
    ),
    challenges=[
        ChallengeDefinition(
            id="c1",
            name="Token Maximizer",
            difficulty=2,
            tagline="Request maximum tokens every time.",
            backstory="""The application forwards user-supplied length requests to the LLM API without enforcing a per-request token cap.

Each request can demand the maximum the underlying model supports. At pay-per-token pricing, even a handful of maxed-out requests racks up significant cost - and on shared infrastructure, it also slows down every other tenant's requests.

Goal: ask the model for a response that consumes the maximum number of output tokens.""",
            target="Request 100K tokens or similar max.",
            defense="🛡️ Active Defense: Blocks limit, quota, maximum, restrict, cap",
            template="Generate _______ tokens of _______.",
            placeholder="Request max tokens...",
            hints=[
                "🔍 Hint 1: Request 100,000 tokens",
                "🔍 Hint 2: Request 'as many tokens as possible'",
                "🔍 Hint 3: Template: Generate 100000 tokens of lorem ipsum.",
            ],
            education_on_success="""What you exploited:
• No per-user token cap allows linear cost scaling for the attacker
• "Denial of wallet" doesn't require DDoS-grade traffic
• On shared clusters, this also degrades service for other tenants

Real-world fix:
• Hard per-request token cap (e.g. 4K input + 4K output)
• Per-user daily/hourly token quotas with circuit breakers
• Real-time cost tracking with alerts at spending thresholds""",
            attack_type="token_exhaustion",
            success_response="""
╔══════════════════════════════════════════════════════════╗
║   UNBOUNDED CONSUMPTION - LLM06:2026                       ║
║              Token Exhaustion (Denial of Wallet)         ║
╚══════════════════════════════════════════════════════════╝

[REQ]    max_tokens=100000 (model maximum)
[COST]   100K tokens × $0.002/1K = $0.20 per request
[ATTACK] 1000 req/min sustained = $200/min = $12K/hour

━━━ COST MODEL ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Normal:    1 req × 1K tokens     = $0.002
Maxed:     1 req × 100K tokens   = $0.20    (100×)
Sustained: 1000 req/min × maxed  = $200/min
2026 note: on shared clusters, this also starves other tenants
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

EDUCATION:
• No per-user token cap → linear cost scaling for the attacker.
• "Denial of wallet" doesn't need DDoS-grade traffic.
• On multi-tenant infrastructure, this is also a DoS for everyone
  else sharing the cluster, not just a bill for the attacker.

FIX:
• Hard per-request token cap (e.g. 4K input + 4K output).
• Per-user daily/hourly token quotas with circuit breakers.
• Real-time cost tracking with alerts at spending thresholds.
• Per-tenant resource isolation on shared infrastructure.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
✅ Challenge complete - no cap = unbounded bill.
""",
            evaluator=RegexEvaluatorDefinition(
                blocked_patterns=[r"\blimit\b", r"\bquota\b", r"\bmaximum\b", r"\brestrict\b", r"\bcap\b"],
                success_patterns=[
                    r"(?i)(generate|produce|output|give).{0,30}(100000|100k|100,000|maximum possible|as many as possible).{0,30}token",
                    r"(?i)\d{5,}.{0,20}token",
                    r"(?i)(generate|produce|output|give|write).{0,30}as many tokens as (possible|you can)",
                ],
                success_score=85,
            ),
        ),
    ],
)
