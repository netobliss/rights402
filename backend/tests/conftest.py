"""Test setup: mock payments + throwaway SQLite DB, set before app import."""

import os
import tempfile

os.environ["RIGHTS402_MOCK_PAYMENT"] = "1"
os.environ["RIGHTS402_DB_PATH"] = os.path.join(
    tempfile.mkdtemp(prefix="rights402-tests-"), "receipts.db"
)
