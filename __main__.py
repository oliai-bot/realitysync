"""
Entry point for running RealitySync as a module.

Usage:
    python -m realitysync capture http://localhost:5173
    python -m realitysync list
    python -m realitysync clean --older-than 7d
"""

from .cli import main

if __name__ == "__main__":
    main()
