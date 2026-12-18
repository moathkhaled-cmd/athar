"""Run the ATHAR classroom examples in a fresh, in-memory SQLite database."""

from contextlib import closing, contextmanager
from pathlib import Path
import sqlite3


DATABASE_DIR = Path(__file__).parent


def open_demo():
    connection = sqlite3.connect(":memory:", isolation_level=None)
    for filename in ("schema.sql", "reports.sql", "sample.sql"):
        connection.executescript((DATABASE_DIR / filename).read_text(encoding="utf-8"))
    return connection


@contextmanager
def write_transaction(connection):
    # Take the SQLite write lock before checking stock or places.
    connection.execute("BEGIN IMMEDIATE")
    try:
        yield
        connection.commit()
    except BaseException:
        connection.rollback()
        raise


def check_scope(db, staff_id, scope):
    if scope is None:
        return
    if not db.execute("""SELECT id FROM users WHERE id=? AND blocked=0
                         AND (is_admin=1 OR organization_id=?)""", (staff_id,scope)).fetchone():
        raise ValueError("This organization is outside your account permissions.")


def receive_offer(db, response_id, staff_id, quantity, scope=None):
    with write_transaction(db):
        check_scope(db, staff_id, scope)
        result = db.execute(
            """UPDATE responses
               SET status = 'received', received_quantity = ?, received_at = CURRENT_TIMESTAMP
               WHERE id = ? AND status = 'offered' AND ? BETWEEN 1 AND offered_quantity
                 AND post_id IN (
                     SELECT p.id FROM posts p JOIN users u ON COALESCE(?,u.organization_id) = p.organization_id
                     WHERE p.kind = 'goods' AND u.id = ?
                 )
               RETURNING post_id""",
            (quantity, response_id, quantity, scope, staff_id),
        ).fetchone()
        if result is None:
            return False
        db.execute(
            """UPDATE posts SET closed = 1
               WHERE id = ? AND id IN (SELECT post_id FROM appeal_balance WHERE still_needed = 0)""",
            result,
        )
        return True


def fulfill_request(db, request_id, staff_id, scope=None):
    with write_transaction(db):
        check_scope(db, staff_id, scope)
        return db.execute(
            """UPDATE help_requests SET status = 'fulfilled', fulfilled_at = CURRENT_TIMESTAMP
               WHERE id = ? AND status = 'approved'
                 AND kit_id IN (
                     SELECT k.id FROM kits k JOIN users u ON COALESCE(?,u.organization_id) = k.organization_id
                     WHERE u.id = ?
                 )
                 AND quantity <= (SELECT kits_available FROM kit_capacity WHERE kit_id = help_requests.kit_id)""",
            (request_id, scope, staff_id),
        ).rowcount == 1


def book_drive(db, post_id, member_id):
    with write_transaction(db):
        return db.execute(
            """INSERT INTO responses (post_id, user_id, status)
               SELECT p.id, u.id, 'booked' FROM posts p
               JOIN drive_places d ON d.post_id = p.id
               JOIN users u ON u.id = ? AND u.organization_id IS NULL
               WHERE p.id = ? AND p.closed = 0 AND d.places_left > 0
               ON CONFLICT (post_id, user_id) WHERE status IN ('booked', 'cancelled')
               DO UPDATE SET status = 'booked' WHERE responses.status = 'cancelled'""",
            (member_id, post_id),
        ).rowcount == 1


def cancel_booking(db, post_id, member_id):
    return db.execute(
        """UPDATE responses SET status = 'cancelled'
           WHERE post_id = ? AND user_id = ? AND status = 'booked' AND attended_at IS NULL
             AND post_id IN (SELECT id FROM posts WHERE kind = 'blood_drive' AND closed = 0)""",
        (post_id, member_id),
    ).rowcount == 1


def visible_requests(db, viewer_id):
    return db.execute(
        """SELECT h.id FROM help_requests h
           JOIN kits k ON k.id = h.kit_id
           JOIN users viewer ON viewer.id = ?
           WHERE h.user_id = viewer.id OR k.organization_id = viewer.organization_id""",
        (viewer_id,),
    ).fetchall()


def add_sample_offer(db):
    return db.execute(
        """INSERT INTO responses (post_id, user_id, status, offered_quantity)
           VALUES (6, 1, 'offered', 25)"""
    ).lastrowid


def snapshot(db):
    capacity = db.execute("SELECT kits_available FROM kit_capacity WHERE kit_id = 1").fetchone()[0]
    still_needed = db.execute("SELECT still_needed FROM appeal_balance WHERE post_id = 6").fetchone()[0]
    calculators = db.execute(
        "SELECT available FROM item_stock WHERE organization_id = 1 AND item_id = 5"
    ).fetchone()[0]
    return capacity, still_needed, calculators


def main():
    with closing(open_demo()) as db:
        print("Stage                              Kits   Appeal needs   Calculators")

        def show(stage, expected):
            actual = snapshot(db)
            assert actual == expected, (stage, actual, expected)
            kits, needed, calculators = actual
            print(f"{stage:34} {kits:4} {needed:14} {calculators:13}")

        show("Opening stock", (45, 25, 70))
        offer = add_sample_offer(db)
        show("Sami offers 25", (45, 25, 70))
        assert not receive_offer(db, offer, 5, 25)
        assert not receive_offer(db, offer, 3, 26)
        assert receive_offer(db, offer, 3, 25)
        show("Charity receives 25", (70, 0, 70))
        assert db.execute("SELECT closed FROM posts WHERE id = 6").fetchone() == (1,)
        assert visible_requests(db, 2) == [(1,)]
        assert visible_requests(db, 3) == [(1,)]
        assert visible_requests(db, 1) == visible_requests(db, 5) == []
        db.execute("UPDATE help_requests SET status = 'approved' WHERE id = 1")
        assert not fulfill_request(db, 1, 5)
        assert fulfill_request(db, 1, 3)
        assert not fulfill_request(db, 1, 3)
        for number in range(1, 10):
            member = db.execute(
                "INSERT INTO users (name, email) VALUES (?, ?)",
                (f"Household {number}", f"household{number}@example.test"),
            ).lastrowid
            request = db.execute(
                "INSERT INTO help_requests (user_id, kit_id, quantity, status) VALUES (?, 1, 1, 'approved')",
                (member,),
            ).lastrowid
            assert fulfill_request(db, request, 3)
        show("Charity hands out 10 kits", (60, 0, 60))
        too_large = db.execute(
            "INSERT INTO help_requests (user_id, kit_id, quantity, status) VALUES (2, 1, 61, 'approved')"
        ).lastrowid
        assert not fulfill_request(db, too_large, 3)

    with closing(open_demo()) as db:
        offer = add_sample_offer(db)
        assert receive_offer(db, offer, 3, 15)
        assert not receive_offer(db, offer, 3, 10)
        show("Separate run: receives 15", (60, 10, 70))
        assert db.execute("SELECT closed FROM posts WHERE id = 6").fetchone() == (0,)
        new_offer = db.execute(
            "INSERT INTO responses (post_id, user_id, status, offered_quantity) VALUES (6, 1, 'offered', 10)"
        ).lastrowid
        assert receive_offer(db, new_offer, 3, 10)
        show("New offer delivers final 10", (70, 0, 70))

        assert book_drive(db, 7, 1)
        assert not book_drive(db, 7, 1)
        assert db.execute("SELECT places_left FROM drive_places WHERE post_id = 7").fetchone() == (19,)
        assert cancel_booking(db, 7, 1)
        assert db.execute("SELECT places_left FROM drive_places WHERE post_id = 7").fetchone() == (20,)
        db.execute("UPDATE posts SET booking_limit = 1 WHERE id = 7")
        assert book_drive(db, 7, 1)
        assert not book_drive(db, 7, 2)
        db.execute("UPDATE posts SET closed = 1 WHERE id = 7")
        assert not book_drive(db, 7, 2)
        assert db.execute("SELECT confirmed_donation_count FROM drive_places").fetchone() == (None,)
        assert snapshot(db) == (70, 0, 70)
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []
    print("Checks passed for duplicate actions, private requests, stock limits and drive bookings.")


if __name__ == "__main__":
    main()
