"""
Bank Account - Example with class invariants and state management

This module demonstrates:
- Class invariants (balance >= 0)
- Preconditions (withdrawal amount > 0, <= balance)
- Postconditions (balance updated correctly)
- State transitions
"""


class BankAccount:
    """
    Simple bank account with balance management
    
    Invariant: balance >= 0 at all times
    """
    
    def __init__(self, initial_balance: float = 0.0):
        """
        Create a new bank account
        
        Precondition: initial_balance >= 0
        Postcondition: self.balance == initial_balance
        """
        if initial_balance < 0:
            raise ValueError("Initial balance cannot be negative")
        self.balance = initial_balance
    
    def deposit(self, amount: float) -> float:
        """
        Deposit money into account
        
        Precondition: amount > 0
        Postcondition: new_balance == old_balance + amount
        Returns: new balance
        """
        if amount <= 0:
            raise ValueError("Deposit amount must be positive")
        
        self.balance += amount
        return self.balance
    
    def withdraw(self, amount: float) -> float:
        """
        Withdraw money from account
        
        Precondition: amount > 0 AND amount <= balance
        Postcondition: new_balance == old_balance - amount
        Postcondition: new_balance >= 0
        Returns: new balance
        """
        if amount <= 0:
            raise ValueError("Withdrawal amount must be positive")
        
        if amount > self.balance:
            raise ValueError("Insufficient funds")
        
        self.balance -= amount
        return self.balance
    
    def get_balance(self) -> float:
        """
        Get current balance
        
        Postcondition: result >= 0
        """
        return self.balance
    
    def transfer(self, other: 'BankAccount', amount: float) -> bool:
        """
        Transfer money to another account
        
        Precondition: amount > 0 AND amount <= self.balance
        Postcondition: self.balance decreased by amount
        Postcondition: other.balance increased by amount
        """
        if amount <= 0:
            raise ValueError("Transfer amount must be positive")
        
        if amount > self.balance:
            return False
        
        self.withdraw(amount)
        other.deposit(amount)
        return True
