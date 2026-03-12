"""
File utility functions for reading and writing files
"""

import os
from pathlib import Path
from typing import Optional


def read_code(file_path: str) -> str:
    """Read code from a file"""
    with open(file_path, 'r', encoding='utf-8') as f:
        return f.read()


def write_file(file_path: str, content: str) -> None:
    """Write content to a file, creating directories if needed"""
    ensure_directory(os.path.dirname(file_path))
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(content)


def ensure_directory(dir_path: str) -> None:
    """Ensure a directory exists, creating it if necessary"""
    if dir_path:
        Path(dir_path).mkdir(parents=True, exist_ok=True)


def get_target_name(file_path: str) -> str:
    """Extract target name from file path"""
    return Path(file_path).stem
