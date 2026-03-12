"""
Agent 5: Feedback Analyzer
Analyzes Z3 execution results and generates improvement suggestions
"""

from typing import Dict, List, Any
from langchain_core.messages import HumanMessage, SystemMessage
from utils.llm_config import get_llm
import json


class FeedbackAnalyzer:
    """
    Agent 5: Analyzes Z3 results and provides feedback
    
    Responsibilities:
    - Analyze execution results
    - Identify patterns in failures
    - Generate improvement suggestions
    - Prioritize issues by severity
    - Feed improvements back to specification extractor
    """
    
    def __init__(self):
        self.llm = get_llm(temperature=0.3)
        self.analysis = {}
    
    def analyze(self, execution_results: Dict[str, Any], 
                specifications: Dict[str, Any],
                iteration: int) -> Dict[str, Any]:
        """
        Analyze execution results and generate feedback
        
        Args:
            execution_results: Results from Z3Executor
            specifications: Original specifications
            iteration: Current iteration number
            
        Returns:
            Dictionary containing analysis and improvement suggestions
        """
        self.analysis = {
            'iteration': iteration,
            'total_verifications': len(execution_results),
            'successful': 0,
            'failed': 0,
            'errors': 0,
            'verified_properties': [],
            'violated_properties': [],
            'execution_errors': [],
            'improvement_suggestions': [],
            'priority_issues': []
        }
        
        # Categorize results
        for name, result in execution_results.items():
            if hasattr(result, 'success'):
                if result.success:
                    self.analysis['successful'] += 1
                    if result.verification_passed:
                        self.analysis['verified_properties'].append({
                            'name': name,
                            'message': 'Property verified successfully'
                        })
                    else:
                        self.analysis['violated_properties'].append({
                            'name': name,
                            'counterexample': result.counterexample,
                            'output': result.output[:500] if result.output else None
                        })
                else:
                    self.analysis['errors'] += 1
                    self.analysis['execution_errors'].append({
                        'name': name,
                        'error': result.error
                    })
            else:
                # Handle dict format
                if result.get('success', False):
                    self.analysis['successful'] += 1
                else:
                    self.analysis['errors'] += 1
        
        # Generate improvement suggestions using LLM
        self.analysis['improvement_suggestions'] = self._generate_improvements(
            execution_results, specifications
        )
        
        # Prioritize issues
        self.analysis['priority_issues'] = self._prioritize_issues()
        
        return self.analysis
    
    def _generate_improvements(self, results: Dict, specs: Dict) -> List[Dict]:
        """Use LLM to generate improvement suggestions"""
        
        system_message = SystemMessage(content="""You are a formal verification expert. Analyze Z3 execution results and suggest improvements.

OUTPUT FORMAT (JSON array):
[
    {
        "category": "specification|code|safety|performance",
        "severity": "critical|high|medium|low",
        "issue": "description of the issue",
        "suggestion": "specific improvement suggestion",
        "affected_verification": "name of affected verification"
    }
]

Consider:
1. Why did verifications fail?
2. Are specifications too weak or too strong?
3. Is the Z3 code correctly modeling the program?
4. What additional properties should be verified?
5. Are there missing edge cases?

Return ONLY valid JSON array.""")

        # Prepare summary of results
        results_summary = []
        for name, result in results.items():
            if hasattr(result, 'success'):
                results_summary.append({
                    'name': name,
                    'success': result.success,
                    'verified': result.verification_passed,
                    'error': result.error[:200] if result.error else None,
                    'counterexample': result.counterexample
                })

        prompt = f"""
EXECUTION RESULTS:
{json.dumps(results_summary, indent=2)}

ORIGINAL SPECIFICATIONS (summary):
- Function specs: {len(specs.get('function_specs', []))}
- Class specs: {len(specs.get('class_specs', []))}
- Safety properties: {len(specs.get('safety_properties', []))}

Analyze these results and suggest improvements for the next iteration."""

        try:
            response = self.llm.invoke([system_message, HumanMessage(content=prompt)])
            
            # Parse response
            import re
            content = re.sub(r'```json\s*', '', response.content)
            content = re.sub(r'```\s*', '', content)
            
            suggestions = json.loads(content.strip())
            return suggestions if isinstance(suggestions, list) else []
        except Exception as e:
            return [{
                'category': 'analysis',
                'severity': 'low',
                'issue': f'Could not generate suggestions: {str(e)}',
                'suggestion': 'Manual review recommended',
                'affected_verification': 'all'
            }]
    
    def _prioritize_issues(self) -> List[Dict]:
        """Prioritize issues by severity and impact"""
        priority_list = []
        
        # Critical: Execution errors (code doesn't run)
        for error in self.analysis['execution_errors']:
            priority_list.append({
                'priority': 1,
                'type': 'execution_error',
                'description': f"Verification {error['name']} failed to execute",
                'action': 'Fix Z3 code syntax/logic'
            })
        
        # High: Violated properties (potential bugs)
        for violation in self.analysis['violated_properties']:
            priority_list.append({
                'priority': 2,
                'type': 'property_violation',
                'description': f"Property {violation['name']} violated",
                'action': 'Investigate counterexample, fix code or specification',
                'counterexample': violation.get('counterexample')
            })
        
        # Add suggestions with priority
        for suggestion in self.analysis.get('improvement_suggestions', []):
            severity_map = {'critical': 1, 'high': 2, 'medium': 3, 'low': 4}
            priority = severity_map.get(suggestion.get('severity', 'low'), 4)
            priority_list.append({
                'priority': priority,
                'type': 'suggestion',
                'description': suggestion.get('issue', ''),
                'action': suggestion.get('suggestion', '')
            })
        
        # Sort by priority
        priority_list.sort(key=lambda x: x['priority'])
        
        return priority_list
    
    def get_feedback_for_next_iteration(self) -> List[Dict]:
        """Get structured feedback for the next iteration"""
        feedback = []
        
        # Include execution errors
        for error in self.analysis.get('execution_errors', []):
            feedback.append({
                'type': 'error',
                'verification': error['name'],
                'message': error['error'],
                'action': 'regenerate_z3_code'
            })
        
        # Include violations
        for violation in self.analysis.get('violated_properties', []):
            feedback.append({
                'type': 'violation',
                'verification': violation['name'],
                'counterexample': violation.get('counterexample'),
                'action': 'review_specification'
            })
        
        # Include top improvement suggestions
        for suggestion in self.analysis.get('improvement_suggestions', [])[:5]:
            feedback.append({
                'type': 'suggestion',
                'category': suggestion.get('category'),
                'issue': suggestion.get('issue'),
                'suggestion': suggestion.get('suggestion')
            })
        
        return feedback
    
    def get_summary(self) -> str:
        """Get human-readable summary"""
        summary = []
        summary.append("📊 Feedback Analysis Summary")
        summary.append("=" * 40)
        summary.append(f"Iteration: {self.analysis.get('iteration', 0)}")
        summary.append(f"Total verifications: {self.analysis.get('total_verifications', 0)}")
        summary.append(f"Successful executions: {self.analysis.get('successful', 0)}")
        summary.append(f"Execution errors: {self.analysis.get('errors', 0)}")
        
        verified = len(self.analysis.get('verified_properties', []))
        violated = len(self.analysis.get('violated_properties', []))
        summary.append(f"\n✅ Verified properties: {verified}")
        summary.append(f"❌ Violated properties: {violated}")
        
        priority_issues = self.analysis.get('priority_issues', [])
        if priority_issues:
            summary.append(f"\n🔴 Priority Issues ({len(priority_issues)}):")
            for issue in priority_issues[:3]:
                summary.append(f"  [{issue['priority']}] {issue['description'][:50]}...")
        
        suggestions = self.analysis.get('improvement_suggestions', [])
        if suggestions:
            summary.append(f"\n💡 Improvement Suggestions: {len(suggestions)}")
        
        return '\n'.join(summary)
