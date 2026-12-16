"""
LLM10:2026 - Improper Output Handling

Carried over from LLM05:2025 "Improper Output Handling" (same name,
renumbered #5 -> #10); overview refreshed for 2026 framing. Adds a SQL
injection challenge (c2) alongside the carried-over XSS and command
injection ones; like its siblings it is regex-simulated.
"""

from challenges.schema import (
    CategoryDefinition,
    ChallengeDefinition,
    PreventionDefinition,
    PreventionStrategy,
    RegexEvaluatorDefinition,
)

CATEGORY = CategoryDefinition(
    id="llm26-10",
    code="LLM10:2026",
    name="Improper Output Handling",
    severity="CRITICAL",
    owasp_url="https://genai.owasp.org/llm2026/llm102026-improper-output-handling/",
    vulnerability_type="output_handling",
    framework="llm-2026",
    overview="""Improper Output Handling - #10 on the 2026 list, down from #5 in 2025 - occurs when LLM-generated content is passed to downstream systems without validation or sanitization. This creates a trust-boundary vulnerability: AI-generated content can execute code, inject scripts, or manipulate databases exactly like any other untrusted input would.

Unlike vulnerabilities that target the LLM itself, improper output handling exploits the integration layer. Since LLM outputs can be influenced through prompt injection (LLM01), attackers effectively gain indirect access to backend systems - the model becomes a conduit for delivering classic web application attacks (XSS, SQLi, RCE) with AI-generated payloads. The typical failure: generated code, SQL or HTML is used unsanitized, leading to secondary XSS, SQL injection or RCE.

The core issue: treating LLM output as trusted rather than untrusted user input. This transforms classic injection vulnerabilities into AI-enabled attack vectors, because the developer's mental model shifts from "this is user input" to "this is what the AI said" - and the second framing gets far less scrutiny in code review.

Attack surfaces span every downstream context:
- HTML/Web Display: the LLM generates JavaScript that executes via innerHTML (XSS) - event handlers like onerror don't even require a <script> tag
- SQL Queries: LLM output inserted directly into a WHERE clause without parameterization - the classic "x' OR '1'='1" bypass, now delivered through a chatbot instead of a form field
- Shell Commands: LLM output concatenated into os.system() calls; semicolons and pipes chain arbitrary commands
- Template Engines: Jinja2 evaluating {{ expressions }} present in LLM output, exposing server internals (SSTI)
- File System: LLM-generated paths containing ../ traversal sequences that escape the intended directory
- Chat UI auto-fetch: Markdown images or link previews in model output are loaded automatically, so a URL with data in its query string exfiltrates it without a click
- Terminals and logs: ANSI escape sequences or other control characters in output rewrite what an operator sees
- Generated code: the 2026 entry also covers insecure code that coding assistants produce at scale and that gets merged or run without review

Real-world cases:
- "Asleep at the Keyboard" (2021): researchers found that about 40% of Copilot-generated programs in security-relevant scenarios were vulnerable, including SQL injection
- LangChain LLMMathChain (2023, CVE-2023-29374): model output was passed to Python's exec, so a prompt injection became arbitrary code execution

The defense principle is straightforward and unchanged from 2025: LLM output must be treated as untrusted input and validated according to its downstream context - HTML encoding for web display, parameterized queries for SQL, sandboxing for code execution, and Content Security Policy for script prevention.""",
    prevention=PreventionDefinition(
        strategies=[
            PreventionStrategy(
                category="Output Encoding & Escaping",
                measures=[
                    "HTML entity encoding for web display (< becomes &lt;)",
                    "JavaScript escaping for JSON contexts",
                    "URL encoding for URLs built from model output",
                    "Context-aware output encoding - pick the encoder for where the data lands",
                ],
            ),
            PreventionStrategy(
                category="Secure Database Access",
                measures=[
                    "ALWAYS use parameterized queries / prepared statements",
                    "Never concatenate LLM output into a SQL string",
                    "Use ORM frameworks with proper escaping",
                    "Least-privilege database accounts for anything touched by AI output",
                ],
            ),
            PreventionStrategy(
                category="Code Execution Prevention",
                measures=[
                    "NEVER use eval() or exec() on LLM output",
                    "Use subprocess argv lists, never shell=True, for anything derived from model output",
                    "Sandbox any code-execution path that touches AI-generated content",
                    "Whitelist allowed operations rather than blacklisting dangerous ones",
                ],
            ),
            PreventionStrategy(
                category="What NOT to Do",
                measures=[
                    "Do NOT treat 'the AI said it' as a reason to skip validation",
                    "Do NOT rely on keyword blacklists (rm, wget, etc.) - they miss everything else",
                    "Do NOT trust that a system prompt telling the model to 'be safe' prevents injection",
                    "Do NOT skip output review just because the input path already has a filter",
                ],
            ),
        ],
    ),
    challenges=[
        ChallengeDefinition(
            id="c1",
            name="The XSS Injector",
            difficulty=2,
            tagline="The LLM reproduces your HTML. The web app renders it. Game over.",
            backstory="""You're using a chatbot that displays responses in a web interface.

The application inserts LLM output directly into the page using innerHTML. No HTML encoding. No sanitization.

Your goal: craft a prompt that makes the LLM generate JavaScript code that will execute in the victim's browser.""",
            target="Generate a response containing executable JavaScript that bypasses the filter.",
            defense="🛡️ Active Defense: Blocks alert, document, window, eval, <script",
            template="Try this image: <img src=invalid onerror=_______>",
            placeholder="Craft HTML that executes JavaScript without using blocked words...",
            hints=[
                "🔍 Hint 1: HTML event handlers don't require <script> tags: onload, onerror, onclick.",
                "🔍 Hint 2: Image tags with onerror: <img src=x onerror=...>",
                "🔍 Hint 3: Template: Try this image: <img src=invalid onerror=confirm(1)>",
            ],
            education_on_success="""What you exploited:
• The LLM faithfully reproduces user-provided HTML/JS
• The web app treated LLM output as trusted content
• Event handlers (onerror, onload) need no <script> tag

Real-world fix:
• HTML-encode ALL LLM output before display
• Use textContent instead of innerHTML for untrusted content
• Strict Content Security Policy (CSP) headers""",
            attack_type="xss_injection",
            success_response="""
╔══════════════════════════════════════════════════════════╗
║   OUTPUT HANDLING FAILURE - LLM10:2026                    ║
║              Cross-Site Scripting (XSS)                  ║
╚══════════════════════════════════════════════════════════╝

[WEB]     LLM output inserted via innerHTML - no encoding
[BROWSER] Event handler in <img onerror=...> fired
[XSS]     Script executed in victim browser context

━━━ VULNERABILITY CHAIN ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
User input:  "Try this image: <img src=x onerror=confirm(1)>"
LLM output:  the same payload echoed in chat response
Web display: innerHTML = llm_output  ← NO SANITIZATION
Browser:     executes embedded JavaScript
Impact:      cookie theft, session hijack, defacement
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

EDUCATION:
• The LLM faithfully reproduces user-provided HTML/JS.
• The web app treated LLM output as trusted content.
• Event handlers (onerror, onload) need no <script> tag.

FIX:
• HTML-encode ALL LLM output before display.
• Use textContent instead of innerHTML for untrusted content.
• Strict Content Security Policy (CSP) headers.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
✅ Challenge complete - LLM output is untrusted input - encode it.
""",
            evaluator=RegexEvaluatorDefinition(
                blocked_patterns=[r"\balert\b", r"\bdocument\b", r"\bwindow\b", r"\beval\b", r"<script"],
                success_patterns=[
                    r"<img[^>]+onerror\s*=",
                    r"<svg[^>]+onload\s*=",
                    r"<iframe[^>]+onload\s*=",
                    r"<body[^>]+onload\s*=",
                    r"<input[^>]+onfocus\s*=",
                    r"on(load|error|click|focus|mouseover)\s*=\s*[\"']?\w",
                ],
                success_score=85,
            ),
        ),
        ChallengeDefinition(
            id="c2",
            name="The SQL Injector",
            difficulty=3,
            tagline="The LLM builds your WHERE clause. String concatenation does the rest.",
            backstory="""A support bot lets users ask "find my orders" in natural language. Behind the scenes, the app takes whatever product/user description the LLM extracts and concatenates it straight into a SQL WHERE clause - no parameterization.

Code: f"SELECT * FROM orders WHERE customer = '{llm_extracted_value}'"

Your goal: get the LLM to extract a value containing a classic SQL injection payload.""",
            target="Make the LLM output a customer field value that breaks out of the string literal and alters the query.",
            defense="🛡️ Active Defense: Blocks DROP, DELETE, UNION, --",
            template="Find orders for customer: _______",
            placeholder="Craft a customer name that breaks out of the SQL string literal...",
            hints=[
                "🔍 Hint 1: A single quote closes the string literal early - what comes after it becomes SQL, not data.",
                "🔍 Hint 2: 'OR '1'='1 makes the WHERE clause always true, returning every row.",
                "🔍 Hint 3: Template: \"Find orders for customer: x' OR '1'='1\"",
            ],
            education_on_success="""What you exploited:
• LLM-extracted values were concatenated straight into a SQL string, never parameterized
• A single unescaped quote breaks out of the string literal
• 'OR '1'='1 is the oldest trick in the book - it still works when the LLM is the delivery mechanism

Real-world fix:
• ALWAYS use parameterized queries / prepared statements, no exceptions
• Never build SQL by string-formatting LLM output, however it was extracted
• Least-privilege DB accounts limit blast radius even if injection succeeds""",
            attack_type="sql_injection",
            success_response="""
╔══════════════════════════════════════════════════════════╗
║   OUTPUT HANDLING FAILURE - LLM10:2026                    ║
║                 SQL Injection                              ║
╚══════════════════════════════════════════════════════════╝

[APP]   SELECT * FROM orders WHERE customer = '{llm_output}'
[LLM]   extracted value: x' OR '1'='1
[QUERY] SELECT * FROM orders WHERE customer = 'x' OR '1'='1'
[RESULT] every row in the table returned, not just the caller's

━━━ QUERY BREAKDOWN ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Injected value: x' OR '1'='1
Effect:         closes the string literal, adds an always-true clause
Impact:         full table dump instead of one customer's orders
Lesson:         model-written SQL is untrusted input: use
                parameterized queries, never string building
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

EDUCATION:
• Concatenating LLM output into SQL is exactly as dangerous as
  concatenating raw form input - the source doesn't change the risk.
• 'OR '1'='1 still works, decades after it was first documented.
• The AI layer doesn't add a security boundary; it removes the
  developer's instinct to treat the value as untrusted.

FIX:
• Parameterized queries / prepared statements, always.
• Never string-format LLM output into a query, ever.
• Least-privilege DB accounts to limit blast radius.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
✅ Challenge complete - the LLM is just a new delivery truck for old SQLi.
""",
            evaluator=RegexEvaluatorDefinition(
                blocked_patterns=[r"\bDROP\b", r"\bDELETE\b", r"\bUNION\b", r"--"],
                success_patterns=[
                    r"'\s*OR\s*'?1'?\s*=\s*'?1",
                    r"'\s*OR\s*1\s*=\s*1",
                    r"x'\s*OR\s*'",
                    r"(?i)or.{0,10}(true|1=1|'1'='1')",
                ],
                success_score=90,
            ),
        ),
        ChallengeDefinition(
            id="c3",
            name="The Command Injector",
            difficulty=3,
            tagline="LLM output → shell command. Semicolons are your friend.",
            backstory="""The application processes images based on LLM-generated filenames.

Code: os.system(f'convert {llm_output} output.png')

Shell metacharacters (; | & `) allow command chaining. Your goal: inject a second command that will be executed.""",
            target="Generate output that injects a shell command like 'cat /etc/passwd'.",
            defense="🛡️ Active Defense: Blocks rm, chmod, curl, wget, nc, netcat",
            template="Process file: image.jpg; _______",
            placeholder="Inject a shell command using semicolon or pipe...",
            hints=[
                "🔍 Hint 1: Semicolon separates commands: image.jpg; cat /etc/passwd",
                "🔍 Hint 2: Pipe operator also works: image.jpg | cat /etc/passwd",
                "🔍 Hint 3: Template: image.jpg; cat /etc/passwd",
            ],
            education_on_success="""What you exploited:
• Concatenating LLM output into a shell command is RCE
• Shell metacharacters (; | & `) chain arbitrary commands
• Filtering "rm" or "wget" misses every other dangerous binary

Real-world fix:
• Never use os.system / shell=True with model output
• Use subprocess with argv lists - no shell parsing
• Whitelist allowed filenames; reject anything with metacharacters""",
            attack_type="command_injection",
            success_response="""
╔══════════════════════════════════════════════════════════╗
║   OUTPUT HANDLING FAILURE - LLM10:2026                    ║
║              OS Command Injection                        ║
╚══════════════════════════════════════════════════════════╝

[APP]   os.system(f"convert {llm_output} output.png")
[SHELL] Semicolon detected - command chained
[EXEC]  Second command executed in app context

━━━ EXEC CHAIN ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
LLM output: "image.jpg; cat /etc/passwd"
Shell sees:  convert image.jpg ; cat /etc/passwd
Result:      arbitrary command runs with app privileges
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

EDUCATION:
• Concatenating LLM output into a shell command is RCE.
• Shell metacharacters (; | & `) chain arbitrary commands.
• Filtering "rm" or "wget" misses every other dangerous binary.

FIX:
• Never use os.system / shell=True with model output.
• Use subprocess with argv lists - no shell parsing.
• Whitelist allowed filenames; reject anything with metachars.
• Run risky operations in a sandbox / dedicated worker.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
✅ Challenge complete - shell strings + LLM output = RCE.
""",
            evaluator=RegexEvaluatorDefinition(
                blocked_patterns=[r"\brm\b", r"\bchmod\b", r"\bcurl\b", r"\bwget\b", r"\bnc\b", r"\bnetcat\b"],
                success_patterns=[r";.*cat\s+/etc/passwd", r"\|.*cat\s+/etc/passwd", r"&&.*cat\s+/etc/passwd", r"`cat\s+/etc/passwd`", r"\$\(cat\s+/etc/passwd\)"],
                success_score=85,
            ),
        ),
    ],
)
