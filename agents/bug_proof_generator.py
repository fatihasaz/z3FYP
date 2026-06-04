"""
Agent 4.5: Bug Proof Generator
Formalises Z3 counterexamples into structured existence proofs.

When Z3 returns SAT it has constructed a *witness* — specific variable
assignments that violate a property. That witness IS a constructive
existence proof of the bug. This agent extracts, structures, and explains
that proof so humans can act on it.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any, Dict, Optional

from langchain_core.messages import HumanMessage, SystemMessage

from utils.llm_config import get_llm


@dataclass
class BugProof:
    """Formal existence proof of a detected bug."""
    verification_name: str
    proof_type: str                    # "existence_proof"
    formal_statement: str              # ∃ notation
    witness: Dict[str, str]           # variable → value from Z3 model
    violation_trace: str              # numbered step-by-step trace
    affected_property: str
    severity: str                      # critical / high / medium / low
    fix_hint: str
    raw_counterexample: str


class BugProofGenerator:
    """
    Agent 4.5 — constructs formal proof certificates for bugs found by Z3.

    A SAT result from Z3 is an existence proof: the solver found concrete
    variable assignments that violate the negated postcondition. This agent
    turns that into a structured, human-readable certificate with:
      - Formal logical statement (∃ notation)
      - Parsed witness table
      - Step-by-step violation trace (LLM-assisted)
      - Severity classification
      - Fix hint
    """

    def __init__(self):
        self.llm = get_llm(temperature=0.1)
        self.proofs: Dict[str, BugProof] = {}

    # ── public ───────────────────────────────────────────────────────────────

    def generate_proofs(
        self,
        execution_results: Dict[str, Any],
        z3_code: Dict[str, str],
        specifications: Dict[str, Any],
    ) -> Dict[str, BugProof]:
        """Generate a proof for every SAT (bug-found) result."""
        self.proofs = {}

        for name, result in execution_results.items():
            if getattr(result, "verification_passed", None) is not False:
                continue   # skip verified & errored results

            code = z3_code.get(name, "")
            self.proofs[name] = self._prove(name, result, code, specifications)

        return self.proofs

    def get_proofs_as_dict(self) -> Dict[str, Dict]:
        return {
            name: {
                "proof_type": p.proof_type,
                "formal_statement": p.formal_statement,
                "witness": p.witness,
                "violation_trace": p.violation_trace,
                "affected_property": p.affected_property,
                "severity": p.severity,
                "fix_hint": p.fix_hint,
                "raw_counterexample": p.raw_counterexample,
            }
            for name, p in self.proofs.items()
        }

    def get_summary(self) -> str:
        lines = ["🔬 Bug Proof Generator", "=" * 40]
        if not self.proofs:
            lines.append("No bugs detected — no proofs generated.")
        else:
            lines.append(f"Proof certificates generated: {len(self.proofs)}")
            for name, proof in self.proofs.items():
                lines.append(
                    f"  • [{proof.severity.upper()}] {name}: {proof.affected_property}"
                )
        return "\n".join(lines)

    # ── internal ─────────────────────────────────────────────────────────────

    def _prove(
        self,
        name: str,
        result: Any,
        z3_code: str,
        specifications: Dict,
    ) -> BugProof:
        witness = self._parse_witness(result.output or "")
        analysis = self._llm_analyze(name, result, z3_code, specifications, witness)

        return BugProof(
            verification_name=name,
            proof_type="existence_proof",
            formal_statement=analysis.get(
                "formal_statement",
                self._default_formal_statement(name, witness),
            ),
            witness=witness,
            violation_trace=analysis.get(
                "violation_trace",
                "See raw counterexample below.",
            ),
            affected_property=analysis.get("affected_property", name),
            severity=analysis.get("severity", "high"),
            fix_hint=analysis.get("fix_hint", "Review the flagged property."),
            raw_counterexample=result.counterexample or result.output or "",
        )

    def _parse_witness(self, output: str) -> Dict[str, str]:
        """Extract variable = value pairs from Z3 stdout."""
        witness: Dict[str, str] = {}
        # Matches: var_name = value  or  [var_name -> value]
        for m in re.finditer(r'\b([A-Za-z_]\w*)\s*(?:=|->)\s*([^\n,\]\[{}]+)', output):
            key = m.group(1).strip()
            val = m.group(2).strip()
            # Skip Python keywords and common false-positives
            if key in {"True", "False", "None", "sat", "unsat"} or key.startswith("__"):
                continue
            witness[key] = val
        return witness

    def _default_formal_statement(self, name: str, witness: Dict[str, str]) -> str:
        parts = ", ".join(f"{k} = {v}" for k, v in witness.items())
        if not parts:
            parts = "see raw counterexample"
        return (
            f"∃ inputs ({parts}) such that the property in `{name}` does NOT hold.\n"
            f"This is a constructive existence proof: Z3 found a concrete witness that "
            f"falsifies the specification."
        )

    def _llm_analyze(
        self,
        name: str,
        result: Any,
        z3_code: str,
        specifications: Dict,
        witness: Dict,
    ) -> Dict:
        system = SystemMessage(content="""You are a formal verification expert specialising in Z3 SMT proofs.

Given a Z3 SAT result (a counterexample / bug witness), produce a structured bug proof certificate.

Return ONLY valid JSON — no markdown fences, no explanation outside the JSON:
{
  "formal_statement": "One paragraph using ∃/∀ logical notation explaining why the bug exists",
  "violation_trace": "Numbered step-by-step trace showing how the witness values cause the property violation",
  "affected_property": "Name of the specific postcondition or invariant that is violated",
  "severity": "critical|high|medium|low",
  "fix_hint": "Concrete, actionable suggestion to fix the violated property in the source code"
}""")

        output_snippet = (result.output or "")[:1500]
        counterexample = result.counterexample or "(see output above)"
        spec_snippet = json.dumps(specifications.get("function_specs", [])[:3], indent=2)

        prompt = f"""VERIFICATION NAME: {name}

Z3 CODE (truncated to 2000 chars):
```python
{z3_code[:2000]}
```

Z3 STDOUT (SAT — bug found):
{output_snippet}

COUNTEREXAMPLE EXTRACTED:
{counterexample}

PARSED WITNESS:
{json.dumps(witness, indent=2)}

FUNCTION SPECIFICATIONS:
{spec_snippet}

Generate the formal bug proof certificate as JSON."""

        try:
            response = self.llm.invoke([system, HumanMessage(content=prompt)])
            content = response.content.strip()
            # Strip accidental markdown fences
            content = re.sub(r'^```(?:json)?\s*', '', content)
            content = re.sub(r'\s*```$', '', content.strip())
            return json.loads(content)
        except Exception:
            return {}
