#!/usr/bin/env python3
"""
Entry point for Council Meeting Protocol Search Engine
"""
import sys
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.resolve()
sys.path.insert(0, str(project_root))

# Import and run main
from src.main import main

if __name__ == '__main__':
    main()
