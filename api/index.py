"""Vercel serverless entry point.

Vercel's Python runtime looks for a WSGI `app` in api/index.py and routes all
requests to it (see vercel.json). The project root is added to sys.path so the
`app` package imports exactly as it does locally.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app  # noqa: E402

app = create_app()
