"""Windows checkout regression: SQLite schema version text must be byte-exact."""
from pathlib import Path
import runpy
import sqlite3
import tempfile
import unittest

prepare = runpy.run_path(str(Path(__file__).resolve().parents[1] / "harness" / "history-seed.py"))["prepare"]

SCHEMA = """CREATE TABLE schema_migrations (
    version INTEGER PRIMARY KEY,
    definition TEXT NOT NULL
);
CREATE TABLE sessions (id TEXT PRIMARY KEY NOT NULL);
CREATE TABLE generations (
    id TEXT PRIMARY KEY NOT NULL,
    session_id TEXT NOT NULL REFERENCES sessions(id),
    prompt TEXT NOT NULL, snapshot TEXT NOT NULL,
    state TEXT NOT NULL CHECK(state IN ('created','streaming','completed','cancelled','failed','interrupted')),
    persisted_seq TEXT NOT NULL DEFAULT '0',
    bytes_written INTEGER NOT NULL DEFAULT 0 CHECK(bytes_written >= 0)
);
CREATE TABLE checkpoints (
    generation_id TEXT NOT NULL REFERENCES generations(id),
    seq TEXT NOT NULL, text TEXT NOT NULL,
    PRIMARY KEY (generation_id, seq)
);
CREATE TABLE operations (
    caller_id TEXT NOT NULL, operation_id TEXT NOT NULL,
    fingerprint TEXT NOT NULL, state TEXT NOT NULL,
    PRIMARY KEY (caller_id, operation_id)
);
"""

class HistorySeedTests(unittest.TestCase):
    def test_preserves_windows_crlf_schema_bytes(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            source = root / "schema.sql"
            database = root / "data" / "history.sqlite3"
            exact = SCHEMA.replace("\n", "\r\n")
            source.write_bytes(exact.encode("utf-8"))
            prepare(source, database)
            with sqlite3.connect(database) as db:
                stored = db.execute("SELECT definition FROM schema_migrations WHERE version=1").fetchone()[0]
                self.assertEqual(stored, exact)
                self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 2)
                self.assertEqual(db.execute("PRAGMA application_id").fetchone()[0], 0x44524D53)
                self.assertEqual(db.execute("SELECT COUNT(*) FROM generations").fetchone()[0], 1)

    def test_refuses_to_replace_history(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            source = root / "schema.sql"
            database = root / "history.sqlite3"
            source.write_text(SCHEMA, encoding="utf-8")
            database.write_bytes(b"existing-history")
            with self.assertRaises(ValueError):
                prepare(source, database)
            self.assertEqual(database.read_bytes(), b"existing-history")
