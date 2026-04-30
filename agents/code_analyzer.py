"""
Agent 1: Code Analyzer
Analyzes Python code to extract structure, functions, types, and constraints
"""

import ast
from typing import Dict, List, Any, Optional
from dataclasses import dataclass


@dataclass
class FunctionInfo:
    """Information about a function"""
    name: str
    args: List[Dict[str, Any]]
    return_type: Optional[str]
    docstring: Optional[str]
    body_summary: str
    line_number: int


@dataclass
class ClassInfo:
    """Information about a class"""
    name: str
    methods: List[FunctionInfo]
    attributes: List[str]
    docstring: Optional[str]
    line_number: int


class CodeAnalyzer:
    """
    Agent 1: Analyzes Python code to extract structure and metadata
    
    Responsibilities:
    - Parse Python AST
    - Extract functions, classes, parameters
    - Identify types and constraints
    - Extract docstrings for specification hints
    """
    
    def __init__(self):
        self.analysis_result = {}
    
    def analyze(self, code: str) -> Dict[str, Any]:
        """
        Main analysis method - parses code and extracts all information
        
        Args:
            code: Python source code as string
            
        Returns:
            Dictionary containing analysis results
        """
        try:
            tree = ast.parse(code)
            
            self.analysis_result = {
                'functions': self._extract_functions(tree),
                'classes': self._extract_classes(tree),
                'imports': self._extract_imports(tree),
                'global_variables': self._extract_globals(tree),
                'code_metrics': self._calculate_metrics(tree, code),
                'raw_code': code,
                'parse_success': True,
                'error': None
            }
            
        except SyntaxError as e:
            self.analysis_result = {
                'functions': [],
                'classes': [],
                'imports': [],
                'global_variables': [],
                'code_metrics': {},
                'raw_code': code,
                'parse_success': False,
                'error': str(e)
            }
        
        return self.analysis_result
    
    def _extract_functions(self, tree: ast.AST) -> List[Dict]:
        """Extract all top-level functions from AST"""
        functions = []
        
        for node in ast.iter_child_nodes(tree):
            if isinstance(node, ast.FunctionDef):
                func_info = self._analyze_function(node)
                functions.append(func_info)
        
        return functions
    
    def _analyze_function(self, node: ast.FunctionDef) -> Dict:
        """Analyze a single function node"""
        args = []
        for arg in node.args.args:
            arg_info = {
                'name': arg.arg,
                'type': self._get_annotation(arg.annotation),
                'default': None
            }
            args.append(arg_info)
        
        # Handle default values
        defaults = node.args.defaults
        if defaults:
            for i, default in enumerate(reversed(defaults)):
                args[-(i+1)]['default'] = ast.unparse(default) if hasattr(ast, 'unparse') else str(default)
        
        return {
            'name': node.name,
            'args': args,
            'return_type': self._get_annotation(node.returns),
            'docstring': ast.get_docstring(node),
            'body_operations': self._extract_operations(node.body),
            'conditions': self._extract_conditions(node.body),
            'line_number': node.lineno
        }
    
    def _extract_classes(self, tree: ast.AST) -> List[Dict]:
        """Extract all classes from AST"""
        classes = []
        
        for node in ast.iter_child_nodes(tree):
            if isinstance(node, ast.ClassDef):
                class_info = self._analyze_class(node)
                classes.append(class_info)
        
        return classes
    
    def _analyze_class(self, node: ast.ClassDef) -> Dict:
        """Analyze a single class node"""
        methods = []
        attributes = []
        
        for item in node.body:
            if isinstance(item, ast.FunctionDef):
                methods.append(self._analyze_function(item))
            elif isinstance(item, ast.Assign):
                for target in item.targets:
                    if isinstance(target, ast.Name):
                        attributes.append(target.id)
        
        return {
            'name': node.name,
            'methods': methods,
            'attributes': attributes,
            'docstring': ast.get_docstring(node),
            'line_number': node.lineno
        }
    
    def _extract_imports(self, tree: ast.AST) -> List[str]:
        """Extract import statements"""
        imports = []
        
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.append(alias.name)
            elif isinstance(node, ast.ImportFrom):
                module = node.module or ''
                for alias in node.names:
                    imports.append(f"{module}.{alias.name}")
        
        return imports
    
    def _extract_globals(self, tree: ast.AST) -> List[Dict]:
        """Extract global variable definitions"""
        globals_list = []
        
        for node in ast.iter_child_nodes(tree):
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        globals_list.append({
                            'name': target.id,
                            'value': ast.unparse(node.value) if hasattr(ast, 'unparse') else str(node.value)
                        })
        
        return globals_list
    
    def _get_annotation(self, annotation) -> Optional[str]:
        """Get type annotation as string"""
        if annotation is None:
            return None
        
        if hasattr(ast, 'unparse'):
            return ast.unparse(annotation)
        
        if isinstance(annotation, ast.Name):
            return annotation.id
        elif isinstance(annotation, ast.Constant):
            return str(annotation.value)
        
        return str(type(annotation).__name__)
    
    def _extract_operations(self, body: List[ast.stmt]) -> List[str]:
        """Extract key operations from function body"""
        operations = []
        
        for node in ast.walk(ast.Module(body=body, type_ignores=[])):
            if isinstance(node, ast.BinOp):
                op_name = type(node.op).__name__
                operations.append(f"binary_{op_name.lower()}")
            elif isinstance(node, ast.Compare):
                for op in node.ops:
                    operations.append(f"compare_{type(op).__name__.lower()}")
            elif isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name):
                    operations.append(f"call_{node.func.id}")
                elif isinstance(node.func, ast.Attribute):
                    operations.append(f"method_{node.func.attr}")
        
        return list(set(operations))
    
    def _extract_conditions(self, body: List[ast.stmt]) -> List[str]:
        """Extract conditional logic from function body"""
        conditions = []
        
        for node in ast.walk(ast.Module(body=body, type_ignores=[])):
            if isinstance(node, ast.If):
                try:
                    cond_str = ast.unparse(node.test) if hasattr(ast, 'unparse') else "condition"
                    conditions.append(cond_str)
                except:
                    conditions.append("complex_condition")
        
        return conditions
    
    def _calculate_metrics(self, tree: ast.AST, code: str) -> Dict:
        """Calculate code metrics"""
        lines = code.split('\n')
        
        return {
            'total_lines': len(lines),
            'code_lines': len([l for l in lines if l.strip() and not l.strip().startswith('#')]),
            'function_count': sum(1 for _ in ast.iter_child_nodes(tree) if isinstance(_, (ast.FunctionDef, ast.AsyncFunctionDef))),
            'class_count': sum(1 for _ in ast.iter_child_nodes(tree) if isinstance(_, ast.ClassDef)),
            'complexity_estimate': self._estimate_complexity(tree)
        }
    
    def _estimate_complexity(self, tree: ast.AST) -> str:
        """Estimate code complexity"""
        branches = sum(1 for _ in ast.walk(tree) if isinstance(_, (ast.If, ast.For, ast.While, ast.Try)))
        
        if branches <= 2:
            return 'low'
        elif branches <= 5:
            return 'medium'
        else:
            return 'high'
    
    def get_summary(self) -> str:
        """Get human-readable summary of analysis"""
        if not self.analysis_result.get('parse_success', False):
            return f"❌ Parse failed: {self.analysis_result.get('error', 'Unknown error')}"
        
        summary = []
        summary.append("📊 Code Analysis Summary")
        summary.append("=" * 40)
        
        funcs = self.analysis_result.get('functions', [])
        classes = self.analysis_result.get('classes', [])
        
        summary.append(f"Functions: {len(funcs)}")
        for f in funcs:
            args_str = ', '.join([f"{a['name']}: {a['type'] or 'Any'}" for a in f['args']])
            summary.append(f"  • {f['name']}({args_str}) -> {f['return_type'] or 'Any'}")
        
        summary.append(f"Classes: {len(classes)}")
        for c in classes:
            summary.append(f"  • {c['name']} ({len(c['methods'])} methods)")
        
        return '\n'.join(summary)
