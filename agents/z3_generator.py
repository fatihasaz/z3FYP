"""
Agent 3: Z3 Code Generator
Generates Z3 SMT solver code from extracted specifications
"""

from typing import Dict, List, Any
from langchain_core.messages import HumanMessage, SystemMessage
from utils.llm_config import get_llm
import json
import re


class Z3Generator:
    """
    Agent 3: Generates Z3 solver code from formal specifications
    
    Responsibilities:
    - Convert specifications to Z3 Python code
    - Generate verification proofs
    - Create counterexample detection code
    - Handle different property types (safety, liveness, invariants)
    """
    
    def __init__(self):
        self.llm = get_llm(temperature=0.1)  # Low temperature for code generation
        self.generated_code = {}
    
    def generate(self, specifications: Dict[str, Any], code_analysis: Dict[str, Any], 
                 feedback: List[Dict] = None) -> Dict[str, str]:
        """
        Generate Z3 code from specifications
        
        Args:
            specifications: Output from SpecificationExtractor
            code_analysis: Output from CodeAnalyzer
            feedback: Optional feedback from previous iterations
            
        Returns:
            Dictionary mapping verification names to Z3 code
        """
        self.generated_code = {}
        
        # Generate code for each function specification
        for func_spec in specifications.get('function_specs', []):
            func_name = func_spec.get('function_name', 'unknown')
            z3_code = self._generate_function_verification(func_spec, code_analysis, feedback)
            self.generated_code[f"verify_{func_name}"] = z3_code
        
        # Generate code for class specifications
        for class_spec in specifications.get('class_specs', []):
            class_name = class_spec.get('class_name', 'unknown')
            z3_code = self._generate_class_verification(class_spec, code_analysis, feedback)
            self.generated_code[f"verify_{class_name}"] = z3_code
        
        # Generate safety property verifications
        safety_props = specifications.get('safety_properties', [])
        if safety_props:
            z3_code = self._generate_safety_verification(safety_props, code_analysis, feedback)
            self.generated_code['verify_safety'] = z3_code
        
        return self.generated_code
    
    def _generate_function_verification(self, func_spec: Dict, code_analysis: Dict, 
                                         feedback: List[Dict] = None) -> str:
        """Generate Z3 verification code for a function"""
        
        feedback_context = ""
        if feedback:
            relevant_feedback = [f for f in feedback if func_spec.get('function_name') in str(f)]
            if relevant_feedback:
                feedback_context = f"""
PREVIOUS ISSUES TO FIX:
{json.dumps(relevant_feedback, indent=2)}

Make sure the generated code addresses these issues.
"""

        system_message = SystemMessage(content="""You are a Z3 SMT solver expert. Generate Python code that uses Z3 to verify formal properties.

REQUIREMENTS:
1. Import z3 properly: from z3 import *
2. Create a main verification function
3. Use Solver() for verification
4. Print clear results (SAT/UNSAT, counterexamples)
5. Handle both satisfiable (violation found) and unsatisfiable (property holds) cases
6. Include meaningful comments
7. MACHINE-READABLE VERDICT (MANDATORY): As the very last thing the program prints,
   emit a single line beginning with __Z3_RESULT__ followed by compact JSON, e.g.
   __Z3_RESULT__{"verdict": "verified", "counterexample": null}
   - verdict is "verified" when the negated postcondition is UNSAT (property holds),
     "violation" when it is SAT (a counterexample exists), or "unknown" otherwise.
   - counterexample is a JSON object of the model's variable assignments when a
     violation is found (e.g. {"x": -1, "y": 0}), otherwise null.
   This line is the authoritative result; print it using json.dumps so it parses cleanly.

CODE TEMPLATE:
```python
from z3 import *
import json

def verify_function_name():
    \"\"\"Verify properties of function_name\"\"\"

    # Create solver
    solver = Solver()

    # Declare variables
    x = Int('x')
    y = Int('y')
    result = Int('result')

    # Add preconditions (constraints on inputs)
    solver.add(x >= 0)  # Example

    # Add function logic as constraints
    solver.add(result == x + y)  # Example

    # Try to violate postcondition
    solver.add(Not(result >= x))  # Negate postcondition

    # Check
    if solver.check() == sat:
        model = solver.model()
        print("❌ VIOLATION FOUND!")
        counterexample = {"x": str(model[x]), "y": str(model[y])}
        print(f"Counterexample: {counterexample}")
        print("__Z3_RESULT__" + json.dumps({"verdict": "violation", "counterexample": counterexample}))
        return False
    else:
        print("✅ VERIFIED: Property holds for all valid inputs")
        print("__Z3_RESULT__" + json.dumps({"verdict": "verified", "counterexample": None}))
        return True

if __name__ == "__main__":
    verify_function_name()
```

Return ONLY executable Python code, no explanations.""")

        prompt = f"""
FUNCTION SPECIFICATION:
{json.dumps(func_spec, indent=2)}

CODE ANALYSIS:
{json.dumps({k: v for k, v in code_analysis.items() if k != 'raw_code'}, indent=2)}

ORIGINAL CODE:
```python
{code_analysis.get('raw_code', '')}
```
{feedback_context}
Generate complete Z3 verification code for this function."""

        try:
            response = self.llm.invoke([system_message, HumanMessage(content=prompt)])
            return self._clean_code(response.content)
        except Exception as e:
            return self._generate_fallback_code(func_spec, str(e))
    
    def _generate_class_verification(self, class_spec: Dict, code_analysis: Dict,
                                      feedback: List[Dict] = None) -> str:
        """Generate Z3 verification code for a class"""
        
        system_message = SystemMessage(content="""You are a Z3 SMT solver expert. Generate verification code for a Python class.

For class verification:
1. Model state variables as Z3 variables
2. Model state transitions (method calls)
3. Verify class invariants hold after each operation
4. Check preconditions and postconditions for methods

MACHINE-READABLE VERDICT (MANDATORY): As the very last thing the program prints, emit a
single line beginning with __Z3_RESULT__ followed by compact JSON, e.g.
__Z3_RESULT__{"verdict": "verified", "counterexample": null}
- verdict is "verified" when the negated property is UNSAT (invariants hold), "violation"
  when it is SAT (a counterexample exists), or "unknown" otherwise.
- counterexample is a JSON object of the model's variable assignments when a violation is
  found, otherwise null. Build it with `import json` and print with json.dumps so it parses.

Generate complete, executable Python code.""")

        prompt = f"""
CLASS SPECIFICATION:
{json.dumps(class_spec, indent=2)}

ORIGINAL CODE:
```python
{code_analysis.get('raw_code', '')}
```

Generate Z3 verification code for this class, verifying:
1. Class invariants
2. Method preconditions/postconditions
3. State consistency"""

        try:
            response = self.llm.invoke([system_message, HumanMessage(content=prompt)])
            return self._clean_code(response.content)
        except Exception as e:
            return self._generate_fallback_code(class_spec, str(e))
    
    def _generate_safety_verification(self, safety_props: List[Dict], code_analysis: Dict,
                                       feedback: List[Dict] = None) -> str:
        """Generate Z3 code to verify safety properties"""
        
        system_message = SystemMessage(content="""You are a Z3 SMT solver expert. Generate verification code for safety properties.

Safety properties to verify:
1. Division by zero cannot occur
2. Array indices are within bounds
3. No integer overflow
4. No null pointer dereference
5. Type safety

MACHINE-READABLE VERDICT (MANDATORY): As the very last thing the program prints, emit a
single line beginning with __Z3_RESULT__ followed by compact JSON, e.g.
__Z3_RESULT__{"verdict": "verified", "counterexample": null}
- verdict is "verified" when every safety property holds (negations UNSAT), "violation"
  when any property can be violated (SAT), or "unknown" otherwise.
- counterexample is a JSON object describing the first violating assignment when found,
  otherwise null. Build it with `import json` and print with json.dumps so it parses.

Generate a comprehensive safety verification that checks all identified properties.""")

        prompt = f"""
SAFETY PROPERTIES:
{json.dumps(safety_props, indent=2)}

CODE:
```python
{code_analysis.get('raw_code', '')}
```

Generate Z3 code that verifies all these safety properties."""

        try:
            response = self.llm.invoke([system_message, HumanMessage(content=prompt)])
            return self._clean_code(response.content)
        except Exception as e:
            return self._generate_safety_fallback(safety_props, str(e))
    
    def _clean_code(self, code: str) -> str:
        """Clean generated code, removing markdown and fixing common issues"""
        # Remove markdown code blocks
        code = re.sub(r'```python\s*', '', code)
        code = re.sub(r'```\s*', '', code)
        
        # Ensure proper imports
        if 'from z3 import' not in code and 'import z3' not in code:
            code = 'from z3 import *\n\n' + code
        
        return code.strip()
    
    def _generate_fallback_code(self, spec: Dict, error: str) -> str:
        """Generate fallback verification code when LLM fails"""
        name = spec.get('function_name') or spec.get('class_name') or 'unknown'
        
        return f'''from z3 import *
import json

def verify_{name}():
    """
    Fallback verification for {name}
    LLM generation failed: {error}
    """
    print("⚠️ Using fallback verification")

    solver = Solver()

    # Basic verification - check for contradictions
    x = Int('x')
    solver.add(x >= 0)
    solver.add(x < 0)  # Should be UNSAT (contradiction)

    if solver.check() == unsat:
        print("✅ Basic solver working correctly")
        print("__Z3_RESULT__" + json.dumps({{"verdict": "unknown", "counterexample": None}}))
        return True
    else:
        print("❌ Unexpected result")
        print("__Z3_RESULT__" + json.dumps({{"verdict": "unknown", "counterexample": None}}))
        return False

if __name__ == "__main__":
    verify_{name}()
'''
    
    def _generate_safety_fallback(self, props: List[Dict], error: str) -> str:
        """Generate fallback safety verification"""
        return f'''from z3 import *
import json

def verify_safety():
    """
    Safety property verification
    Note: Fallback due to error: {error}
    """
    print("🔒 Running safety verification...")

    solver = Solver()
    all_verified = True

    # Division by zero check
    print("\\n1. Checking division by zero...")
    solver.push()
    x = Int('x')
    divisor = Int('divisor')
    solver.add(divisor == 0)  # Try to find case where divisor is 0
    # In real verification, we'd add program constraints here
    solver.pop()
    print("   ⚠️ Manual review needed")

    # Bounds check
    print("\\n2. Checking bounds...")
    print("   ⚠️ Manual review needed")

    print("\\n" + "="*50)
    print("Safety verification complete (fallback mode)")
    print("__Z3_RESULT__" + json.dumps({{"verdict": "unknown", "counterexample": None}}))
    return all_verified

if __name__ == "__main__":
    verify_safety()
'''
    
    def get_summary(self) -> str:
        """Get summary of generated code"""
        summary = []
        summary.append("🔧 Generated Z3 Code Summary")
        summary.append("=" * 40)
        summary.append(f"Total verifications: {len(self.generated_code)}")
        
        for name, code in self.generated_code.items():
            lines = len(code.split('\n'))
            summary.append(f"  • {name}: {lines} lines")
        
        return '\n'.join(summary)
