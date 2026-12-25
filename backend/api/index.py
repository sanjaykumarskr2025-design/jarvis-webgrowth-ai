"""Vercel serverless entry point for JARVIS WebGrowth AI FastAPI backend."""
import os
import sys

BACKEND_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BACKEND_ROOT not in sys.path:
    sys.path.insert(0, BACKEND_ROOT)

# On Vercel serverless, the project filesystem is read-only; /tmp is writable.
# Set DATABASE_URL to Supabase PostgreSQL in Vercel Environment Variables for persistence.
if not os.environ.get("DATABASE_URL"):
    os.environ["DATABASE_URL"] = "sqlite:////tmp/jarvis_webgrowth.db"

from app.main import app  # noqa: E402, F401
