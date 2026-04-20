import os
from pathlib import Path

BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / "data"
LOG_DIR = BASE_DIR / "logs"

DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DATA_DIR}/biomed.db")
MAX_GPCR = int(os.getenv("MAX_GPCR", "100"))
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

SQLITE_CACHE_SIZE = int(os.getenv("SQLITE_CACHE_SIZE", "-64000"))
SQLITE_WAL_MODE = os.getenv("SQLITE_WAL_MODE", "1") == "1"

API_TIMEOUT = int(os.getenv("API_TIMEOUT", "30"))
API_RETRIES = int(os.getenv("API_RETRIES", "3"))
API_BACKOFF = float(os.getenv("API_BACKOFF", "1.0"))

GPCR_IDS_FILE = DATA_DIR / "all_uniprot_id.json"
JSON_DATABASE_FILE = DATA_DIR / "database.json"
VISUALIZATION_OUTPUT = DATA_DIR / "dynamic_graph.html"  # updated name for dynamic visualization

LOG_FORMAT = "[%(asctime)s] %(name)s:%(levelname)s - %(message)s"
LOG_FILE_PATTERN = LOG_DIR / "biomed_{:%Y%m%d_%H%M%S}.log"

FEATURES = {
    "use_sqlite": True,
    "enable_migration": True,
    "validate_on_startup": True,
    "cache_queries": False,
}
