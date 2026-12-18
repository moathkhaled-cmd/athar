"""Use Flask's local client inside a browser worker. All data lives in this tab."""
import sys
import json
sys.path.insert(0, ".")
from app import app, connect

client = app.test_client()
roles = {"Sami": 1, "Noor": 2, "Charity": 3, "Hospital": 4, "Westside": 5, "Admin": 6}

def visit(message):
    data = json.loads(message)
    path = data["path"]
    if "role" in data:
        with client.session_transaction() as session:
            session.clear()
            if data["role"]:
                db = connect()
                user = db.execute("SELECT * FROM users WHERE id=? AND blocked=0", (roles[data["role"]],)).fetchone()
                db.close()
                if user:
                    session["user"] = user["id"]
                    session["version"] = user["session_version"]
                else:
                    path = "/"
    response = client.open(path, method=data["method"], data=data.get("fields"), follow_redirects=True)
    with client.session_transaction() as session:
        role = next((name for name, key in roles.items() if key == session.get("user")), "")
    return json.dumps(dict(html=response.get_data(as_text=True), path=response.request.full_path, role=role))
