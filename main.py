#!/usr/bin/env python3
"""
FormalTestGeneratorZ3 - Main Entry Point

A multi-agent formal verification system using Z3 SMT Solver.
Analyzes Python code and generates formal proofs using feedback-driven approach.

Usage:
    python main.py                           # Interactive mode
    python main.py --target targets/calc.py  # Verify specific file
    python main.py --iterations 5            # Run with 5 feedback iterations
"""

import os
import sys
import argparse
from pathlib import Path

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dotenv import load_dotenv
load_dotenv()

from pipeline.orchestrator import FormalVerificationOrchestrator, run_verification
from utils.file_utils import read_code


def check_environment() -> bool:
    """Check if environment is properly configured"""
    print("🔧 Checking environment...")
    
    # Check for API key
    api_key = os.getenv('GROQ_API_KEY')
    if not api_key or api_key == 'your-groq-api-key-here':
        print("❌ GROQ_API_KEY not configured in .env file")
        print("   Please edit .env and add your Groq API key")
        return False
    
    # Check for Z3
    try:
        from z3 import Solver
        print("✅ Z3 solver available")
    except ImportError:
        print("❌ Z3 not installed. Run: pip install z3-solver")
        return False
    
    # Check for targets directory
    targets_dir = Path("targets")
    if not targets_dir.exists():
        print("⚠️ targets/ directory not found, creating...")
        targets_dir.mkdir(exist_ok=True)
    
    print("✅ Environment OK")
    return True


def list_targets() -> list:
    """List available target files"""
    targets_dir = Path("targets")
    if not targets_dir.exists():
        return []
    
    targets = [f for f in targets_dir.glob("*.py") if f.name != "__init__.py"]
    return sorted(targets)


def interactive_mode():
    """Run in interactive mode"""
    print("\n" + "🔍"*20)
    print("  FORMAL TEST GENERATOR Z3")
    print("  Multi-Agent Verification System")
    print("🔍"*20)
    
    # List available targets
    targets = list_targets()
    
    if not targets:
        print("\n❌ No target files found in targets/ directory")
        print("   Add Python files to verify in the targets/ directory")
        print("   Or use --target <path> to specify a file")
        return
    
    print("\n📁 Available targets:")
    for i, target in enumerate(targets, 1):
        print(f"  {i}. {target.name}")
    
    # Get user choice
    try:
        choice = int(input(f"\nSelect target (1-{len(targets)}): ")) - 1
        if 0 <= choice < len(targets):
            target_path = str(targets[choice])
        else:
            print("❌ Invalid choice")
            return
    except ValueError:
        print("❌ Invalid input")
        return
    
    # Show target code
    code = read_code(target_path)
    print(f"\n📄 Target code ({target_path}):")
    print("-" * 40)
    print(code[:1000] + "..." if len(code) > 1000 else code)
    print("-" * 40)
    
    # Get iteration count
    print("\n🔄 Verification options:")
    print("  1. Quick (1 iteration) - Fast basic verification")
    print("  2. Standard (3 iterations) - Balanced approach")
    print("  3. Thorough (5 iterations) - Comprehensive verification")
    
    try:
        iter_choice = int(input("Select option (1-3): "))
        iterations = {1: 1, 2: 3, 3: 5}.get(iter_choice, 3)
    except ValueError:
        iterations = 3
    
    print(f"\n🚀 Starting verification with {iterations} iteration(s)...")
    
    # Run verification
    run_verification(target_path, iterations=iterations)


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description="FormalTestGeneratorZ3 - Z3-based formal verification for Python",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py                              # Interactive mode
  python main.py --target targets/calc.py     # Verify specific file
  python main.py --target code.py --iter 5    # 5 feedback iterations
  python main.py --check                      # Check environment setup
        """
    )
    
    parser.add_argument(
        "--target", "-t",
        type=str,
        help="Path to Python file to verify"
    )
    parser.add_argument(
        "--output", "-o",
        type=str,
        default="output",
        help="Output directory (default: output)"
    )
    parser.add_argument(
        "--iterations", "-i",
        type=int,
        default=3,
        help="Number of feedback iterations (default: 3)"
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Check environment setup"
    )
    
    args = parser.parse_args()
    
    # Check environment
    if args.check:
        check_environment()
        return
    
    if not check_environment():
        print("\n❌ Please fix environment issues before running.")
        return
    
    # Run appropriate mode
    if args.target:
        # Batch mode
        if not os.path.exists(args.target):
            print(f"❌ Target file not found: {args.target}")
            return
        
        run_verification(args.target, args.output, args.iterations)
    else:
        # Interactive mode
        interactive_mode()


if __name__ == "__main__":
    main()
