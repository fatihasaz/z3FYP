"""
Simple Calculator - Example target for formal verification

This module demonstrates various mathematical operations
with potential issues like division by zero.
"""


def add(a: int, b: int) -> int:
    """Add two integers"""
    return a + b


def subtract(a: int, b: int) -> int:
    """Subtract b from a"""
    return a - b


def multiply(a: int, b: int) -> int:
    """Multiply two integers"""
    return a * b


def divide(a: int, b: int) -> float:
    """
    Divide a by b
    
    Warning: May raise ZeroDivisionError if b is 0
    """
    return a / b


def safe_divide(a: int, b: int) -> float:
    """
    Safely divide a by b
    
    Returns 0.0 if b is 0 (instead of raising an error)
    """
    if b == 0:
        return 0.0
    return a / b


def absolute_value(x: int) -> int:
    """Return absolute value of x"""
    if x < 0:
        return -x
    return x


def max_of_two(a: int, b: int) -> int:
    """Return the maximum of two numbers"""
    if a >= b:
        return a
    return b


def factorial(n: int) -> int:
    """
    Calculate factorial of n
    
    Precondition: n >= 0
    Postcondition: result > 0
    """
    if n < 0:
        raise ValueError("Factorial undefined for negative numbers")
    if n <= 1:
        return 1
    return n * factorial(n - 1)
