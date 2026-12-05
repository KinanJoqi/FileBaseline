import hashlib
import json
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS snapshots (
    digest TEXT PRIMARY KEY, entry_count INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS entries (
    snapshot TEXT NOT NULL REFERENCES snapshots(digest), path TEXT NOT NULL, fingerprint TEXT NOT NULL,
    PRIMARY KEY (snapshot,path)
) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS labels (
    name TEXT PRIMARY KEY, snapshot TEXT NOT NULL REFERENCES snapshots(digest),
    imported_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
"""


def open_store(path):
    db = sqlite3.connect(path)
    db.execute("PRAGMA foreign_keys=ON")
    db.executescript(SCHEMA)
    return db


def digest_of(entries):
    digest = hashlib.sha256()
    digest.update(b"FileBaseline inventory v1\n")
    for path in sorted(entries):
        # Canonical JSON keeps embedded newlines and tabs unambiguous.
        pair = json.dumps([path, entries[path]], ensure_ascii=True, separators=(",", ":"))
        digest.update(pair.encode("ascii") + b"\n")
    return digest.hexdigest()


def remember(db, name, entries):
    if not name.strip():
        raise ValueError("label must be nonempty")
    digest = digest_of(entries)
    with db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT snapshot FROM labels WHERE name=?", (name,)).fetchone()
        if row and row[0] != digest:
            raise ValueError(f"label already refers to another snapshot: {name}")
        created = db.execute("INSERT INTO snapshots VALUES(?,?) ON CONFLICT DO NOTHING",
                             (digest, len(entries))).rowcount
        if created:
            db.executemany("INSERT INTO entries VALUES(?,?,?)",
                           ((digest, path, value) for path, value in entries.items()))
        db.execute("INSERT INTO labels(name,snapshot) VALUES(?,?) ON CONFLICT DO NOTHING", (name, digest))
    return {"label": name, "digest": digest, "entries": len(entries), "new_snapshot": bool(created)}


def labels(db):
    return [dict(name=name, digest=digest, imported_at=at, entries=n) for name, digest, at, n in db.execute("""
        SELECT l.name,l.snapshot,l.imported_at,s.entry_count FROM labels l
        JOIN snapshots s ON s.digest=l.snapshot ORDER BY l.imported_at,l.name
    """)]


def lookup(db, name):
    row = db.execute("SELECT snapshot FROM labels WHERE name=?", (name,)).fetchone()
    if not row:
        raise ValueError(f"unknown label: {name}")
    return dict(db.execute("SELECT path,fingerprint FROM entries WHERE snapshot=?", row))


def check_store(db):
    issues = []
    for digest, expected_count in db.execute("SELECT digest,entry_count FROM snapshots ORDER BY digest"):
        entries = dict(db.execute("SELECT path,fingerprint FROM entries WHERE snapshot=?", (digest,)))
        if expected_count != len(entries) or digest_of(entries) != digest:
            issues.append(digest)
    return {"inconsistent_snapshots": issues, "foreign_key_errors": list(db.execute("PRAGMA foreign_key_check"))}
