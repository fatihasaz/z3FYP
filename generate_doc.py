from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

doc = Document()

# ── Styles ──────────────────────────────────────────────────────────────────

def set_font(run, name="Calibri", size=11, bold=False, color=None):
    run.font.name = name
    run.font.size = Pt(size)
    run.font.bold = bold
    if color:
        run.font.color.rgb = RGBColor(*color)

def heading1(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after  = Pt(4)
    run = p.add_run(text)
    set_font(run, size=18, bold=True, color=(0, 90, 160))
    return p

def heading2(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after  = Pt(3)
    run = p.add_run(text)
    set_font(run, size=14, bold=True, color=(30, 30, 30))
    return p

def heading3(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after  = Pt(2)
    run = p.add_run(text)
    set_font(run, size=12, bold=True, color=(60, 60, 60))
    return p

def body(text, indent=0):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(indent * 0.3)
    p.paragraph_format.space_after = Pt(2)
    run = p.add_run(text)
    set_font(run, size=11)
    return p

def bullet(text, indent=1):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.left_indent = Inches(indent * 0.3)
    p.paragraph_format.space_after = Pt(2)
    run = p.add_run(text)
    set_font(run, size=11)
    return p

def code_block(text):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent  = Inches(0.4)
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after  = Pt(2)
    run = p.add_run(text)
    set_font(run, name="Courier New", size=9, color=(50, 50, 50))
    shading = OxmlElement("w:shd")
    shading.set(qn("w:val"), "clear")
    shading.set(qn("w:color"), "auto")
    shading.set(qn("w:fill"), "F2F2F2")
    p._p.get_or_add_pPr().append(shading)
    return p

def add_table(headers, rows, col_widths=None):
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = "Table Grid"
    # Header row
    hdr = table.rows[0]
    for i, h in enumerate(headers):
        cell = hdr.cells[i]
        cell.text = h
        for run in cell.paragraphs[0].runs:
            set_font(run, size=10, bold=True)
        shading = OxmlElement("w:shd")
        shading.set(qn("w:val"), "clear")
        shading.set(qn("w:color"), "auto")
        shading.set(qn("w:fill"), "005AA0")
        cell._tc.get_or_add_tcPr().append(shading)
        for para in cell.paragraphs:
            for run in para.runs:
                run.font.color.rgb = RGBColor(255, 255, 255)
    # Data rows
    for ri, row_data in enumerate(rows):
        row = table.rows[ri + 1]
        fill = "FFFFFF" if ri % 2 == 0 else "EEF4FB"
        for ci, val in enumerate(row_data):
            cell = row.cells[ci]
            cell.text = val
            for run in cell.paragraphs[0].runs:
                set_font(run, size=10)
            shading = OxmlElement("w:shd")
            shading.set(qn("w:val"), "clear")
            shading.set(qn("w:color"), "auto")
            shading.set(qn("w:fill"), fill)
            cell._tc.get_or_add_tcPr().append(shading)
    if col_widths:
        for i, w in enumerate(col_widths):
            for row in table.rows:
                row.cells[i].width = Inches(w)
    doc.add_paragraph()

def divider():
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after  = Pt(4)
    run = p.add_run("─" * 80)
    set_font(run, size=8, color=(180, 180, 180))

# ══════════════════════════════════════════════════════════════════════════════
# TITLE PAGE
# ══════════════════════════════════════════════════════════════════════════════

doc.add_paragraph()
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run("BugSlayer AI")
set_font(run, size=32, bold=True, color=(0, 90, 160))

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run("Multi-Agent Formal Verification System")
set_font(run, size=16, color=(80, 80, 80))

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run("Full System Documentation")
set_font(run, size=12, color=(120, 120, 120))

doc.add_paragraph()
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run("Powered by Z3 SMT Solver + Groq LLM (llama-3.3-70b-versatile)")
set_font(run, size=11, color=(100, 100, 100))

doc.add_page_break()

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 1 — OVERVIEW
# ══════════════════════════════════════════════════════════════════════════════

heading1("1. System Overview")
body("BugSlayer AI is a multi-agent formal verification system that automatically analyzes Python code for bugs and safety violations using the Z3 SMT solver combined with a Groq-powered large language model (LLM). It runs a six-agent pipeline that parses code, extracts formal specifications, generates Z3 verification scripts, executes them, analyzes results, and produces a human-readable report — all in real-time with live streaming to the frontend.")

doc.add_paragraph()
heading2("Key Technologies")
add_table(
    ["Component", "Technology", "Purpose"],
    [
        ["Backend API",    "FastAPI (Python)",                "REST API + SSE streaming"],
        ["Frontend",       "Next.js 16 + TypeScript",        "Web interface"],
        ["Formal Solver",  "Z3 SMT Solver",                  "Mathematical bug verification"],
        ["LLM",            "Groq — llama-3.3-70b-versatile", "Spec extraction + code generation"],
        ["Database",       "Supabase (PostgreSQL)",           "Persistent storage + auth"],
        ["Auth",           "Supabase Auth (JWT)",             "User authentication"],
        ["Styling",        "Tailwind CSS",                    "Frontend UI"],
    ],
    col_widths=[1.5, 2.5, 2.5]
)

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 2 — PAGES
# ══════════════════════════════════════════════════════════════════════════════

heading1("2. Frontend Pages  (localhost:3000)")

heading2("2.1  Login  —  /login")
bullet("Sign in or create an account with email and password")
bullet("Authentication handled by Supabase Auth (JWT tokens)")
bullet("On successful login, redirects to the Dashboard (/)")
bullet("Sign-up creates a new account; email confirmation required before first login")

heading2("2.2  Dashboard  —  /")
bullet("Overview of the entire system at a glance")
bullet("Stat cards: Total Runs, Verified properties, Violations found, Errors")
bullet("Animated counters that fill in on page load")
bullet("Recent runs list with status badges (pending / running / complete / failed)")
bullet("Click any run row to navigate to its detailed Results page")

heading2("2.3  Solver  —  /solver")
bullet("Primary work page — submit code and run the verification pipeline")
bullet("Upload a .py file OR paste code directly into the text editor")
bullet("Set the number of iterations (1–10); more iterations = deeper analysis")
bullet("Hit Run — pipeline starts immediately in the background")
bullet("Live agent status panel: each agent shows idle / running / analyzing / complete / halted")
bullet("Terminal-style output panel streams SSE events in real time")
bullet("On completion: bug cards appear inline with VERIFIED / VIOLATION / ERROR badges")
bullet("Download the AI-generated fixed version of the code from the same page")

heading2("2.4  Results  —  /results")
bullet("Historical results browser for all past runs")
bullet("Select any run from the dropdown to load its full output")
bullet("Bug cards with expandable counterexamples (what exact input triggered the bug)")
bullet("Priority Issues list ranked by severity")
bullet("Improvement suggestions per category")
bullet("Execution time shown per verification check")

heading2("2.5  Agent Flow  —  /nodes")
bullet("Visual node graph showing all 6 agents in pipeline order")
bullet("Select a run to highlight which agents had conflicts (red pulse) or passed (green tick)")
bullet("Right-side panel: Logic Analysis — shows run ID, status, execution results, priority issues, recommended fix")
bullet("Progress bars per agent node fill based on run state")

heading2("2.6  Settings  —  /settings")
bullet("Engine Preferences: toggle Z3 Formal Verification, LLM Heuristic Engine, Static Analysis on/off")
bullet("Active model display (e.g. llama-3.3-70b-versatile)")
bullet("Context window setting (K tokens)")
bullet("Integration tiles: Groq API, Z3 Solver, Supabase DB, GitHub — with live status indicators")
bullet("Compliance Standards: toggle OWASP Top 10, ISO 27001, NIST CSF, SOC 2 etc. on/off")
bullet("All changes are saved immediately (PATCH request on toggle)")

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 3 — AGENTS
# ══════════════════════════════════════════════════════════════════════════════

heading1("3. AI Agents (Pipeline)")
body("The pipeline runs sequentially. Agents 2–5 repeat for each iteration (configurable 1–10). The orchestrator coordinates all agents and emits SSE events at each step.")

doc.add_paragraph()
add_table(
    ["#", "Agent Name", "File", "Role"],
    [
        ["1", "Syntax Sage",         "code_analyzer.py",       "Parses Python AST — extracts functions, classes, imports, complexity metrics"],
        ["2", "Logic Sentinel",      "spec_extractor.py",      "Uses Groq LLM to extract formal specs: preconditions, postconditions, invariants, safety properties"],
        ["3", "Vulnerability Hawk",  "z3_generator.py",        "Generates Z3 Python verification scripts from the formal specifications"],
        ["4", "Flow Architect",      "z3_executor.py",         "Executes Z3 scripts safely with timeout — produces SAT / UNSAT / ERROR for each check"],
        ["5", "Compliance Guardian", "feedback_analyzer.py",   "Ranks priority issues, generates improvement suggestions, feeds back into the next iteration"],
        ["6", "Doc Specialist",      "report_generator.py",    "Generates the final human-readable Markdown verification report"],
        ["+", "Bug Proof Generator", "bug_proof_generator.py", "LLM rewrites the original code to fix detected violations (on-demand)"],
    ],
    col_widths=[0.3, 1.6, 1.9, 2.8]
)

heading2("Pipeline Flow")
code_block("User uploads .py file")
code_block("        ↓")
code_block("Agent 1: Syntax Sage  →  parse AST, extract structure")
code_block("        ↓")
code_block("Agent 2: Logic Sentinel  →  extract formal specs via LLM")
code_block("        ↓")
code_block("Agent 3: Vulnerability Hawk  →  generate Z3 verification code")
code_block("        ↓")
code_block("Agent 4: Flow Architect  →  execute Z3, get SAT/UNSAT/ERROR results")
code_block("        ↓")
code_block("Agent 5: Compliance Guardian  →  analyze results, suggest fixes")
code_block("        ↓  [loop back to Agent 2 for next iteration if iterations > 1]")
code_block("Agent 6: Doc Specialist  →  generate final report")
code_block("        ↓")
code_block("Bug Proof Generator  →  (on-demand) rewrite code to fix violations")

heading2("Verification Result Types")
add_table(
    ["Result", "Z3 Term", "Meaning"],
    [
        ["VERIFIED",   "UNSAT", "No counterexample found — the property holds for all inputs"],
        ["VIOLATION",  "SAT",   "Bug found — Z3 produced a specific input that breaks the property"],
        ["ERROR",      "ERROR", "Z3 script crashed or timed out — could not determine result"],
        ["UNKNOWN",    "UNKNOWN","Z3 could not decide within the given constraints"],
    ],
    col_widths=[1.2, 1.2, 4.2]
)

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 4 — API ROUTES
# ══════════════════════════════════════════════════════════════════════════════

heading1("4. Backend API Routes  (localhost:8000)")
body("All /api/* routes require a valid Supabase JWT in the Authorization: Bearer header. The frontend attaches this automatically after login.")

doc.add_paragraph()
heading2("4.1  Health")
add_table(
    ["Method", "Endpoint", "Description"],
    [["GET", "/health", "Returns {status: ok, supabase: connected} — no auth required"]],
    col_widths=[0.8, 2.5, 3.3]
)

heading2("4.2  Targets (Code Upload)")
add_table(
    ["Method", "Endpoint", "Description"],
    [
        ["GET",  "/api/targets/",    "List all uploaded targets (files) for the current user"],
        ["POST", "/api/targets/text","Upload code as raw text (JSON body: name + source_code)"],
        ["POST", "/api/targets/file","Upload a .py file via multipart form upload"],
    ],
    col_widths=[0.8, 2.0, 3.8]
)

heading2("4.3  Runs")
add_table(
    ["Method", "Endpoint", "Description"],
    [
        ["POST", "/api/runs/",             "Start a new verification run (body: target_id, iterations)"],
        ["GET",  "/api/runs/",             "List all runs with status and counters"],
        ["GET",  "/api/runs/{id}",         "Get a single run — status, verified/violated/error counts"],
        ["GET",  "/api/runs/{id}/results", "Full pipeline output — all agent results for the run"],
        ["GET",  "/api/runs/{id}/report",  "Markdown verification report text"],
        ["GET",  "/api/runs/{id}/fix",     "AI-generated fixed source code (filename + fixed_code)"],
        ["GET",  "/api/runs/{id}/stream",  "Server-Sent Events stream — live pipeline progress events"],
    ],
    col_widths=[0.8, 2.5, 3.3]
)

heading2("4.4  Agents")
add_table(
    ["Method", "Endpoint", "Description"],
    [
        ["GET", "/api/agents/",        "List all 6 agents with current status (idle/running/complete/halted)"],
        ["GET", "/api/agents/{order}", "Get a single agent by order number (1–6)"],
    ],
    col_widths=[0.8, 2.0, 3.8]
)

heading2("4.5  Config & Settings")
add_table(
    ["Method", "Endpoint", "Description"],
    [
        ["GET",   "/api/config/",                    "Get system config (model, engine toggles, context window)"],
        ["PATCH", "/api/config/",                    "Update system config fields"],
        ["GET",   "/api/config/integrations",        "List integration tiles (Groq, Z3, Supabase, GitHub)"],
        ["GET",   "/api/config/compliance",          "List compliance standards with active/inactive state"],
        ["PATCH", "/api/config/compliance/{id}",     "Toggle a compliance standard on or off"],
    ],
    col_widths=[0.8, 2.5, 3.3]
)

heading2("4.6  SSE Event Types  (/api/runs/{id}/stream)")
add_table(
    ["Event Type", "Payload", "Meaning"],
    [
        ["run_start",        "{target, iterations}",          "Pipeline has started"],
        ["iteration_start",  "{iteration, total}",            "New iteration beginning"],
        ["agent_start",      "{agent, name}",                 "An agent has started processing"],
        ["agent_complete",   "{agent, name, summary}",        "An agent finished successfully"],
        ["error",            "{message, trace}",              "A fatal error occurred"],
        ["run_complete",     "{run_id, total, verified, violated, errors}", "Pipeline finished — stream closes"],
    ],
    col_widths=[1.6, 2.5, 2.5]
)

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 5 — DATABASE
# ══════════════════════════════════════════════════════════════════════════════

heading1("5. Database Tables  (Supabase / PostgreSQL)")

add_table(
    ["Table", "Written By", "Contents"],
    [
        ["targets",            "Upload API",        "Uploaded Python files — name, filename, source code, user ID"],
        ["verification_runs",  "Runs API",          "Run metadata — status, target_id, iteration count, verified/violated/error counts, timestamps"],
        ["code_analyses",      "Agent 1",           "AST parse result — function count, class count, parse success flag, full analysis JSON"],
        ["specifications",     "Agent 2",           "Formal specs per iteration — preconditions, postconditions, invariants, safety properties"],
        ["z3_verifications",   "Agent 3",           "Generated Z3 code per verification check — name, code, line count, file path"],
        ["execution_results",  "Agent 4",           "Z3 execution results — SAT/UNSAT/ERROR, output, counterexample, execution time in ms"],
        ["feedback_analyses",  "Agent 5",           "Feedback per iteration — priority issues, improvement suggestions, feedback for next iteration"],
        ["reports",            "Agent 6",           "Final Markdown report — content + file path"],
        ["agents",             "Orchestrator",      "Live agent status (idle/running/analyzing/complete/halted) — updated in real time"],
        ["system_config",      "Settings page",     "Engine toggles (Z3, LLM, Static Analysis), AI model name, context window size"],
        ["api_integrations",   "Config API",        "Integration display tiles with status (active/offline/syncing)"],
        ["compliance_standards","Settings page",    "Compliance standard toggles — OWASP, ISO 27001, NIST CSF, SOC 2, PCI-DSS etc."],
    ],
    col_widths=[1.8, 1.5, 3.3]
)

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 6 — HOW TO USE
# ══════════════════════════════════════════════════════════════════════════════

heading1("6. How To Use — Step by Step")

heading2("Starting the System")
bullet("Terminal 1 — Backend:  cd to project root → source venv/bin/activate → uvicorn api.server:app --reload --port 8000")
bullet("Terminal 2 — Frontend:  cd frontend → npm run dev")
bullet("Open browser at:  http://localhost:3000")

heading2("Running a Verification")
bullet("Step 1:  Go to http://localhost:3000/login → sign in with your account")
bullet("Step 2:  Click Solver in the sidebar")
bullet("Step 3:  Upload a .py file OR paste Python code into the text editor")
bullet("Step 4:  Set the number of iterations (default 3; higher = more thorough)")
bullet("Step 5:  Click Run — the pipeline starts immediately")
bullet("Step 6:  Watch each agent's status update in the left panel (idle → running → complete)")
bullet("Step 7:  Read real-time events in the terminal panel on the right")
bullet("Step 8:  When done, bug cards appear — VERIFIED (green), VIOLATION (red), ERROR (orange)")
bullet("Step 9:  Click Download Fixed Code to get the AI-patched version of your file")

heading2("Reviewing Past Results")
bullet("Go to Results (/results) to browse all past runs")
bullet("Select a run from the dropdown to load its full output")
bullet("Expand any bug card to see the counterexample (the exact input that triggered the bug)")
bullet("Read the Priority Issues and Improvement Suggestions sections")

heading2("Understanding the Agent Flow")
bullet("Go to Agent Flow (/nodes) and select a run from the dropdown")
bullet("Red pulsing nodes = that agent detected a conflict")
bullet("Green tick = property verified by that agent")
bullet("The right panel shows execution results, priority issues, and the top recommended fix")

heading2("Configuring the System")
bullet("Go to Settings (/settings)")
bullet("Toggle engines on/off: Z3 Formal Verification, LLM Heuristic Engine, Static Analysis")
bullet("View integration health: Groq API, Z3 Solver, Supabase DB, GitHub")
bullet("Enable/disable compliance standards used in the analysis (OWASP, NIST, ISO 27001, etc.)")

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 7 — ARCHITECTURE
# ══════════════════════════════════════════════════════════════════════════════

heading1("7. Architecture Summary")

add_table(
    ["Layer", "Technology", "Port", "Responsibility"],
    [
        ["Frontend",  "Next.js 16 + TypeScript + Tailwind", "3000", "UI, auth, proxy to backend"],
        ["Backend",   "FastAPI (Python 3.14)",               "8000", "REST API, pipeline orchestration, SSE"],
        ["Agents",    "Python (LangChain + Z3 + Groq)",      "—",    "AI analysis pipeline"],
        ["Database",  "Supabase (PostgreSQL)",                "—",    "All persistent data + user auth"],
        ["Auth",      "Supabase Auth + JWT",                  "—",    "Token issued by Supabase, validated by FastAPI"],
    ],
    col_widths=[1.2, 2.5, 0.8, 2.1]
)

heading2("Proxy Architecture")
body("The Next.js frontend proxies all /api/* requests to the FastAPI backend using a fallback rewrite rule in next.config.mjs. This means the browser only ever talks to port 3000 — the backend on port 8000 is never exposed directly (except for SSE streams which connect directly for reliability).")

heading2("Authentication Flow")
code_block("1. User submits email/password on /login")
code_block("2. Frontend POSTs to /api/auth/signin (Next.js Route Handler)")
code_block("3. Supabase validates credentials and issues a JWT access token")
code_block("4. Token stored in browser session (Supabase SSR client)")
code_block("5. lib/api.ts attaches  Authorization: Bearer <token>  to every request")
code_block("6. FastAPI require_auth dependency validates the token against Supabase")
code_block("7. On 401, frontend silently refreshes the token; if refresh fails, redirects to /login")

# ══════════════════════════════════════════════════════════════════════════════
# SAVE
# ══════════════════════════════════════════════════════════════════════════════

out = "BugSlayer_AI_Documentation.docx"
doc.save(out)
print(f"Saved: {out}")
