"""
pytest configuration for the Monte Carlo test suite.
Adds the project root to sys.path so `src.*` imports resolve correctly.
"""

import sys
import os

# Ensure the monte-carlo directory is in sys.path for `src.*` imports
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)
