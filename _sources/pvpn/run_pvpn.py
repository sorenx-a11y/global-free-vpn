"""PyInstaller entry point: builds a standalone `pvpn` executable."""
import sys

from pvpn.cli import main

if __name__ == "__main__":
    sys.exit(main())
