"""Entry point Cursor launches: python <workspace>/mcp_policy/run.py (no cwd assumptions)."""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); os.chdir(ROOT)
from mcp_policy.server import mcp
mcp.run()
