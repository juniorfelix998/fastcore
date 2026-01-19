"""
Minimal FastCore application.

Run with:
    uvicorn examples.simple_app:app --reload

Then visit: http://127.0.0.1:8000/hello
"""
from fastcore import FastCore

app = FastCore(
    title="My First FastCore App",
    version="0.1.0",
    debug=True,
)

# Phase 0: No routing yet, but this shows the API we're building toward
# Next phases will add @app.get() decorators