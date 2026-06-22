from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

COLLECTION_NAME = "python_docs_chunks"
QDRANT_PATH = str(BASE_DIR / "qdrant_data")
JSON_FILE = str(BASE_DIR / "data" / "python_tutorial_sections.json")

EMBEDDING_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
VECTOR_SIZE = 384

OLLAMA_MODEL_NAME = "gemma3:27b"

TOP_K = 5
DEFAULT_LANGUAGE = "ua"
DEFAULT_SOURCE = "python_official_docs"
SCORE_THRESHOLD = None

CHUNK_MAX_CHARS = 1000
CHUNK_OVERLAP = 150

APP_DATA_DIR = BASE_DIR / "app_data"
APP_DATA_DIR.mkdir(parents=True, exist_ok=True)

CHAT_DB_PATH = str(APP_DATA_DIR / "chat_history.db")

TELEGRAM_BOT_TOKEN = "8391856444:AAGVgXSOFR-WMsOCPj-WIhtArN1wXzu4WN4"
BACKEND_ASK_URL = "http://127.0.0.1:8000/ask"