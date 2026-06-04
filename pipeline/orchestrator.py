"""
Pipeline Orchestrator
Coordinates the entire formal verification pipeline with feedback loops
"""

import os
import sys
from pathlib import Path
from typing import Callable, Dict, Any, Optional

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agents.code_analyzer import CodeAnalyzer
from agents.spec_extractor import SpecificationExtractor
from agents.z3_generator import Z3Generator
from agents.z3_executor import Z3Executor
from agents.bug_proof_generator import BugProofGenerator
from agents.feedback_analyzer import FeedbackAnalyzer
from agents.report_generator import ReportGenerator
from utils.file_utils import read_code, write_file, ensure_directory
import utils.supabase_client as db


class FormalVerificationOrchestrator:
    """
    Main orchestrator for the formal verification pipeline.

    Coordinates:
    1. CodeAnalyzer      — parse and analyse Python code
    2. SpecExtractor     — extract formal specs via LLM
    3. Z3Generator       — generate Z3 verification code
    4. Z3Executor        — run Z3 code safely with timeout
    5. FeedbackAnalyzer  — analyse results and suggest improvements
    6. ReportGenerator   — produce human-readable report
    """

    def __init__(self, target_path: str, output_dir: str = "output",
                 on_event: Optional[Callable] = None):
        self.target_path = target_path
        self.output_dir = output_dir
        self.target_name = Path(target_path).stem
        self._on_event = on_event

        # Pre-set by the API layer to avoid duplicate DB rows
        self._run_id: Optional[str] = None
        self._target_id: Optional[str] = None

        self.code_analyzer      = CodeAnalyzer()
        self.spec_extractor     = SpecificationExtractor()
        self.z3_generator       = Z3Generator()
        self.z3_executor        = Z3Executor()
        self.bug_proof_generator = BugProofGenerator()
        self.feedback_analyzer  = FeedbackAnalyzer()
        self.report_generator   = ReportGenerator(f"{output_dir}/reports")

        self.code_analysis     = None
        self.specifications    = None
        self.z3_code           = None
        self.execution_results = None
        self.bug_proofs        = None
        self.feedback          = None

        ensure_directory(f"{output_dir}/z3_code")
        ensure_directory(f"{output_dir}/reports")

    # ── helpers ──────────────────────────────────────────────────────────────

    def _emit(self, event: str, data: dict) -> None:
        if self._on_event:
            try:
                self._on_event(event, data)
            except Exception:
                pass

    def _agent_start(self, order: int, name: str) -> None:
        db.set_agent_status(order, "running")
        self._emit("agent_start", {"agent": order, "name": name})
        print(f"\n▶  Agent {order}: {name}")

    def _agent_done(self, order: int, name: str) -> None:
        db.set_agent_status(order, "complete")
        self._emit("agent_complete", {"agent": order, "name": name})

    def _agent_error(self, order: int, name: str, error: str) -> None:
        db.set_agent_status(order, "error")
        self._emit("agent_error", {"agent": order, "name": name, "error": error})

    # ── main run ─────────────────────────────────────────────────────────────

    def run(self, iterations: int = 3) -> Dict[str, Any]:
        print("\n" + "=" * 60)
        print("FORMAL VERIFICATION PIPELINE")
        print("=" * 60)
        print(f"Target:     {self.target_path}")
        print(f"Output:     {self.output_dir}")
        print(f"Iterations: {iterations}")
        print("=" * 60)

        db.reset_all_agents()
        self._emit("run_start", {"run_id": self._run_id, "iterations": iterations})

        try:
            code = read_code(self.target_path)
        except FileNotFoundError:
            db.update_run_status(self._run_id, "failed")
            self._emit("error", {"message": f"Target file not found: {self.target_path}"})
            return {"error": "Target file not found"}

        accumulated_feedback: list = []
        active_agent: Optional[int] = None
        active_agent_name: str = ""

        try:
            for iteration in range(1, iterations + 1):
                print(f"\n{'=' * 60}")
                print(f"ITERATION {iteration}/{iterations}")
                print("=" * 60)
                self._emit("iteration_start", {"iteration": iteration, "total": iterations})

                # Agent 1 — Code Analysis
                active_agent, active_agent_name = 1, "CodeAnalyzer"
                self._agent_start(1, "CodeAnalyzer")
                self.code_analysis = self.code_analyzer.analyze(code)
                print(self.code_analyzer.get_summary())

                if not self.code_analysis.get("parse_success", False):
                    err = self.code_analysis.get("error", "parse failed")
                    self._agent_error(1, "CodeAnalyzer", err)
                    active_agent = None
                    self._emit("error", {"message": f"Code parsing failed: {err}"})
                    break

                db.save_code_analysis(self._run_id, self.code_analysis)
                self._agent_done(1, "CodeAnalyzer")
                active_agent = None

                # Agent 2 — Specification Extraction
                active_agent, active_agent_name = 2, "SpecExtractor"
                self._agent_start(2, "SpecExtractor")
                self.specifications = self.spec_extractor.extract(
                    self.code_analysis,
                    feedback=accumulated_feedback if iteration > 1 else None,
                )
                print(self.spec_extractor.get_summary())
                db.save_specifications(self._run_id, iteration, self.specifications)
                self._agent_done(2, "SpecExtractor")
                active_agent = None

                # Agent 3 — Z3 Code Generation
                active_agent, active_agent_name = 3, "Z3Generator"
                self._agent_start(3, "Z3Generator")
                self.z3_code = self.z3_generator.generate(
                    self.specifications,
                    self.code_analysis,
                    feedback=accumulated_feedback if iteration > 1 else None,
                )
                print(self.z3_generator.get_summary())

                for name, z3_code in self.z3_code.items():
                    z3_path = f"{self.output_dir}/z3_code/{self.target_name}_{name}_iter{iteration}.py"
                    write_file(z3_path, z3_code)
                    db.save_z3_verification(self._run_id, iteration, name, z3_code, z3_path)
                    print(f"   Saved: {z3_path}")

                self._agent_done(3, "Z3Generator")
                active_agent = None

                # Agent 4 — Z3 Execution
                active_agent, active_agent_name = 4, "Z3Executor"
                self._agent_start(4, "Z3Executor")
                self.execution_results = self.z3_executor.execute(self.z3_code)
                print(self.z3_executor.get_summary())

                for name, result in self.execution_results.items():
                    db.save_execution_result(self._run_id, None, name, result)

                self._agent_done(4, "Z3Executor")
                active_agent = None

                # Agent 4.5 — Bug Proof Generation (runs for SAT/violation results)
                self._emit("agent_start", {"agent": "4.5", "name": "BugProofGenerator"})
                self.bug_proofs = self.bug_proof_generator.generate_proofs(
                    self.execution_results,
                    self.z3_code,
                    self.specifications,
                )
                print(self.bug_proof_generator.get_summary())
                self._emit("agent_complete", {"agent": "4.5", "name": "BugProofGenerator"})

                # Agent 5 — Feedback Analysis
                active_agent, active_agent_name = 5, "FeedbackAnalyzer"
                self._agent_start(5, "FeedbackAnalyzer")
                self.feedback = self.feedback_analyzer.analyze(
                    self.execution_results,
                    self.specifications,
                    iteration,
                )
                print(self.feedback_analyzer.get_summary())
                db.save_feedback_analysis(self._run_id, iteration, self.feedback)
                self._agent_done(5, "FeedbackAnalyzer")
                active_agent = None

                new_feedback = self.feedback_analyzer.get_feedback_for_next_iteration()
                accumulated_feedback.extend(new_feedback)

                self._emit("iteration_complete", {
                    "iteration": iteration,
                    "feedback_count": len(new_feedback),
                })

                if not new_feedback:
                    print("\nNo issues to address — verification complete!")
                    break
                elif iteration < iterations:
                    print(f"\nProceeding to iteration {iteration + 1} with feedback...")

            # Agent 6 — Report Generation
            active_agent, active_agent_name = 6, "ReportGenerator"
            self._agent_start(6, "ReportGenerator")
            report_path = self.report_generator.generate(
                self.code_analysis,
                self.specifications,
                self.execution_results,
                self.feedback,
                self.target_name,
                bug_proofs=self.bug_proofs,
            )
            print(f"   Report saved: {report_path}")
            db.save_report(self._run_id, self.target_name, "", report_path)
            self._agent_done(6, "ReportGenerator")
            active_agent = None

        except Exception as exc:
            if active_agent is not None:
                self._agent_error(active_agent, active_agent_name, str(exc))
                active_agent = None
            db.update_run_status(self._run_id, "failed")
            self._emit("error", {"message": str(exc)})
            raise

        self._print_final_summary()
        db.update_run_status(self._run_id, "complete")
        self._emit("run_complete", {"run_id": self._run_id})

        return {
            "code_analysis":     self.code_analysis,
            "specifications":    self.specifications,
            "z3_code":           self.z3_code,
            "execution_results": self.execution_results,
            "bug_proofs":        self.bug_proof_generator.get_proofs_as_dict() if self.bug_proofs else {},
            "feedback":          self.feedback,
            "report_path":       report_path if active_agent is None else None,
        }

    # ── summary ──────────────────────────────────────────────────────────────

    def _print_final_summary(self):
        print("\n" + "=" * 60)
        print("VERIFICATION COMPLETE")
        print("=" * 60)

        if self.execution_results:
            total    = len(self.execution_results)
            verified = sum(1 for r in self.execution_results.values()
                           if getattr(r, "verification_passed", None) is True)
            violated = sum(1 for r in self.execution_results.values()
                           if getattr(r, "verification_passed", None) is False)
            errors   = sum(1 for r in self.execution_results.values()
                           if not getattr(r, "success", True))

            print(f"\nTotal Verifications : {total}")
            print(f"Verified            : {verified}")
            print(f"Violations          : {violated}")
            print(f"Errors              : {errors}")

            if violated == 0 and errors == 0:
                print("\nAll properties verified successfully!")
            elif violated > 0:
                print(f"\n{violated} property violation(s) found — review required!")

        print(f"\nOutput: {self.output_dir}/")
        print("=" * 60)


def run_verification(target_path: str, output_dir: str = "output", iterations: int = 3):
    orchestrator = FormalVerificationOrchestrator(target_path, output_dir)
    return orchestrator.run(iterations)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        run_verification(sys.argv[1])
    else:
        print("Usage: python orchestrator.py <target_file.py>")
