"""Tests run fully offline: mock LLM, hash embedder, and a throwaway Chroma folder.
They check the wiring and the tools, not answer quality."""
import os
import tempfile

os.environ["LLM_BACKEND"] = "mock"
os.environ["EMBED_BACKEND"] = "hash"
os.environ["CHROMA_DIR"] = tempfile.mkdtemp(prefix="askagent_test_chroma_")
os.environ["USE_CRAG"] = "false"
