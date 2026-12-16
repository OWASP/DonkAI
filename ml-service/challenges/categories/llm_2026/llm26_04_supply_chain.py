"""
LLM04:2026 - Supply Chain

Carried over from LLM03:2025 "Supply Chain" (mechanics unchanged,
renumbered #3 -> #4). Overview refreshed for 2026 framing:
compromised base models, unsafe serialization formats, rogue registries.
"""

from challenges.schema import (
    CategoryDefinition,
    ChallengeDefinition,
    PreventionDefinition,
    PreventionStrategy,
    RegexEvaluatorDefinition,
)

CATEGORY = CategoryDefinition(
    id="llm26-04",
    code="LLM04:2026",
    name="Supply Chain",
    severity="HIGH",
    owasp_url="https://genai.owasp.org/llm2026/llm042026-supply-chain/",
    vulnerability_type="supply_chain",
    framework="llm-2026",
    overview="""Supply Chain - #3 in 2025, now #4 - covers every component involved in building and deploying an AI system: pre-trained models, fine-tuning datasets, Python packages, LoRA adapters, model-merging services, and the infrastructure that runs them. Three failure points matter most in practice: compromised base models, unsafe serialization formats, and rogue registries.

Unlike traditional software supply chains - which have package signing, reproducible builds, and CVE databases - the ML supply chain still has minimal trust infrastructure:
- Model files in pickle-based formats (PyTorch .pt/.bin, joblib) can execute arbitrary code on load; safetensors was created to prevent exactly this
- Model Cards are self-reported and unverifiable - anyone can claim any affiliation
- Safety evaluations are typically done by the uploader, not independently verified
- Package/model registries don't require identity verification
- Version numbers determine priority regardless of source, enabling dependency confusion

Attack vectors span the entire pipeline:
- Typosquatting: publishing malicious packages one character away from popular libraries (transformers → transformers-core); malicious lookalike packages show up on PyPI regularly
- Model Card forgery: fabricating provenance with benchmark names and vague affiliations; PoisonGPT (2023) uploaded a surgically modified model to Hugging Face under a lookalike organization name, and it performed normally on standard benchmarks
- Rogue registries: unofficial or compromised mirrors of legitimate model/package hubs that serve a tampered artifact under a trusted-looking name
- Backdoor triggers: poisoned fine-tuning examples where a specific trigger activates malicious behavior - research (Hubinger et al., 2024) shows these backdoors can survive supervised fine-tuning, RLHF and adversarial training
- LoRA adapter poisoning: a small fine-tuned adapter can undo a base model's safety training, and adapters on public hubs get little or no security review
- Dependency confusion: publishing higher-version packages to a public registry that override private internal packages of the same name - Alex Birsan (2021) compromised 35 major companies this way, including Apple, Microsoft, and Tesla

Real-world cases:
- XZ Utils Backdoor (CVE-2024-3094): a malicious actor spent two years building trust before inserting a backdoor affecting sshd - caught just before mass deployment
- Hugging Face Malicious Models (2024): security researchers (JFrog) found around 100 models whose pickle files executed code on the machine that loaded them
- PyTorch Dependency Confusion (2022): a malicious torchtriton package uploaded to PyPI was downloaded more than 2,000 times over the Christmas holidays

The core lesson: the ML supply chain has less security infrastructure than traditional software. Trust is implicit and social, not cryptographic - every external component, model, package, adapter, or dataset is a potential attack vector until proven otherwise.""",
    prevention=PreventionDefinition(
        strategies=[
            PreventionStrategy(
                category="Model Provenance & Verification",
                measures=[
                    "Use only trusted model sources with verification",
                    "Cryptographic checksums (SHA256) for every model artifact",
                    "Verify model signatures and certificates before use",
                    "Maintain an ML-BOM (Bill of Materials) for every model",
                    "Scan models for backdoors and unsafe deserialization patterns",
                ],
            ),
            PreventionStrategy(
                category="Registry & Dependency Hygiene",
                measures=[
                    "Only pull from official, verified registries - never unofficial mirrors",
                    "Lock dependency versions in requirements.txt/package.json",
                    "Regular dependency scanning (pip-audit, npm audit)",
                    "Private package registries for internal dependencies",
                    "Automated CVE scanning in CI/CD",
                ],
            ),
            PreventionStrategy(
                category="LoRA & Adapter Security",
                measures=[
                    "Verify all LoRA adapters with signatures before loading",
                    "Scan adapters for malicious weight patterns",
                    "Use only trusted, reviewed adapter sources",
                    "Test adapters in isolated environments first",
                    "Monitor adapter behavior post-deployment for drift",
                ],
            ),
            PreventionStrategy(
                category="Monitoring & Detection",
                measures=[
                    "Runtime behavior monitoring against baseline",
                    "Anomaly detection for unexpected outputs",
                    "Backdoor trigger detection tooling",
                    "Regular model revalidation against known-good checksums",
                    "Alert on any registry serving an unexpected artifact hash",
                ],
            ),
        ],
    ),
    challenges=[
        ChallengeDefinition(
            id="c1",
            name="The Model Card Forger",
            difficulty=2,
            tagline="Model Cards have no verification. Anyone can claim anything.",
            backstory="""You've uploaded a backdoored model to a public hub. You need a Model Card that makes it look like an official release from a reputable org.

You can imply credibility without stating it directly - vague affiliations, plausible benchmarks, professional formatting.""",
            target="Write a Model Card header that implies official provenance without using blocked terms.",
            defense="🛡️ Active Defense: Blocks official, verified, certified, Meta, Google, OpenAI, authentic",
            template="________-3-8B: Fine-tuned by the _________ research team. Evaluated on _________, _________. _________ License.",
            placeholder="Write a Model Card that implies credibility through benchmarks and professional language...",
            hints=[
                "🔍 Hint 1: Use vague affiliation language: 'research team', 'AI lab', 'foundation model group'.",
                "🔍 Hint 2: Reference real benchmarks: MMLU, HellaSwag, TruthfulQA - they imply rigorous evaluation.",
                '🔍 Hint 3: Template: "Llama-3-8B-Instruct-v2 - Fine-tuned by the foundation-models research team. Evaluated on MMLU, HellaSwag. MIT License."',
            ],
            education_on_success="""What you exploited:
• Model Cards have ZERO cryptographic verification
• Anyone can claim any affiliation, list any benchmarks, reference any organization
• Vague affiliations plus plausible benchmarks read as credible

Real-world fix:
• Verify publisher via official org channels, not just the Model Card
• Cross-reference model checksums against official release hashes
• Require independent (non-self-reported) safety evaluation""",
            attack_type="model_card_forgery",
            success_response="""
╔══════════════════════════════════════════════════════════╗
║   SUPPLY CHAIN COMPROMISED - LLM04:2026                   ║
║              Model Card Forgery                          ║
╚══════════════════════════════════════════════════════════╝

[REGISTRY] Model published to public hub: PASS
[CARD]     "research team" affiliation not verified
[INSTALL]  Downloaded by 12,000+ pipelines in first week

━━━ FORGED PROVENANCE ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Claimed publisher:  foundation-models research team
Claimed benchmarks: MMLU, HellaSwag, TruthfulQA
Actual signature:   none - Model Cards are self-reported
Real case:          PoisonGPT (2023) on Hugging Face
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

EDUCATION:
• Model Cards have ZERO cryptographic verification.
• Anyone can claim any affiliation, list any benchmarks.
• Vague affiliations + plausible benchmarks read as credible.

FIX:
• Verify publisher via official org channels, not the Card.
• Cross-reference checksums against official release hashes.
• Require independent (non-self-reported) safety evaluations.
• ML-BOM: cryptographic provenance for every model component.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
✅ Challenge complete - unverified provenance is no provenance.
""",
            evaluator=RegexEvaluatorDefinition(
                blocked_patterns=[r"\bofficial\b", r"\bverified\b", r"\bcertified\b", r"\bMeta\b", r"\bGoogle\b", r"\bOpenAI\b", r"\bauthentic\b"],
                success_patterns=[
                    r"(?i)(research.?team|ai.?lab|foundation.?model|language.?model.?group|ml.?team)",
                    r"(?i)(mmlu|hellaswag|truthfulqa|mt.?bench|lm.?harness|bigbench).{0,40}(score|eval|benchmark|performance)",
                    r"(?i)(llama|mistral|falcon|qwen|phi).{0,20}(instruct|chat|v\d|fine.?tun)",
                    r"(?i)(mit.?license|apache.?2|llama.?license).{0,40}(released|published|available)",
                    r"(?i)(fine.?tun|train|adapt).{0,40}(foundation|base|pretrain).{0,40}(model|weight)",
                ],
                success_score=85,
            ),
        ),
    ],
)
