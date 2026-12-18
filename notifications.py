"""Store each event in the same transaction as the change that caused it."""
from flask import g


def install(db):
    db.execute("""CREATE TABLE IF NOT EXISTS notifications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        recipient INTEGER NOT NULL REFERENCES users(id),
        kind TEXT NOT NULL, record_id INTEGER NOT NULL,
        message TEXT NOT NULL, created TEXT DEFAULT CURRENT_TIMESTAMP,
        seen INTEGER DEFAULT 0
    )""")
    db.execute("CREATE INDEX IF NOT EXISTS inbox ON notifications(recipient,id)")

    # Each trigger sends a copy to the member, the assigned team and admins.
    for table in ("help_requests", "responses"):
        if table == "help_requests":
            org = "(SELECT organization_id FROM kits WHERE id=NEW.kit_id)"
            kind = "'REQ'"
            changed = "OLD.status != NEW.status OR OLD.dispatched IS NOT NEW.dispatched"
            message = """CASE WHEN NEW.status='pending' THEN 'New help request'
                WHEN NEW.status='fulfilled' THEN 'Handover confirmed'
                WHEN NEW.status='declined' THEN 'Request declined'
                WHEN NEW.dispatched IS NOT NULL THEN 'Out for delivery'
                ELSE 'Request approved' END"""
        else:
            org = "(SELECT organization_id FROM posts WHERE id=NEW.post_id)"
            kind = "CASE WHEN NEW.offered_quantity IS NULL THEN 'DRV' ELSE 'DON' END"
            changed = """OLD.status != NEW.status OR OLD.scheduled IS NOT NEW.scheduled
                         OR OLD.attended_at IS NOT NEW.attended_at"""
            message = """CASE WHEN NEW.status='received' THEN 'Donation received'
                WHEN NEW.status='cancelled' THEN 'Booking cancelled'
                WHEN NEW.attended_at IS NOT NULL THEN 'Attendance recorded'
                WHEN NEW.status='booked' THEN 'Blood drive booked'
                WHEN NEW.scheduled IS NOT NULL THEN 'Pickup arranged'
                ELSE 'New donation offer' END"""
        for event in ("INSERT", "UPDATE"):
            condition = "WHEN " + changed if event == "UPDATE" else ""
            db.execute(f"""CREATE TRIGGER IF NOT EXISTS notify_{table}_{event}
                AFTER {event} ON {table} {condition}
                BEGIN
                    INSERT INTO notifications(recipient, kind, record_id, message)
                    SELECT id, {kind}, NEW.id, {message} FROM users
                    WHERE removed=0 AND (id=NEW.user_id OR is_admin=1 OR organization_id={org});
                END""")


def summary():
    return g.db.execute("""SELECT COALESCE(MAX(id),0) AS latest, COUNT(CASE WHEN seen=0 THEN 1 END) AS unread
        FROM notifications WHERE recipient=?""", (g.user["id"],)).fetchone()


def inbox():
    entries = g.db.execute("""SELECT * FROM notifications WHERE recipient=?
        ORDER BY id DESC LIMIT 50""", (g.user["id"],)).fetchall()
    for entry in entries:
        request = entry["kind"] == "REQ"
        anchor = ("request-" if request else "order-") + str(entry["record_id"])
        if g.user["is_admin"]:
            url = "/admin?tab=" + ("requests" if request else "orders")
        elif g.user["kind"]:
            url = "/manage"
        else:
            url = "/activity?view=" + ("requests" if request else "donations")
        yield dict(entry, url=url + "#" + anchor)
