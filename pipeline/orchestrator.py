"""
Pipeline Orchestrator
Coordinates the entire formal verification pipeline with feedback loops
"""

import os
import sys
from pathlib import Path
from typing import Dict, List, Any, Optional

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agents.code_analyzer import CodeAnalyzer
from agents.spec_extractor import SpecificationExtractor
from agents.z3_generator import Z3Generator
from agents.z3_executor import Z3Executor
from agents.feedback_analyzer import FeedbackAnalyzer
from agents.report_generator import ReportGenerator
from utils.file_utils import read_code, write_file, ensure_directory


class FormalVerificationOrchestrator:
    """
    Main orchestrator for the formal verification pipeline
    
    Coordinates:
    1. Code Analyzer - Parse and analyze Python code
    2. Specification Extractor - Extract formal specs using LLM
    3. Z3 Generator - Generate Z3 verification code
    4. Z3 Executor - Execute Z3 code safely
    5. Feedback Analyzer - Analyze results and improve
    6. Report Generator - Create human-readable reports
    """
    
    def __init__(self, target_path: str, output_dir: str = "output"):
        self.target_path = target_path
        self.output_dir = output_dir
        self.target_name = Path(target_path).stem
        
        # Initialize agents
        self.code_analyzer = CodeAnalyzer()
        self.spec_extractor = SpecificationExtractor()
        self.z3_generator = Z3Generator()
        self.z3_executor = Z3Executor()
        self.feedback_analyzer = FeedbackAnalyzer()
        self.report_generator = ReportGenerator(f"{output_dir}/reports")
        
        # Pipeline state
        self.code_analysis = None
        self.specifications = None
        self.z3_code = None
        self.execution_results = None
        self.feedback = None
        
        # Ensure output directories exist
        ensure_directory(f"{output_dir}/z3_code")
        ensure_directory(f"{output_dir}/reports")
    
    def run(self, iterations: int = 3) -> Dict[str, Any]:
        """
        Run the complete verification pipeline with feedback loop
        
        Args:
            iterations: Number of feedback loop iterations
            
        Returns:
            Final results dictionary
        """
        print("\n" + "="*60)
        print("🔍 FORMAL VERIFICATION PIPELINE")
        print("="*60)
        print(f"📁 Target: {self.target_path}")
        print(f"📁 Output: {self.output_dir}")
        print(f"🔄 Iterations: {iterations}")
        print("="*60)
        
        # Read target code
        try:
            code = read_code(self.target_path)
        except FileNotFoundError:
            print(f"❌ Error: Target file not found: {self.target_path}")
            return {'error': 'Target file not found'}
        
        # Feedback accumulator
        accumulated_feedback = []
        
        for iteration in range(1, iterations + 1):
            print(f"\n{'='*60}")
            print(f"🔄 ITERATION {iteration}/{iterations}")
            print("="*60)
            
            # AGENT 1: Code Analysis
            print("\n📊 Agent 1: Analyzing code...")
            self.code_analysis = self.code_analyzer.analyze(code)
            print(self.code_analyzer.get_summary())
            
            if not self.code_analysis.get('parse_success', False):
                print(f"❌ Code parsing failed: {self.code_analysis.get('error')}")
                break
            
            # AGENT 2: Specification Extraction
            print("\n📋 Agent 2: Extracting specifications...")
            self.specifications = self.spec_extractor.extract(
                self.code_analysis, 
                feedback=accumulated_feedback if iteration > 1 else None
            )
            print(self.spec_extractor.get_summary())
            
            # AGENT 3: Z3 Code Generation
            print("\n🔧 Agent 3: Generating Z3 code...")
            self.z3_code = self.z3_generator.generate(
                self.specifications,
                self.code_analysis,
                feedback=accumulated_feedback if iteration > 1 else None
            )
            print(self.z3_generator.get_summary())
            
            # Save generated Z3 code
            for name, z3_code in self.z3_code.items():
                z3_path = f"{self.output_dir}/z3_code/{self.target_name}_{name}_iter{iteration}.py"
                write_file(z3_path, z3_code)
                print(f"   💾 Saved: {z3_path}")
            
            # AGENT 4: Z3 Execution
            print("\n⚡ Agent 4: Executing Z3 verifications...")
            self.execution_results = self.z3_executor.execute(self.z3_code)
            print(self.z3_executor.get_summary())
            
            # AGENT 5: Feedback Analysis
            print("\n📊 Agent 5: Analyzing results...")
            self.feedback = self.feedback_analyzer.analyze(
                self.execution_results,
                self.specifications,
                iteration
            )
            print(self.feedback_analyzer.get_summary())
            
            # Accumulate feedback for next iteration
            new_feedback = self.feedback_analyzer.get_feedback_for_next_iteration()
            accumulated_feedback.extend(new_feedback)
            
            # Check if we should continue
            if not new_feedback:
                print("\n✅ No issues to address - verification complete!")
                break
            elif iteration < iterations:
                print(f"\n➡️ Proceeding to iteration {iteration + 1} with feedback...")
        
        # AGENT 6: Report Generation
        print("\n📄 Agent 6: Generating report...")
        report_path = self.report_generator.generate(
            self.code_analysis,
            self.specifications,
            self.execution_results,
            self.feedback,
            self.target_name
        )
        print(f"   📄 Report saved: {report_path}")
        
        # Final summary
        self._print_final_summary()
        
        return {
            'code_analysis': self.code_analysis,
            'specifications': self.specifications,
            'z3_code': self.z3_code,
            'execution_results': self.execution_results,
            'feedback': self.feedback,
            'report_path': report_path
        }
    
    def _print_final_summary(self):
        """Print final verification summary"""
        print("\n" + "="*60)
        print("🏁 VERIFICATION COMPLETE")
        print("="*60)
        
        if self.execution_results:
            total = len(self.execution_results)
            verified = sum(1 for r in self.execution_results.values() 
                         if hasattr(r, 'verification_passed') and r.verification_passed)
            violated = sum(1 for r in self.execution_results.values() 
                         if hasattr(r, 'verification_passed') and r.verification_passed == False)
            errors = sum(1 for r in self.execution_results.values() 
                        if hasattr(r, 'success') and not r.success)
            
            print(f"\n📊 Final Results:")
            print(f"   Total Verifications: {total}")
            print(f"   ✅ Verified: {verified}")
            print(f"   ❌ Violations: {violated}")
            print(f"   ⚠️ Errors: {errors}")
            
            if violated == 0 and errors == 0:
                print("\n🎉 All properties verified successfully!")
            elif violated > 0:
                print(f"\n⚠️ {violated} property violation(s) found - review required!")
            
        print(f"\n📁 Output directory: {self.output_dir}/")
        print("="*60)


def run_verification(target_path: str, output_dir: str = "output", iterations: int = 3):
    """
    Convenience function to run verification pipeline
    
    Args:
        target_path: Path to Python file to verify
        output_dir: Output directory for results
        iterations: Number of feedback iterations
    """
    orchestrator = FormalVerificationOrchestrator(target_path, output_dir)
    return orchestrator.run(iterations)


if __name__ == "__main__":
    # Test with a sample file
    import sys
    if len(sys.argv) > 1:
        run_verification(sys.argv[1])
    else:
        print("Usage: python orchestrator.py <target_file.py>")
