"""Database. Firestore set ho to Firestore, warna laptop par SQLite. Dono ka istemal bilkul ek jaisa hai."""
import json
import sqlite3
import uuid
from pathlib import Path

DB_PATH = Path(__file__).parent / "khidmat.db"


def new_id():
    return uuid.uuid4().hex[:8]


class SqliteStore:
    name = "SQLite (local)"

    def __init__(self, path=None):
        self.path = path or DB_PATH
        with self._db() as db:
            db.execute("CREATE TABLE IF NOT EXISTS docs (kind TEXT, id TEXT, body TEXT, PRIMARY KEY (kind, id))")

    def _db(self):
        return sqlite3.connect(self.path)

    def put(self, kind, doc_id, data):
        with self._db() as db:
            db.execute("INSERT OR REPLACE INTO docs VALUES (?,?,?)", (kind, doc_id, json.dumps(data)))
        return doc_id

    def get(self, kind, doc_id):
        row = self._db().execute("SELECT body FROM docs WHERE kind=? AND id=?", (kind, doc_id)).fetchone()
        return {**json.loads(row[0]), "id": doc_id} if row else None

    def all(self, kind):
        rows = self._db().execute("SELECT id, body FROM docs WHERE kind=?", (kind,)).fetchall()
        return [{**json.loads(body), "id": doc_id} for doc_id, body in rows]

    def update(self, kind, doc_id, **changes):
        data = self.get(kind, doc_id)
        data.pop("id")
        self.put(kind, doc_id, {**data, **changes})


class FirestoreStore:
    name = "Google Firestore"

    def __init__(self, service_account=None):
        from google.cloud import firestore
        if service_account:
            self.db = firestore.Client.from_service_account_info(service_account)
        else:  # Cloud Run par Google khud pehchan leta hai
            self.db = firestore.Client()

    def put(self, kind, doc_id, data):
        self.db.collection(kind).document(doc_id).set(data)
        return doc_id

    def get(self, kind, doc_id):
        snap = self.db.collection(kind).document(doc_id).get()
        return {**snap.to_dict(), "id": doc_id} if snap.exists else None

    def all(self, kind):
        return [{**snap.to_dict(), "id": snap.id} for snap in self.db.collection(kind).stream()]

    def update(self, kind, doc_id, **changes):
        self.db.collection(kind).document(doc_id).update(changes)
