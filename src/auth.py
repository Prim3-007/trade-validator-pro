import json
import os
import hashlib

USER_DB_FILE = "data/users.json"

def _get_user_db():
    if not os.path.exists("data"):
        os.makedirs("data")
    if not os.path.exists(USER_DB_FILE):
        return {}
    with open(USER_DB_FILE, "r") as f:
        return json.load(f)

def _save_user_db(db):
    with open(USER_DB_FILE, "w") as f:
        json.dump(db, f, indent=4)

def hash_password(password):
    """Securely hash passwords so they aren't plain text"""
    return hashlib.sha256(password.encode()).hexdigest()

def create_user(username, password):
    db = _get_user_db()
    if username in db:
        return False, "User already exists!"
    
    db[username] = hash_password(password)
    _save_user_db(db)
    return True, "Account created! Please log in."

def verify_login(username, password):
    db = _get_user_db()
    if username not in db:
        return False, "User not found."
    
    if db[username] == hash_password(password):
        return True, "Success"
    else:
        return False, "Incorrect password."