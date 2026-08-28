#!/usr/bin/env python3
"""Run the full AI Interview Simulator test suite (stdlib unittest, no pip).

    python tests/run.py
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)   # so `import server` works
sys.path.insert(0, HERE)   # so `import interview_logic` works


def main():
    loader = unittest.TestLoader()
    suite = loader.discover(HERE, pattern="test_*.py")
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
