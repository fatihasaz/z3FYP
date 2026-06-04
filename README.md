# BugSlayer AI — Formal Verification System

A multi-agent system that automatically verifies Python code correctness using the **Z3 SMT solver** and **Groq LLM**. Upload any Python file, and the pipeline analyses its logic, extracts formal specifications, generates Z3 proofs, executes them, and produces a detailed verification report — all driven by a feedback loop that iterates until all properties are confirmed or refuted.

---

## Architecture

Six specialised agents run in sequence, each passing its output to the next:

```
 ┌─────────────────┐
 │  1. Syntax Sage │  AST parser — extracts functions, classes, types
 └────────┬────────┘
          │
 ┌────────▼──────────────┐
 │  2. Logic Sentinel    │  LLM spec extractor — pre/post-conditions, invariants
 └────────┬──────────────┘
          │
 ┌────────▼──────────────┐
 │  3. Vulnerability Hawk│  LLM Z3 code generator
 └────────┬──────────────┘
          │
 ┌────────▼──────────────┐
 │  4. Flow Architect    │  Safe Z3 executor (subprocess + timeout)
 └────────┬──────────────┘
          │
 ┌────────▼──────────────┐
 │  5. Compliance Guard  │  Feedback analyzer — drives the next iteration
 └────────┬──────────────┘
          │
 ┌────────▼──────────────┐
 │  6. Doc Specialist    │  Markdown report generator
 └─────────────────────────┘
```

The loop between agents 2–5 repeats up to N times (default 3) until no new issues are found.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend API | FastAPI + Uvicorn |
| LLM | Groq API (llama-3.3-70b-versatile) via LangChain |
| Formal solver | Z3 SMT Solver (`z3-solver`) |
| Database | Supabase (PostgreSQL) |
| Auth | Supabase Auth (JWT) |
| Frontend | Next.js 16, TypeScript, Tailwind CSS |
| Realtime updates | Server-Sent Events (SSE) |

---

## Prerequisites

- **Python 3.10+**
- **Node.js 18+** and **npm**
- A **Groq API key** (free at [console.groq.com](https://console.groq.com))
- A **Supabase project** (free tier at [supabase.com](https://supabase.com))

---

## Setup

### 1. Clone the repository

```bash
git clone https://github.com/fatihasaz/z3FYP.git
cd z3FYP
```

### 2. Create a Python virtual environment and install dependencies

```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
pip install fastapi "uvicorn[standard]" supabase python-dotenv langchain-groq langchain-core
```

### 3. Configure backend environment variables

```bash
cp .env.example .env
```

Open `.env` and fill in your values:

```env
GROQ_API_KEY=your-groq-api-key-here
MODEL_NAME=llama-3.3-70b-versatile

SUPABASE_URL=https://your-project-ref.supabase.co
SUPABASE_ANON_KEY=your-anon-key-here
SUPABASE_SERVICE_ROLE_KEY=your-service-role-key-here
```

- **GROQ_API_KEY** — from [console.groq.com](https://console.groq.com) > API Keys
- **SUPABASE_URL / SUPABASE_ANON_KEY / SUPABASE_SERVICE_ROLE_KEY** — from your Supabase project: *Settings > API*

### 4. Set up the Supabase database

In your Supabase project, open the **SQL Editor** and run the following:

```sql
-- Targets (uploaded Python files)
create table targets (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  filename text not null,
  source_code text not null,
  created_at timestamptz default now()
);

-- Verification runs
create table verification_runs (
  id uuid primary key default gen_random_uuid(),
  target_id uuid references targets(id),
  iterations int not null default 3,
  status text not null default 'running',
  total_verifications int,
  verified_count int,
  violated_count int,
  error_count int,
  output_dir text,
  started_at timestamptz default now(),
  completed_at timestamptz
);

-- Agent 1: code analysis
create table code_analyses (
  id uuid primary key default gen_random_uuid(),
  run_id uuid references verification_runs(id),
  parse_success boolean not null default false,
  function_count int default 0,
  class_count int default 0,
  analysis_data jsonb,
  created_at timestamptz default now()
);

-- Agent 2: extracted specifications
create table specifications (
  id uuid primary key default gen_random_uuid(),
  run_id uuid references verification_runs(id),
  iteration int not null default 1,
  safety_properties jsonb,
  preconditions jsonb,
  postconditions jsonb,
  invariants jsonb,
  raw_specs jsonb,
  created_at timestamptz default now()
);

-- Agent 3: generated Z3 code
create table z3_verifications (
  id uuid primary key default gen_random_uuid(),
  run_id uuid references verification_runs(id),
  iteration int not null default 1,
  verification_name text not null,
  z3_code text not null,
  line_count int default 0,
  file_path text,
  created_at timestamptz default now()
);

-- Agent 4: execution results
create table execution_results (
  id uuid primary key default gen_random_uuid(),
  run_id uuid references verification_runs(id),
  z3_verification_id uuid references z3_verifications(id),
  verification_name text not null,
  success boolean not null default false,
  verification_passed boolean,
  result_type text,
  output text,
  error_message text,
  counterexample jsonb,
  execution_time_ms int default 0,
  created_at timestamptz default now()
);

-- Agent 5: feedback analysis
create table feedback_analyses (
  id uuid primary key default gen_random_uuid(),
  run_id uuid references verification_runs(id),
  iteration int not null default 1,
  total_verifications int default 0,
  successful_executions int default 0,
  execution_errors int default 0,
  verified_properties int default 0,
  violated_properties int default 0,
  priority_issues jsonb,
  improvement_suggestions jsonb,
  feedback_for_next jsonb,
  created_at timestamptz default now()
);

-- Agent 6: reports
create table reports (
  id uuid primary key default gen_random_uuid(),
  run_id uuid references verification_runs(id),
  target_name text,
  content text,
  file_path text,
  created_at timestamptz default now()
);

-- Agent status tracking (one row per agent)
create table agents (
  id uuid primary key default gen_random_uuid(),
  agent_order int unique not null,
  name text not null,
  status text not null default 'idle',
  updated_at timestamptz default now()
);

insert into agents (agent_order, name) values
  (1, 'CodeAnalyzer'),
  (2, 'SpecExtractor'),
  (3, 'Z3Generator'),
  (4, 'Z3Executor'),
  (5, 'FeedbackAnalyzer'),
  (6, 'ReportGenerator');
```

### 5. Configure the frontend

```bash
cd frontend
cp ../.env.local.example .env.local
```

Edit `frontend/.env.local`:

```env
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_SUPABASE_URL=https://your-project-ref.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=your-anon-key-here
```

Install Node dependencies:

```bash
npm install
```

---

## Running the App

### Option A — one-liner (recommended)

From the project root, with the virtual environment activated:

```bash
chmod +x start.sh
./start.sh
```

This starts both services, waits for them to be healthy, and opens your browser at `http://localhost:3000`.

### Option B — two terminals

**Terminal 1 — backend:**

```bash
source venv/bin/activate
uvicorn api.server:app --reload --port 8000
```

**Terminal 2 — frontend:**

```bash
cd frontend
npm run dev
```

Then open [http://localhost:3000](http://localhost:3000).

### CLI mode (no frontend)

You can run the pipeline directly from the command line without the web UI:

```bash
# Interactive mode — lists files in targets/ and prompts you
python main.py

# Verify a specific file with 5 iterations
python main.py --target targets/my_code.py --iterations 5

# Check environment is configured correctly
python main.py --check
```

---

## Usage

1. **Sign up / Sign in** at [http://localhost:3000/login](http://localhost:3000/login).
2. Go to **Solver** — upload a Python file and choose the number of iterations.
3. Watch the **Agent Flow** page for live progress across the six nodes.
4. Open **Results** to read the generated Markdown report and execution details.
5. Check **Settings** to switch the model or adjust the iteration count.

---

## Project Structure

```
.
├── agents/
│   ├── code_analyzer.py        # Agent 1: AST parsing
│   ├── spec_extractor.py       # Agent 2: LLM spec extraction
│   ├── z3_generator.py         # Agent 3: LLM Z3 code generation
│   ├── z3_executor.py          # Agent 4: safe Z3 execution
│   ├── bug_proof_generator.py  # Agent 4.5: proof generation for violations
│   ├── feedback_analyzer.py    # Agent 5: feedback loop
│   └── report_generator.py     # Agent 6: Markdown reports
│
├── api/
│   ├── server.py               # FastAPI app factory, CORS, middleware
│   ├── auth.py                 # Supabase JWT dependency
│   └── routes/                 # upload, runs, results, stream, agents, config
│
├── pipeline/
│   └── orchestrator.py         # Coordinates agents, DB writes, SSE events
│
├── utils/
│   ├── llm_config.py           # Groq / LangChain setup
│   ├── supabase_client.py      # Thread-safe Supabase persistence layer
│   └── file_utils.py           # File I/O helpers
│
├── frontend/
│   ├── app/
│   │   ├── (app)/              # Authenticated pages (solver, nodes, results, settings)
│   │   ├── login/              # Auth page
│   │   └── api/auth/           # Route handler for sign-in cookies
│   ├── components/
│   │   ├── layout/             # AppShell, Sidebar
│   │   └── ui/                 # StatusBadge and other UI primitives
│   └── lib/
│       ├── api.ts              # Typed fetch wrappers for the FastAPI backend
│       └── supabase.ts         # Browser Supabase client
│
├── targets/                    # Sample Python files to verify
├── main.py                     # CLI entry point
├── start.sh                    # One-command start script
├── requirements.txt            # Python core dependencies
├── .env.example                # Backend environment variable template
└── frontend/.env.local.example # Frontend environment variable template
```

---

## API Reference

Interactive docs are available at [http://localhost:8000/docs](http://localhost:8000/docs) once the backend is running.

| Method | Path | Description |
|---|---|---|
| POST | `/api/upload` | Upload a Python file |
| POST | `/api/runs` | Start a verification run |
| GET | `/api/runs` | List all runs |
| GET | `/api/results/{run_id}` | Full results for a run |
| GET | `/api/stream/{run_id}` | SSE stream of live agent events |
| GET | `/api/agents` | Current agent status |
| GET | `/api/config` | Get / set pipeline configuration |
| GET | `/health` | Health check (DB connectivity) |

---

## Environment Variables Reference

### Backend (`.env`)

| Variable | Required | Description |
|---|---|---|
| `GROQ_API_KEY` | Yes | Groq API key |
| `MODEL_NAME` | No | Groq model name (default: `llama-3.3-70b-versatile`) |
| `SUPABASE_URL` | Yes | Supabase project URL |
| `SUPABASE_ANON_KEY` | Yes | Supabase anon/public key |
| `SUPABASE_SERVICE_ROLE_KEY` | Yes | Supabase service-role key (server-side only) |

### Frontend (`frontend/.env.local`)

| Variable | Required | Description |
|---|---|---|
| `NEXT_PUBLIC_API_URL` | Yes | FastAPI server base URL |
| `NEXT_PUBLIC_SUPABASE_URL` | Yes | Supabase project URL |
| `NEXT_PUBLIC_SUPABASE_ANON_KEY` | Yes | Supabase anon/public key |

---

## Troubleshooting

**`GROQ_API_KEY not configured`** — Make sure you copied `.env.example` to `.env` and filled in your real key.

**`Supabase: URL or SERVICE_ROLE_KEY not set`** — Check your `.env`. The pipeline still runs without Supabase; results just won't be persisted to the database.

**Frontend redirects back to `/login`** — Confirm `NEXT_PUBLIC_SUPABASE_URL` and `NEXT_PUBLIC_SUPABASE_ANON_KEY` in `frontend/.env.local` match the backend `.env` exactly.

**Z3 execution timeout** — Increase `TIMEOUT_SECONDS` in `agents/z3_executor.py`. Complex code with many constraints may need more time.

**Port already in use** — Change `--port 8000` for the backend or edit the `dev` script in `frontend/package.json` to use a different port, then update `NEXT_PUBLIC_API_URL` accordingly.

---

## License

MIT
