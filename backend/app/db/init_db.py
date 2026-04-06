import json
import os
from ..schema.db import Database

DB_PATH = os.path.join(os.path.dirname(__file__), "db.json")

def init_db():
    """Initializes an empty database file if it doesn't exist."""
    if os.path.exists(DB_PATH):
        return

    empty_db: Database = {
        "users": [],
        "trains": [],
        "bookings": [],
        "payments": [],
        "availability": []
    }
    
    with open(DB_PATH, "w") as f:
        json.dump(empty_db, f, indent=2)

def load_db() -> Database:
    if not os.path.exists(DB_PATH):
        init_db()
    with open(DB_PATH, "r") as f:
        return json.load(f)

def save_db(db: Database):
    with open(DB_PATH, "w") as f:
        json.dump(db, f, indent=2)
