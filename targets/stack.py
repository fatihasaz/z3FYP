"""
Stack Implementation - Example with data structure invariants

This module demonstrates:
- Data structure invariants
- Bounded operations
- Error handling for edge cases
"""


class Stack:
    """
    Fixed-size stack implementation
    
    Invariant: 0 <= size <= max_size
    Invariant: len(items) == size
    """
    
    def __init__(self, max_size: int = 10):
        """
        Create a new stack with maximum size
        
        Precondition: max_size > 0
        Postcondition: stack is empty (size == 0)
        """
        if max_size <= 0:
            raise ValueError("Max size must be positive")
        
        self.max_size = max_size
        self.items = []
        self.size = 0
    
    def push(self, item) -> bool:
        """
        Push item onto stack
        
        Precondition: size < max_size (not full)
        Postcondition: new_size == old_size + 1
        Postcondition: top() == item
        Returns: True if successful, False if stack is full
        """
        if self.is_full():
            return False
        
        self.items.append(item)
        self.size += 1
        return True
    
    def pop(self):
        """
        Remove and return top item
        
        Precondition: size > 0 (not empty)
        Postcondition: new_size == old_size - 1
        Returns: top item, or None if empty
        """
        if self.is_empty():
            return None
        
        item = self.items.pop()
        self.size -= 1
        return item
    
    def top(self):
        """
        Return top item without removing
        
        Precondition: size > 0 (not empty)
        Postcondition: size unchanged
        Returns: top item, or None if empty
        """
        if self.is_empty():
            return None
        return self.items[-1]
    
    def is_empty(self) -> bool:
        """
        Check if stack is empty
        
        Postcondition: result == (size == 0)
        """
        return self.size == 0
    
    def is_full(self) -> bool:
        """
        Check if stack is full
        
        Postcondition: result == (size == max_size)
        """
        return self.size >= self.max_size
    
    def get_size(self) -> int:
        """
        Get current size
        
        Postcondition: 0 <= result <= max_size
        """
        return self.size
