import os
import sys
from pathlib import Path

# Tests run offline and on a throwaway database.
os.environ["ENABLE_NETWORK_CHECKS"] = "false"
os.environ["DATABASE_URL"] = "sqlite:///./test_checkam.db"
os.environ["ADMIN_TOKEN"] = "test-admin"
os.environ["API_KEYS"] = "test-key"
os.environ["OPENROUTER_API_KEY"] = ""
os.environ["GOOGLE_SAFE_BROWSING_KEY"] = ""
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def pytest_sessionfinish(session, exitstatus):
    Path("test_checkam.db").unlink(missing_ok=True)
