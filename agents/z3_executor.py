"""
Agent 4: Z3 Executor
Safely executes Z3 verification code and captures results
"""

import sys
import io
import traceback
from typing import Dict, Any, Optional
from contextlib import redirect_stdout, redirect_stderr
from dataclasses import dataclass

# Import Z3 at module level
try:
    from z3 import (
        Int, Real, Bool, Solver, And, Or, Not, Implies, If,
        sat, unsat, unknown, ForAll, Exists, IntVal, RealVal, 
        BoolVal, ToReal, ToInt, simplify
    )
    Z3_AVAILABLE = True
except ImportError:
    Z3_AVAILABLE = False


@dataclass
class ExecutionResult:
    """Result of Z3 code execution"""
    success: bool
    output: str
    error: Optional[str]
    verification_passed: Optional[bool]
    counterexample: Optional[str]
    execution_time: float


class Z3Executor:
    """
    Agent 4: Executes Z3 solver code safely
    
    Responsibilities:
    - Execute Z3 code in isolated environment
    - Capture stdout/stderr
    - Extract SAT/UNSAT results
    - Parse counterexamples
    - Handle timeouts and errors
    """
    
    def __init__(self, timeout: int = 30):
        self.timeout = timeout
        self.execution_results = {}
    
    def execute(self, z3_code_dict: Dict[str, str]) -> Dict[str, ExecutionResult]:
        """
        Execute all Z3 verification code
        
        Args:
            z3_code_dict: Dictionary mapping names to Z3 code
            
        Returns:
            Dictionary mapping names to execution results
        """
        self.execution_results = {}
        
        for name, code in z3_code_dict.items():
            print(f"\n▶️ Executing: {name}")
            result = self._execute_single(name, code)
            self.execution_results[name] = result
            
            # Print immediate feedback
            if result.success:
                status = "✅ VERIFIED" if result.verification_passed else "❌ VIOLATION FOUND"
                print(f"   {status}")
            else:
                print(f"   ⚠️ Execution error")
        
        return self.execution_results
    
    def _execute_single(self, name: str, code: str) -> ExecutionResult:
        """Execute a single Z3 verification"""
        import time
        import threading
        start_time = time.time()

        if not Z3_AVAILABLE:
            return ExecutionResult(
                success=False,
                output="",
                error="Z3 not installed. Run: pip install z3-solver",
                verification_passed=None,
                counterexample=None,
                execution_time=0.0,
            )

        stdout_capture = io.StringIO()
        stderr_capture = io.StringIO()
        result_holder: list = [None]

        timeout_ms = self.timeout * 1000

        def _solver_factory(*args, **kwargs):
            s = Solver(*args, **kwargs)
            s.set("timeout", timeout_ms)
            return s

        def _run():
            try:
                exec_globals = {
                    '__name__': '__main__',
                    'Int': Int, 'Real': Real, 'Bool': Bool,
                    'Solver': _solver_factory,
                    'And': And, 'Or': Or, 'Not': Not,
                    'Implies': Implies, 'If': If,
                    'sat': sat, 'unsat': unsat, 'unknown': unknown,
                    'ForAll': ForAll, 'Exists': Exists,
                    'IntVal': IntVal, 'RealVal': RealVal, 'BoolVal': BoolVal,
                    'ToReal': ToReal, 'ToInt': ToInt, 'simplify': simplify,
                }
                with redirect_stdout(stdout_capture), redirect_stderr(stderr_capture):
                    exec(code, exec_globals)
                result_holder[0] = ('ok',)
            except Exception as e:
                result_holder[0] = ('error', e, traceback.format_exc())

        thread = threading.Thread(target=_run, daemon=True)
        thread.start()
        thread.join(timeout=self.timeout)

        execution_time = time.time() - start_time

        if thread.is_alive():
            return ExecutionResult(
                success=False,
                output=stdout_capture.getvalue(),
                error=f"Execution timed out after {self.timeout}s",
                verification_passed=None,
                counterexample=None,
                execution_time=execution_time,
            )

        if result_holder[0] and result_holder[0][0] == 'error':
            _, exc, tb = result_holder[0]
            return ExecutionResult(
                success=False,
                output=stdout_capture.getvalue(),
                error=f"{type(exc).__name__}: {exc}\n{tb}",
                verification_passed=None,
                counterexample=None,
                execution_time=execution_time,
            )

        stdout_output = stdout_capture.getvalue()
        stderr_output = stderr_capture.getvalue()

        # Prefer the authoritative machine-readable sentinel emitted by the generated
        # code. Only fall back to the legacy stdout heuristics when no sentinel exists
        # (e.g. older generations), so printed prose can never silently flip a verdict.
        sentinel = self._parse_sentinel(stdout_output)
        if sentinel is not None:
            verification_passed = sentinel["verification_passed"]
            counterexample = sentinel["counterexample"]
        else:
            verification_passed = self._parse_verification_result(stdout_output)
            counterexample = self._extract_counterexample(stdout_output)

        return ExecutionResult(
            success=True,
            output=stdout_output + stderr_output,
            error=None,
            verification_passed=verification_passed,
            counterexample=counterexample,
            execution_time=execution_time,
        )
    
    _SENTINEL_PREFIX = "__Z3_RESULT__"

    def _parse_sentinel(self, output: str) -> Optional[dict]:
        """
        Read the authoritative machine-readable verdict emitted by generated code.

        Generated programs print a final line of the form:
            __Z3_RESULT__{"verdict": "verified|violation|unknown", "counterexample": <obj|null>}

        We scan for the LAST such line (the program's final word) and json.loads it.
        Returns a dict {"verification_passed": Optional[bool], "counterexample": Optional[str]}
        or None when no parseable sentinel is present (so callers fall back to heuristics).
        """
        import json

        sentinel_line = None
        for line in output.splitlines():
            stripped = line.strip()
            if stripped.startswith(self._SENTINEL_PREFIX):
                sentinel_line = stripped

        if sentinel_line is None:
            return None

        payload = sentinel_line[len(self._SENTINEL_PREFIX):].strip()
        try:
            data = json.loads(payload)
        except (ValueError, TypeError):
            return None

        verdict = str(data.get("verdict", "")).lower()
        if verdict == "verified":
            verification_passed: Optional[bool] = True
        elif verdict == "violation":
            verification_passed = False
        else:
            verification_passed = None

        ce = data.get("counterexample")
        if ce is None:
            counterexample: Optional[str] = None
        elif isinstance(ce, str):
            counterexample = ce
        else:
            counterexample = json.dumps(ce)

        return {"verification_passed": verification_passed, "counterexample": counterexample}

    def _parse_verification_result(self, output: str) -> Optional[bool]:
        """Parse output to determine if verification passed"""
        import re
        output_lower = output.lower()

        # Explicit human-readable markers take priority
        if 'not verified' in output_lower or 'violation' in output_lower or 'violated' in output_lower:
            return False
        if 'verified' in output_lower:
            return True
        if '✅' in output:
            return True
        if '❌' in output:
            return False

        # Z3 solver.check() prints exactly "sat", "unsat", or "unknown" as a word.
        # Use word boundaries to avoid matching substrings like "satisfiable" or "assert".
        if re.search(r'\bunsat\b', output_lower):
            return True   # UNSAT means no counterexample — property holds
        if re.search(r'\bsat\b', output_lower):
            return False  # SAT means counterexample found

        return None
    
    def _extract_counterexample(self, output: str) -> Optional[str]:
        """Extract counterexample from output if present"""
        lines = output.split('\n')
        counterexample_lines = []
        in_counterexample = False
        
        for line in lines:
            line_lower = line.lower()
            if 'counterexample' in line_lower or 'model' in line_lower:
                in_counterexample = True
            elif in_counterexample and line.strip():
                if line.startswith('  ') or '=' in line:
                    counterexample_lines.append(line.strip())
                elif not line.startswith(' '):
                    break
        
        if counterexample_lines:
            return '\n'.join(counterexample_lines)
        
        return None
    
    def get_summary(self) -> str:
        """Get summary of execution results"""
        summary = []
        summary.append("⚡ Z3 Execution Summary")
        summary.append("=" * 40)
        
        total = len(self.execution_results)
        successful = sum(1 for r in self.execution_results.values() if r.success)
        verified = sum(1 for r in self.execution_results.values() if r.verification_passed == True)
        violations = sum(1 for r in self.execution_results.values() if r.verification_passed == False)
        
        summary.append(f"Total executions: {total}")
        summary.append(f"Successful: {successful}")
        summary.append(f"Verified (no violations): {verified}")
        summary.append(f"Violations found: {violations}")
        
        summary.append("\nDetails:")
        for name, result in self.execution_results.items():
            if result.success:
                status = "✅ VERIFIED" if result.verification_passed else "❌ VIOLATION"
                summary.append(f"  • {name}: {status} ({result.execution_time:.2f}s)")
            else:
                summary.append(f"  • {name}: ⚠️ ERROR")
        
        return '\n'.join(summary)
    
    def get_results_for_feedback(self) -> list:
        """Get results formatted for feedback to other agents"""
        feedback = []
        
        for name, result in self.execution_results.items():
            feedback_item = {
                'verification_name': name,
                'success': result.success,
                'verification_passed': result.verification_passed,
                'error': result.error,
                'output_snippet': result.output[:500] if result.output else None,
                'counterexample': result.counterexample
            }
            feedback.append(feedback_item)
        
        return feedback
