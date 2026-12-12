"""Allow running as: python -m orbit_observatory"""
import sys
from .cli import main

sys.exit(main())
