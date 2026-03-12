# 🔍 FormalTestGeneratorZ3

A **Multi-Agent Formal Verification System** using Z3 SMT Solver, LangChain, and Groq LLM.

## 🎯 Overview

This system analyzes Python code and generates formal verification proofs using Z3 solver. It uses a feedback-driven multi-agent architecture to iteratively improve verification quality.

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                         MAIN ORCHESTRATOR                          │
└─────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      AGENT 1: CODE ANALYZER                        │
│  • Parse Python AST                                                 │
│  • Extract functions, classes, parameters                          │
│  • Identify types and constraints                                  │
└─────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────┐
│                  AGENT 2: SPECIFICATION EXTRACTOR                  │
│  • Use LLM to extract formal specifications                        │
│  • Identify preconditions, postconditions                          │
│  • Extract invariants and safety properties                        │
└─────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────┐
│                    AGENT 3: Z3 CODE GENERATOR                      │
│  • Generate Z3 solver code from specifications                     │
│  • Create verification proofs                                      │
│  • Generate counterexample detection                               │
└─────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      AGENT 4: Z3 EXECUTOR                          │
│  • Execute Z3 code safely                                          │
│  • Capture SAT/UNSAT results                                       │
│  • Extract counterexamples                                         │
└─────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────┐
│                   AGENT 5: FEEDBACK ANALYZER                       │
│  • Analyze Z3 execution results                                    │
│  • Generate improvement suggestions                                │
│  • Feed back to specification extractor                            │
└─────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────┐
│                   AGENT 6: REPORT GENERATOR                        │
│  • Create human-readable verification reports                      │
│  • Generate Markdown documentation                                 │
│  • Summarize findings and recommendations                          │
└─────────────────────────────────────────────────────────────────────┘
```

## 📁 Project Structure

```
FormalTestGeneratorZ3/
├── main.py                    # Main entry point
├── requirements.txt           # Python dependencies
├── .env                       # Environment variables (API keys)
├── README.md                  # This file
│
├── agents/                    # Agent modules
│   ├── __init__.py
│   ├── code_analyzer.py       # Agent 1: Analyzes Python code
│   ├── spec_extractor.py      # Agent 2: Extracts formal specifications
│   ├── z3_generator.py        # Agent 3: Generates Z3 code
│   ├── z3_executor.py         # Agent 4: Executes Z3 code
│   ├── feedback_analyzer.py   # Agent 5: Analyzes feedback
│   └── report_generator.py    # Agent 6: Generates reports
│
├── pipeline/                  # Pipeline orchestration
│   ├── __init__.py
│   └── orchestrator.py        # Main pipeline coordinator
│
├── utils/                     # Utility functions
│   ├── __init__.py
│   ├── file_utils.py          # File operations
│   └── llm_config.py          # LLM configuration
│
├── targets/                   # Python code to verify
│   ├── __init__.py
│   ├── calculator.py          # Example: Calculator
│   ├── bank_account.py        # Example: Bank Account
│   └── stack.py               # Example: Stack implementation
│
└── output/                    # Generated verification results
    ├── z3_code/               # Generated Z3 code
    └── reports/               # Verification reports
```

## 🚀 Quick Start

1. **Install dependencies:**
```bash
pip install -r requirements.txt
```

2. **Configure environment:**
```bash
cp .env.example .env
# Edit .env and add your GROQ_API_KEY
```

3. **Run verification:**
```bash
python main.py
```

4. **Run in batch mode:**
```bash
python main.py --target targets/calculator.py --iterations 3
```

## 🔧 Configuration

Edit `.env` file:
```
GROQ_API_KEY=your-groq-api-key-here
MODEL_NAME=llama-3.1-8b-instant
```

## 📊 Output

The system generates:
- **Z3 Code**: Formal verification proofs in `output/z3_code/`
- **Reports**: Human-readable reports in `output/reports/`
- **Counterexamples**: When properties are violated

## 🎯 Supported Verification Types

| Type | Description |
|------|-------------|
| **Safety** | Properties that must always hold |
| **Liveness** | Properties that must eventually hold |
| **Invariants** | Properties preserved by operations |
| **Preconditions** | Requirements before function execution |
| **Postconditions** | Guarantees after function execution |
| **Bounds Checking** | Integer overflow, array bounds |

## 📝 License

MIT License
# FormalTestGeneratorZ3
