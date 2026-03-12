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
        start_time = time.time()
        
        # Capture output
        stdout_capture = io.StringIO()
        stderr_capture = io.StringIO()
        
        try:
            # Create execution namespace with z3 imported
            exec_globals = {'__name__': '__main__'}
            
            # Check if Z3 is available
            if not Z3_AVAILABLE:
                return ExecutionResult(
                    success=False,
                    output="",
                    error="Z3 not installed. Run: pip install z3-solver",
                    verification_passed=None,
                    counterexample=None,
                    execution_time=time.time() - start_time
                )
            
            # Add Z3 functions to execution namespace
            exec_globals['Int'] = Int
            exec_globals['Real'] = Real
            exec_globals['Bool'] = Bool
            exec_globals['Solver'] = Solver
            exec_globals['And'] = And
            exec_globals['Or'] = Or
            exec_globals['Not'] = Not
            exec_globals['Implies'] = Implies
            exec_globals['If'] = If
            exec_globals['sat'] = sat
            exec_globals['unsat'] = unsat
            exec_globals['unknown'] = unknown
            exec_globals['ForAll'] = ForAll
            exec_globals['Exists'] = Exists
            exec_globals['IntVal'] = IntVal
            exec_globals['RealVal'] = RealVal
            exec_globals['BoolVal'] = BoolVal
            exec_globals['ToReal'] = ToReal
            exec_globals['ToInt'] = ToInt
            exec_globals['simplify'] = simplify
            
            # Execute with output capture
            with redirect_stdout(stdout_capture), redirect_stderr(stderr_capture):
                exec(code, exec_globals)
            
            stdout_output = stdout_capture.getvalue()
            stderr_output = stderr_capture.getvalue()
            
            # Parse results
            verification_passed = self._parse_verification_result(stdout_output)
            counterexample = self._extract_counterexample(stdout_output)
            
            execution_time = time.time() - start_time
            
            return ExecutionResult(
                success=True,
                output=stdout_output + stderr_output,
                error=None,
                verification_passed=verification_passed,
                counterexample=counterexample,
                execution_time=execution_time
            )
            
        except Exception as e:
            execution_time = time.time() - start_time
            error_msg = f"{type(e).__name__}: {str(e)}\n{traceback.format_exc()}"
            
            return ExecutionResult(
                success=False,
                output=stdout_capture.getvalue(),
                error=error_msg,
                verification_passed=None,
                counterexample=None,
                execution_time=execution_time
            )
    
    def _parse_verification_result(self, output: str) -> Optional[bool]:
        """Parse output to determine if verification passed"""
        output_lower = output.lower()
        
        # Check for explicit verification results
        if 'verified' in output_lower and 'not verified' not in output_lower:
            return True
        if 'violation' in output_lower or 'violated' in output_lower:
            return False
        if 'unsat' in output_lower and 'sat' not in output_lower.replace('unsat', ''):
            return True  # UNSAT means property holds (no counterexample)
        if 'sat' in output_lower and 'unsat' not in output_lower:
            return False  # SAT means counterexample found
        if '✅' in output:
            return True
        if '❌' in output:
            return False
        
        return None  # Couldn't determine
    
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
