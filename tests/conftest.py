import os
import tempfile
from pathlib import Path

# Isolated database and offline similarity for every test run.
os.environ["HIREFLOW_DB"] = str(Path(tempfile.mkdtemp()) / "test.db")
os.environ["SEMANTIC_BACKEND"] = "tfidf"
