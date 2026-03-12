"""
LLM Configuration - Centralized LLM setup for all agents
"""

import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq

# Load environment variables
load_dotenv()

# Get API key and model name
GROQ_API_KEY = os.getenv('GROQ_API_KEY')
MODEL_NAME = os.getenv('MODEL_NAME', 'llama-3.1-8b-instant')


def get_llm(temperature: float = 0.3, max_tokens: int = 4096):
    """Get configured LLM instance"""
    return ChatGroq(
        api_key=GROQ_API_KEY,
        model=MODEL_NAME,
        temperature=temperature,
        max_tokens=max_tokens,
        timeout=30,
        max_retries=2,
    )
