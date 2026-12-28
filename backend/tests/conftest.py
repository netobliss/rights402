"""Test setup: mock payments + throwaway SQLite DB, set before app import."""

import os
import tempfile

os.environ["RIGHTS402_MOCK_PAYMENT"] = "1"
# The suite fires many agent runs from one test-client IP in seconds; the
# production default (10/min/IP) is exercised by its own dedicated test with
# a swapped-in small limiter instead.
os.environ["RIGHTS402_RATE_LIMIT_PER_MINUTE"] = "1000"
os.environ["RIGHTS402_DB_PATH"] = os.path.join(
    tempfile.mkdtemp(prefix="rights402-tests-"), "receipts.db"
)
