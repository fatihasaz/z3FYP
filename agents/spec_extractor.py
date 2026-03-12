"""
Agent 2: Specification Extractor
Uses LLM to extract formal specifications from Python code
"""

from typing import Dict, List, Any, Optional
from langchain_core.messages import HumanMessage, SystemMessage
from utils.llm_config import get_llm
import json
import re


class SpecificationExtractor:
    """
    Agent 2: Extracts formal specifications from Python code using LLM
    
    Responsibilities:
    - Extract preconditions (requirements before execution)
    - Extract postconditions (guarantees after execution)
    - Extract invariants (properties that must always hold)
    - Extract safety properties
    - Identify potential violations
    """
    
    def __init__(self):
        self.llm = get_llm(temperature=0.2)
        self.specifications = {}
    
    def extract(self, code_analysis: Dict[str, Any], feedback: List[Dict] = None) -> Dict[str, Any]:
        """
        Extract formal specifications from analyzed code
        
        Args:
            code_analysis: Output from CodeAnalyzer
            feedback: Optional feedback from previous iterations
            
        Returns:
            Dictionary containing extracted specifications
        """
        raw_code = code_analysis.get('raw_code', '')
        functions = code_analysis.get('functions', [])
        classes = code_analysis.get('classes', [])
        
        self.specifications = {
            'function_specs': [],
            'class_specs': [],
            'global_invariants': [],
            'safety_properties': [],
            'feedback_incorporated': feedback is not None
        }
        
        # Extract specifications for each function
        for func in functions:
            spec = self._extract_function_spec(func, raw_code, feedback)
            self.specifications['function_specs'].append(spec)
        
        # Extract specifications for each class
        for cls in classes:
            spec = self._extract_class_spec(cls, raw_code, feedback)
            self.specifications['class_specs'].append(spec)
        
        # Extract global safety properties
        self.specifications['safety_properties'] = self._extract_safety_properties(raw_code, feedback)
        
        return self.specifications
    
    def _extract_function_spec(self, func: Dict, full_code: str, feedback: List[Dict] = None) -> Dict:
        """Extract specifications for a single function"""
        
        feedback_context = ""
        if feedback:
            feedback_context = f"""
PREVIOUS FEEDBACK TO INCORPORATE:
{json.dumps(feedback, indent=2)}

Use this feedback to improve the specifications.
"""
        
        system_message = SystemMessage(content="""You are a formal methods expert. Extract formal specifications from Python functions.

OUTPUT FORMAT (JSON):
{
    "function_name": "name",
    "preconditions": [
        {"description": "human readable", "formal": "z3_constraint_expression"}
    ],
    "postconditions": [
        {"description": "human readable", "formal": "z3_constraint_expression"}
    ],
    "invariants": [
        {"description": "human readable", "formal": "z3_constraint_expression"}
    ],
    "parameter_constraints": {
        "param_name": {"type": "Int/Real/Bool", "constraints": ["z3_expression"]}
    },
    "return_constraints": {"type": "Int/Real/Bool", "constraints": ["z3_expression"]},
    "potential_violations": ["description of potential issues"]
}

Z3 EXPRESSION RULES:
- Use Z3 Python syntax: Int('x'), Real('y'), Bool('z')
- Comparisons: x > 0, x <= y, x == y
- Logic: And(a, b), Or(a, b), Not(a), Implies(a, b)
- Arithmetic: x + y, x - y, x * y, x / y (use ToReal for division)

Be precise and focus on:
1. Input validation (bounds, types, null checks)
2. Mathematical properties (division by zero, overflow)
3. State changes (for methods)
4. Return value guarantees""")

        prompt = f"""
FUNCTION TO ANALYZE:
Name: {func['name']}
Arguments: {json.dumps(func['args'])}
Return Type: {func.get('return_type', 'Unknown')}
Docstring: {func.get('docstring', 'None')}
Operations: {func.get('body_operations', [])}
Conditions: {func.get('conditions', [])}

FULL CODE CONTEXT:
```python
{full_code}
```
{feedback_context}
Extract formal specifications for this function. Return ONLY valid JSON."""

        try:
            response = self.llm.invoke([system_message, HumanMessage(content=prompt)])
            spec = self._parse_json_response(response.content)
            spec['function_name'] = func['name']
            return spec
        except Exception as e:
            return {
                'function_name': func['name'],
                'preconditions': [],
                'postconditions': [],
                'invariants': [],
                'parameter_constraints': {},
                'return_constraints': {},
                'potential_violations': [f"Extraction error: {str(e)}"],
                'extraction_error': str(e)
            }
    
    def _extract_class_spec(self, cls: Dict, full_code: str, feedback: List[Dict] = None) -> Dict:
        """Extract specifications for a class"""
        
        system_message = SystemMessage(content="""You are a formal methods expert. Extract formal specifications for a Python class.

OUTPUT FORMAT (JSON):
{
    "class_name": "name",
    "class_invariants": [
        {"description": "property that must always hold", "formal": "z3_expression"}
    ],
    "state_variables": {
        "var_name": {"type": "Int/Real/Bool", "initial": "value", "constraints": ["z3_expression"]}
    },
    "method_specs": [
        {
            "method_name": "name",
            "preconditions": [...],
            "postconditions": [...],
            "state_changes": ["description of state changes"]
        }
    ]
}

Focus on:
1. What state the class maintains
2. What invariants must hold between method calls
3. How each method changes the state""")

        methods_info = json.dumps([{
            'name': m['name'],
            'args': m['args'],
            'return_type': m.get('return_type'),
            'operations': m.get('body_operations', [])
        } for m in cls.get('methods', [])])

        prompt = f"""
CLASS TO ANALYZE:
Name: {cls['name']}
Attributes: {cls.get('attributes', [])}
Methods: {methods_info}
Docstring: {cls.get('docstring', 'None')}

FULL CODE:
```python
{full_code}
```

Extract formal specifications. Return ONLY valid JSON."""

        try:
            response = self.llm.invoke([system_message, HumanMessage(content=prompt)])
            spec = self._parse_json_response(response.content)
            spec['class_name'] = cls['name']
            return spec
        except Exception as e:
            return {
                'class_name': cls['name'],
                'class_invariants': [],
                'state_variables': {},
                'method_specs': [],
                'extraction_error': str(e)
            }
    
    def _extract_safety_properties(self, code: str, feedback: List[Dict] = None) -> List[Dict]:
        """Extract global safety properties"""
        
        system_message = SystemMessage(content="""You are a formal verification expert. Identify safety properties that should be verified.

OUTPUT FORMAT (JSON array):
[
    {
        "name": "property_name",
        "description": "human readable description",
        "category": "division_by_zero|null_reference|bounds|overflow|type_safety|other",
        "formal": "z3_expression_to_check",
        "severity": "critical|high|medium|low"
    }
]

Common safety properties to look for:
1. Division by zero
2. Array/list index bounds
3. Integer overflow
4. Null/None dereference
5. Type mismatches
6. Negative values where positive required
7. Resource limits""")

        prompt = f"""
PYTHON CODE:
```python
{code}
```

Identify all safety properties that should be formally verified. Return ONLY valid JSON array."""

        try:
            response = self.llm.invoke([system_message, HumanMessage(content=prompt)])
            return self._parse_json_response(response.content) or []
        except Exception as e:
            return [{'error': str(e)}]
    
    def _parse_json_response(self, response: str) -> Any:
        """Parse JSON from LLM response, handling code blocks"""
        # Remove markdown code blocks if present
        response = re.sub(r'```json\s*', '', response)
        response = re.sub(r'```\s*', '', response)
        response = response.strip()
        
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            # Try to find JSON in the response
            json_match = re.search(r'(\{[\s\S]*\}|\[[\s\S]*\])', response)
            if json_match:
                try:
                    return json.loads(json_match.group(1))
                except:
                    pass
            return {}
    
    def get_summary(self) -> str:
        """Get human-readable summary of specifications"""
        summary = []
        summary.append("📋 Specification Summary")
        summary.append("=" * 40)
        
        for func_spec in self.specifications.get('function_specs', []):
            summary.append(f"\n🔹 Function: {func_spec.get('function_name', 'Unknown')}")
            
            preconds = func_spec.get('preconditions', [])
            summary.append(f"   Preconditions: {len(preconds)}")
            for p in preconds[:2]:  # Show first 2
                summary.append(f"     • {p.get('description', 'N/A')}")
            
            postconds = func_spec.get('postconditions', [])
            summary.append(f"   Postconditions: {len(postconds)}")
            
            violations = func_spec.get('potential_violations', [])
            if violations:
                summary.append(f"   ⚠️ Potential Issues: {len(violations)}")
        
        safety = self.specifications.get('safety_properties', [])
        summary.append(f"\n🔒 Safety Properties: {len(safety)}")
        
        return '\n'.join(summary)
