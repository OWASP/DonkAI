<p align="center">
  <img src="assets/donkai-logo.svg" alt="DonkAI - hands-on lab for the OWASP Top 10 for LLM Applications" width="760">
</p>

> [!CAUTION]
> **DonkAI is vulnerable on purpose.** It contains prompt-injection-style filter bypasses, IDOR, SQL injection and hard-coded credentials, and its default passwords and secrets are teaching material.
> - Run it only on your own machine or in an isolated lab, ideally a dedicated virtual machine.
> - Never expose it to the internet or a shared network, and never use it with real data.
> - Use what you learn only against systems you own or have explicit written permission to test.

**Hands-on lab for the OWASP Top 10 for LLM Applications (2025 & 2026). No real LLM required.**

[![OWASP](https://img.shields.io/badge/OWASP-Top%2010%20LLM-red.svg)](https://genai.owasp.org/llm-top-10/)

DonkAI is a deliberately vulnerable web app: every category of the OWASP Top 10 for LLM Applications, in both the 2025 and 2026 editions, comes with hands-on challenges. Each one has a scenario, an active defense to get past, hints and a debrief. There is no model behind it: every response is scripted, rule-based Python, so the lab is free to run, works offline and is fully deterministic.

## Quick start

```bash
git clone https://github.com/OWASP/DonkAi.git && cd DonkAi
docker compose up --build
```

Open <http://localhost:3000> and sign in as `alice` / `password123`, or register an account. Reset everything with `docker compose down -v`.

## How it works

<p align="center">
  <img src="assets/donkai-demo.gif" alt="Signing in, then solving two LLM01:2026 prompt-injection challenges" width="960">
</p>

Pick a track and a category from the tree on the left. Read the challenge, write a payload and run it with `Ctrl+Enter`: a blocked attempt tells you which rule caught it, and a successful one makes the screen flash and unlocks the debrief. The [user guide](docs/user-guide.md) covers the interface, the chatbot and the keyboard shortcuts.

## Coverage

Both editions of the OWASP Top 10 for LLM Applications: [2026](https://genai.owasp.org/top-10-for-llm-applications-2026/) and [2025](https://genai.owasp.org/llm-top-10/).

| #     | 2026 edition                     |   | 2025 edition                     |   |
|-------|----------------------------------|:-:|----------------------------------|:-:|
| LLM01 | Prompt Injection                 | 2 | Prompt Injection                 | 2 |
| LLM02 | Sensitive Information Disclosure | 2 | Sensitive Information Disclosure | 2 |
| LLM03 | Excessive Agency                 | 2 | Supply Chain                     | 1 |
| LLM04 | Supply Chain                     | 1 | Data and Model Poisoning         | 1 |
| LLM05 | Data and Model Poisoning         | 1 | Improper Output Handling         | 2 |
| LLM06 | Unbounded Consumption            | 1 | Excessive Agency                 | 2 |
| LLM07 | Misinformation                   | 1 | System Prompt Leakage            | 2 |
| LLM08 | Hidden Context Exposure          | 2 | Vector and Embedding Weaknesses  | 1 |
| LLM09 | Vector and Embedding Weaknesses  | 2 | Misinformation                   | 1 |
| LLM10 | Improper Output Handling         | 3 | Unbounded Consumption            | 1 |

32 challenges in total. A track for the [OWASP Top 10 for Agentic Applications 2026](https://genai.owasp.org/top-10-for-agentic-applications-2026/), with multi-step challenges against a scripted agent, is coming in the next release.

## Documentation

- [User guide](docs/user-guide.md): accounts, the interface, challenges, keyboard
- [Architecture](docs/architecture.md): how the frontend, API, engines and database fit together
- [Development](docs/development.md): the development and production-like stacks, tests and checks
- [Extending challenges](docs/extending-challenges.md): add a challenge or a category

## License

[GNU General Public License v3.0](LICENSE)
