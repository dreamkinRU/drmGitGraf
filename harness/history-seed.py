"""Seed one isolated Studio history SQLite with the pinned schema, no Studio edits."""
from pathlib import Path
import sqlite3
import sys

STUDIO_HEAD = "9f31b7dfeb7f3226071e128a2d66d6c07613eaef"
STUDIO_TREE = "cb7b2e1839fe4da70583a75af17514a66ef3f738"
APPLICATION_ID = 0x44524D53
HISTORY_INDEX = "CREATE INDEX generations_by_session ON generations(session_id)"
SESSION = "probe-history-ready"
GENERATION = "probe-generation-1"


def prepare(schema_file: Path, database: Path):
    # Keep checkout's exact bytes: Windows CRLF is part of Rust include_str!().
    schema = schema_file.read_bytes().decode("utf-8")
    if not schema.startswith("CREATE TABLE schema_migrations"):
        raise ValueError("unexpected upstream schema")
    database.parent.mkdir(parents=True, exist_ok=True)
    if database.exists():
        raise ValueError("refusing to overwrite history database")
    with sqlite3.connect(database) as db:
        db.execute("PRAGMA foreign_keys=ON")
        db.executescript(schema)
        db.execute("INSERT INTO schema_migrations(version, definition) VALUES(1,?)", (schema,))
        db.execute(HISTORY_INDEX)
        db.execute("INSERT INTO schema_migrations(version, definition) VALUES(2,?)", (HISTORY_INDEX,))
        db.execute(f"PRAGMA application_id={APPLICATION_ID}")
        db.execute("PRAGMA user_version=2")
        db.execute("INSERT INTO sessions(id) VALUES(?)", (SESSION,))
        db.execute("INSERT INTO generations(id,session_id,prompt,snapshot,state,persisted_seq,bytes_written) VALUES(?,?,? ,? ,'completed','1',4)",
                   (GENERATION, SESSION, "diagnostic", "done"))
        db.execute("INSERT INTO checkpoints(generation_id, seq, text) VALUES(?,?,?)",
                   (GENERATION, "1", "done"))
        if db.execute("PRAGMA quick_check").fetchone()[0] != "ok":
            raise ValueError("history seed failed quick_check")
    with sqlite3.connect(f"file:{database}?mode=ro", uri=True) as db:
        if db.execute("SELECT COUNT(*) FROM generations WHERE session_id=?", (SESSION,)).fetchone()[0] != 1:
            raise ValueError("history seed generation missing")
    print("IPC_HISTORY_FIXTURE_SEEDED session=probe-history-ready generation=probe-generation-1 schema=v2", flush=True)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: history-seed.py <pinned schema.sql> <isolated database path>")
    prepare(Path(sys.argv[1]), Path(sys.argv[2]))
