"""
Agent 6: Report Generator
Creates human-readable verification reports
"""

from typing import Dict, List, Any
from datetime import datetime
from pathlib import Path
from utils.file_utils import write_file


class ReportGenerator:
    """
    Agent 6: Generates comprehensive verification reports
    
    Responsibilities:
    - Create Markdown documentation
    - Generate summary statistics
    - Document findings and recommendations
    - Create visual representations
    - Export results in various formats
    """
    
    def __init__(self, output_dir: str = "output/reports"):
        self.output_dir = output_dir
        self.report_content = ""
    
    def generate(self,
                 code_analysis: Dict[str, Any],
                 specifications: Dict[str, Any],
                 execution_results: Dict[str, Any],
                 feedback_analysis: Dict[str, Any],
                 target_name: str,
                 bug_proofs: Dict[str, Any] = None) -> str:
        """
        Generate comprehensive verification report
        
        Args:
            code_analysis: Results from CodeAnalyzer
            specifications: Results from SpecificationExtractor
            execution_results: Results from Z3Executor
            feedback_analysis: Results from FeedbackAnalyzer
            target_name: Name of the target being verified
            
        Returns:
            Path to generated report
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_path = f"{self.output_dir}/{target_name}_report_{timestamp}.md"
        
        # Build report
        self.report_content = self._build_report(
            code_analysis, specifications, execution_results,
            feedback_analysis, target_name, bug_proofs or {}
        )
        
        # Save report
        write_file(report_path, self.report_content)
        
        return report_path
    
    def _build_report(self, code_analysis: Dict, specs: Dict,
                      results: Dict, feedback: Dict, target: str,
                      bug_proofs: Dict = None) -> str:
        """Build the complete report content"""
        sections = []
        
        # Header
        sections.append(self._build_header(target))
        
        # Executive Summary
        sections.append(self._build_executive_summary(results, feedback))
        
        # Code Analysis Section
        sections.append(self._build_code_analysis_section(code_analysis))
        
        # Specifications Section
        sections.append(self._build_specifications_section(specs))
        
        # Verification Results Section
        sections.append(self._build_results_section(results))

        # Bug Proof Certificates (only if bugs were found)
        if bug_proofs:
            sections.append(self._build_proofs_section(bug_proofs))

        # Findings and Recommendations
        sections.append(self._build_findings_section(feedback))

        # Appendix - Generated Z3 Code
        sections.append(self._build_appendix(results))
        
        return '\n\n'.join(sections)
    
    def _build_header(self, target: str) -> str:
        """Build report header"""
        return f"""# 🔍 Formal Verification Report

**Target:** `{target}`  
**Generated:** {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}  
**Tool:** FormalTestGeneratorZ3

---"""
    
    def _build_executive_summary(self, results: Dict, feedback: Dict) -> str:
        """Build executive summary section"""
        total = len(results)
        verified = sum(1 for r in results.values() if hasattr(r, 'verification_passed') and r.verification_passed)
        violated = sum(1 for r in results.values() if hasattr(r, 'verification_passed') and r.verification_passed == False)
        errors = sum(1 for r in results.values() if hasattr(r, 'success') and not r.success)
        
        # Determine overall status
        if errors > 0:
            status = "⚠️ INCOMPLETE"
            status_desc = "Some verifications failed to execute"
        elif violated > 0:
            status = "❌ VIOLATIONS FOUND"
            status_desc = "Property violations detected"
        elif verified == total:
            status = "✅ ALL VERIFIED"
            status_desc = "All properties verified successfully"
        else:
            status = "🔍 PARTIAL"
            status_desc = "Partial verification completed"
        
        return f"""## 📋 Executive Summary

### Overall Status: {status}

{status_desc}

| Metric | Value |
|--------|-------|
| Total Verifications | {total} |
| Verified | {verified} |
| Violations | {violated} |
| Errors | {errors} |
| Success Rate | {(verified/total*100) if total > 0 else 0:.1f}% |

### Key Findings

{self._format_key_findings(feedback)}"""
    
    def _format_key_findings(self, feedback: Dict) -> str:
        """Format key findings from feedback"""
        findings = []
        
        priority_issues = feedback.get('priority_issues', [])[:5]
        for issue in priority_issues:
            icon = "🔴" if issue['priority'] <= 2 else "🟡" if issue['priority'] == 3 else "🟢"
            findings.append(f"- {icon} {issue['description']}")
        
        if not findings:
            findings.append("- No critical issues identified")
        
        return '\n'.join(findings)
    
    def _build_code_analysis_section(self, analysis: Dict) -> str:
        """Build code analysis section"""
        functions = analysis.get('functions', [])
        classes = analysis.get('classes', [])
        metrics = analysis.get('code_metrics', {})
        
        func_table = ""
        if functions:
            func_rows = []
            for f in functions:
                args = ', '.join([a['name'] for a in f.get('args', [])])
                func_rows.append(f"| `{f['name']}` | `{args}` | `{f.get('return_type', 'Any')}` |")
            func_table = """
| Function | Arguments | Return Type |
|----------|-----------|-------------|
""" + '\n'.join(func_rows)
        
        class_list = ""
        if classes:
            class_items = []
            for c in classes:
                methods = ', '.join([m['name'] for m in c.get('methods', [])])
                class_items.append(f"- **{c['name']}**: {methods}")
            class_list = '\n'.join(class_items)
        
        return f"""## 📊 Code Analysis

### Metrics

| Metric | Value |
|--------|-------|
| Total Lines | {metrics.get('total_lines', 'N/A')} |
| Code Lines | {metrics.get('code_lines', 'N/A')} |
| Functions | {metrics.get('function_count', len(functions))} |
| Classes | {metrics.get('class_count', len(classes))} |
| Complexity | {metrics.get('complexity_estimate', 'N/A')} |

### Functions
{func_table if func_table else "_No top-level functions found_"}

### Classes
{class_list if class_list else "_No classes found_"}"""
    
    def _build_specifications_section(self, specs: Dict) -> str:
        """Build specifications section"""
        func_specs = specs.get('function_specs', [])
        safety_props = specs.get('safety_properties', [])
        
        func_spec_content = ""
        for fs in func_specs:
            name = fs.get('function_name', 'Unknown')
            preconditions = fs.get('preconditions', [])
            postconditions = fs.get('postconditions', [])
            
            pre_list = '\n'.join([f"  - {p.get('description', 'N/A')}" for p in preconditions]) or "  - None specified"
            post_list = '\n'.join([f"  - {p.get('description', 'N/A')}" for p in postconditions]) or "  - None specified"
            
            func_spec_content += f"""
### `{name}`

**Preconditions:**
{pre_list}

**Postconditions:**
{post_list}
"""
        
        safety_content = ""
        if safety_props:
            for prop in safety_props:
                severity = prop.get('severity', 'unknown')
                icon = "🔴" if severity == 'critical' else "🟡" if severity == 'high' else "🟢"
                safety_content += f"- {icon} **{prop.get('name', 'Unknown')}**: {prop.get('description', 'N/A')}\n"
        else:
            safety_content = "_No safety properties extracted_"
        
        return f"""## 📋 Extracted Specifications

{func_spec_content if func_spec_content else "_No function specifications extracted_"}

### Safety Properties

{safety_content}"""
    
    def _build_results_section(self, results: Dict) -> str:
        """Build verification results section"""
        result_rows = []
        
        for name, result in results.items():
            if hasattr(result, 'success'):
                if result.success:
                    status = "✅ Verified" if result.verification_passed else "❌ Violation"
                else:
                    status = "⚠️ Error"
                time_str = f"{result.execution_time:.2f}s"
                counterexample = result.counterexample or "-"
            else:
                status = "Unknown"
                time_str = "-"
                counterexample = "-"
            
            result_rows.append(f"| `{name}` | {status} | {time_str} |")
        
        results_table = """
| Verification | Status | Time |
|--------------|--------|------|
""" + '\n'.join(result_rows)
        
        return f"""## ⚡ Verification Results

{results_table}

### Counterexamples

{self._format_counterexamples(results)}"""
    
    def _format_counterexamples(self, results: Dict) -> str:
        """Format counterexamples if any"""
        counterexamples = []
        
        for name, result in results.items():
            if hasattr(result, 'counterexample') and result.counterexample:
                counterexamples.append(f"""
#### {name}

```
{result.counterexample}
```
""")
        
        if not counterexamples:
            return "_No counterexamples found - all properties verified!_"
        
        return '\n'.join(counterexamples)
    
    def _build_proofs_section(self, bug_proofs: Dict) -> str:
        """Render formal existence proofs for every detected bug."""
        severity_icon = {"critical": "🔴", "high": "🟠", "medium": "🟡", "low": "🟢"}
        blocks = []

        for name, proof in bug_proofs.items():
            icon = severity_icon.get(proof.get("severity", "high"), "🟠")
            witness_table = ""
            witness = proof.get("witness", {})
            if witness:
                rows = "\n".join(
                    f"| `{var}` | `{val}` |"
                    for var, val in witness.items()
                )
                witness_table = f"""
**Witness (Z3 Model):**

| Variable | Value |
|----------|-------|
{rows}
"""

            raw_ce = proof.get("raw_counterexample", "").strip()
            raw_block = f"\n```\n{raw_ce}\n```" if raw_ce else ""

            blocks.append(f"""### {icon} `{name}`

**Proof Type:** Constructive Existence Proof (Z3 SAT witness)
**Severity:** {proof.get('severity', 'high').upper()}
**Violated Property:** {proof.get('affected_property', name)}

**Formal Statement:**

> {proof.get('formal_statement', '_No formal statement generated._')}

{witness_table}
**Violation Trace:**

{proof.get('violation_trace', '_No trace available._')}

**Fix Hint:**

> {proof.get('fix_hint', '_Review the violated property manually._')}

**Raw Z3 Counterexample:**{raw_block}

---""")

        return "## 🧾 Bug Proof Certificates\n\n" + "\n\n".join(blocks)

    def _build_findings_section(self, feedback: Dict) -> str:
        """Build findings and recommendations section"""
        priority_issues = feedback.get('priority_issues', [])
        suggestions = feedback.get('improvement_suggestions', [])
        
        issues_content = ""
        for issue in priority_issues[:10]:
            priority = issue.get('priority', 5)
            icon = "🔴" if priority <= 1 else "🟠" if priority == 2 else "🟡" if priority == 3 else "🟢"
            issues_content += f"""
{icon} **{issue.get('type', 'Issue').title()}**

- Description: {issue.get('description', 'N/A')}
- Recommended Action: {issue.get('action', 'Review manually')}
"""
        
        suggestions_content = ""
        for suggestion in suggestions[:5]:
            suggestions_content += f"""
- **[{suggestion.get('severity', 'info').upper()}]** {suggestion.get('issue', 'N/A')}
  - Suggestion: {suggestion.get('suggestion', 'N/A')}
"""
        
        return f"""## 🎯 Findings & Recommendations

### Priority Issues

{issues_content if issues_content else "_No priority issues identified_"}

### Improvement Suggestions

{suggestions_content if suggestions_content else "_No specific suggestions_"}"""
    
    def _build_appendix(self, results: Dict) -> str:
        """Build appendix with generated Z3 code"""
        return f"""## 📎 Appendix

### Generated Z3 Verification Code

The Z3 verification code has been saved to the `output/z3_code/` directory.

Total verifications generated: {len(results)}

---

*Report generated by FormalTestGeneratorZ3*
*For questions or issues, please review the documentation.*"""
    
    def get_summary(self) -> str:
        """Get brief summary of report generation"""
        return f"📄 Report generated ({len(self.report_content)} characters)"
