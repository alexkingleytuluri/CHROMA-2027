import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import settings

settings.groq_api_key = ""  # keep tests offline and repeatable

# Tests run on a throwaway database and search index, never on the real ones
import tempfile

import app.database as _database
import app.rag as _rag

_tmp = Path(tempfile.mkdtemp(prefix="chroma_tests_"))
_database.DB_PATH = _tmp / "test.db"
_rag.CHROMA_DIR = _tmp / "vectors"
