#!/usr/bin/env python3
"""pvpn launcher - run from anywhere:  python pvpn.py <command>"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pvpn.cli import main

if __name__ == "__main__":
    sys.exit(main())
