"""Run with python app.py, then visit http://127.0.0.1:5088."""
from pathlib import Path
import os
import secrets
import sqlite3
import sys
from datetime import datetime

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "vendor"))
import notifications
from accounts import account, contact, upgrade
from guide import answer
from admin import admin_panel, create_admin, dashboard_data, dashboard_version
from flask import Flask, abort, flash, g, redirect, render_template, request, session
from werkzeug.security import generate_password_hash
from database.demo import book_drive, cancel_booking, fulfill_request, receive_offer, write_transaction

app = Flask(__name__)
app.secret_key = secrets.token_hex(32)
app.config.update(SESSION_COOKIE_SAMESITE="Lax", MAX_CONTENT_LENGTH=100_000)
DB = Path(os.getenv("ATHAR_DB", ROOT / "athar.sqlite3"))


def connect():
    db = sqlite3.connect(DB, isolation_level=None)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


def initialize():
    db = connect()
    try:
        if db.execute("SELECT 1 FROM sqlite_master WHERE name='users'").fetchone():
            return
        scripts = [ (ROOT / "database" / file).read_text(encoding="utf8")
                    for file in ("schema.sql", "reports.sql", "sample.sql") ]
        db.executescript("BEGIN IMMEDIATE;\n" + "\n".join(scripts))
        db.execute("ALTER TABLE users ADD COLUMN password_hash TEXT")
        for user in db.execute("SELECT id FROM users").fetchall():
            db.execute("UPDATE users SET password_hash=? WHERE id=?",
                       (generate_password_hash("SchoolKit25"), user["id"]))
        db.commit()
    finally:
        db.close()


def rows(sql, *args):
    return g.db.execute(sql, args).fetchall()


@app.before_request
def load_account():
    if request.endpoint == "static":
        return
    g.db = connect()
    g.user = g.db.execute("""SELECT u.id,u.name,u.phone,u.city,u.organization_id,u.is_admin,
                            u.can_offer,u.can_request,u.can_book,u.session_version,
                            CASE WHEN u.is_admin THEN 'admin' ELSE o.kind END AS kind,o.name AS organization
                            FROM users u LEFT JOIN organizations o ON o.id=u.organization_id
                            WHERE u.id=? AND u.blocked=0 AND u.removed=0 AND u.session_version=?""",
                            (session.get("user"),session.get("version",0))).fetchone()
    if request.endpoint == "live" and (not g.user or request.headers.get("X-Athar") != session.get("token")):
        abort(401)
    if session.get("user") and not g.user:
        session.clear()
        flash("Sign in again to continue.", "error")
        return redirect("/signin",303)
    if g.user:
        g.alerts = notifications.summary()
    g.token = session.setdefault("token", secrets.token_hex(24))
    if request.method == "POST" and request.form.get("token") != g.token:
        abort(400, "Please refresh this page and try again.")


@app.teardown_request
def close_connection(error):
    if "db" in g:
        g.db.close()


@app.after_request
def private_pages(response):
    if request.endpoint != "static":
        response.headers["Cache-Control"] = "no-store"
    return response


def field(name):
    value = request.form.get(name, "").strip()
    if not value or len(value) > 100:
        raise ValueError("Please complete each field in 100 characters or fewer.")
    return value


def number(name, minimum=1):
    value = field(name)
    if not value.isdecimal() or not minimum <= int(value) <= 100000:
        raise ValueError(f"Choose a whole number from {minimum} to 100000.")
    return int(value)


def done(message, path):
    flash(message)
    if path=="/manage" and g.user and g.user["is_admin"] and g.get("org"):
        path = f"/manage?org={g.org['id']}"
    return redirect(path, 303)


@app.errorhandler(ValueError)
def invalid(error):
    flash(str(error), "error")
    if request.path in ("/signin", "/register", "/help", "/settings", "/verify", "/recover"):
        return redirect(request.full_path, 303)
    if g.get("org") and g.user["is_admin"]:
        return redirect(f"/manage?org={g.org['id']}",303)
    return redirect("/manage" if g.user and g.user["kind"] else "/", 303)


app.add_url_rule("/admin", view_func=admin_panel, methods=["GET","POST"])
app.add_url_rule("/<mode>", view_func=account, methods=["GET","POST"])


@app.post("/assistant")
def assistant():
    return {"reply": answer(request.form.get("question", ""))}


@app.post("/logout")
def logout():
    session.clear()
    return redirect("/")


POSTS = """SELECT p.*,o.name AS organization,i.name AS item,i.category,i.unit,
           a.still_needed,d.places_left,d.attended
           FROM posts p JOIN organizations o ON o.id=p.organization_id
           LEFT JOIN items i ON i.id=p.item_id
           LEFT JOIN appeal_balance a ON a.post_id=p.id
           LEFT JOIN drive_places d ON d.post_id=p.id """


@app.get("/")
@app.get("/give")
def home():
    posts = rows(POSTS + "WHERE p.closed=0 ORDER BY p.id")
    bookings = set()
    if g.user:
        bookings = {r[0] for r in rows("SELECT post_id FROM responses WHERE user_id=? AND status='booked'", g.user["id"])}
    return render_template("home.html", posts=posts, bookings=bookings)


@app.route("/help", methods=["GET", "POST"])
def help_form():
    if not g.user:
        return redirect("/signin?next=/help")
    if g.user["kind"]:
        return redirect("/manage")
    if not g.user["can_request"]:
        return done("Request access is disabled for your account.", "/activity")
    if request.method == "POST":
        result = g.db.execute("""INSERT INTO help_requests(user_id,kit_id,quantity,phone,location,coordinates)
                                 SELECT ?,id,?,?,?,? FROM kits WHERE id=? AND active=1""",
                              (g.user["id"], number("quantity"), *contact(), number("kit")))
        if not result.rowcount:
            raise ValueError("Choose an available kit.")
        return done(f"Request REQ-{result.lastrowid:04d} sent. Awaiting charity review.", "/activity?view=requests")
    kits = rows("""SELECT k.*,o.name AS charity,c.kits_available,group_concat(kr.quantity_per_kit || ' × ' || i.name, ', ') AS contents
                   FROM kits k JOIN organizations o ON k.organization_id=o.id
                   JOIN kit_requirements kr ON kr.kit_id=k.id JOIN items i ON i.id=kr.item_id
                   JOIN free_kits c ON c.kit_id=k.id WHERE k.active=1 GROUP BY k.id ORDER BY o.name,k.id""")
    return render_template("help.html", kits=kits)


@app.post("/respond/<int:post>")
def respond(post):
    if not g.user:
        return redirect("/signin?next=/%23needs")
    if g.user["kind"]:
        abort(403)
    user = g.user["id"]
    action = field("action")
    if (action == "offer" and not g.user["can_offer"]) or (action == "book" and not g.user["can_book"]):
        abort(403)
    if action == "offer":
        quantity = number("quantity")
        result = g.db.execute("""INSERT INTO responses(post_id,user_id,status,offered_quantity,phone,location,coordinates,created)
                                 SELECT p.id,?,'offered',?,?,?,?,CURRENT_TIMESTAMP FROM posts p JOIN appeal_balance a ON a.post_id=p.id
                                 WHERE p.id=? AND p.closed=0 AND a.still_needed>=?""",
                              (user, quantity, *contact(), post, quantity))
        if not result.rowcount:
            raise ValueError("Check the remaining quantity on this appeal.")
        return done(f"Donation DON-{result.lastrowid:04d} offered. The charity will confirm receipt.", "/activity?view=donations")
    if action == "book" and book_drive(g.db, post, user):
        return done("Your place is reserved.", "/activity")
    if action == "cancel" and cancel_booking(g.db, post, user):
        return done("Booking cancelled. Your place is available again.", "/activity")
    raise ValueError("This booking is unavailable. Check your activity.")


REQUESTS = """SELECT h.*, (SELECT kits_available FROM free_kits WHERE kit_id=h.kit_id) AS remaining,u.name AS person,k.name AS kit,o.name AS charity
              FROM help_requests h JOIN users u ON u.id=h.user_id
              JOIN kits k ON k.id=h.kit_id JOIN organizations o ON k.organization_id=o.id """
RESPONSES = """SELECT r.*,p.title,p.closed,p.venue,p.drive_at,o.name AS organization,u.name AS person
               FROM responses r JOIN users u ON u.id=r.user_id JOIN posts p ON p.id=r.post_id JOIN organizations o ON o.id=p.organization_id """


@app.get("/activity")
def activity():
    if not g.user:
        return redirect("/signin?next=/activity")
    if g.user["kind"]:
        return redirect("/manage")
    return render_template("activity.html", **activity_data())


def activity_data():
    return dict(
        requests=rows(REQUESTS + "WHERE h.user_id=? ORDER BY h.id DESC", g.user["id"]),
        responses=rows(RESPONSES + "WHERE r.user_id=? ORDER BY r.id DESC", g.user["id"]))


@app.route("/notifications", methods=["GET","POST"])
def notification_center():
    if not g.user:
        return redirect("/signin")
    if request.method == "POST":
        through = request.form.get("through", 0, type=int)
        g.db.execute("UPDATE notifications SET seen=1 WHERE recipient=? AND id<=?",
                     (g.user["id"], min(through, g.alerts["latest"])))
        return redirect("/notifications", 303)
    return render_template("notifications.html", entries=notifications.inbox())


@app.get("/live")
def live():
    result = dict(g.alerts)
    if result["latest"] != request.args.get("since", type=int):
        event = g.db.execute("SELECT * FROM notifications WHERE recipient=? AND id=?",
                             (g.user["id"], result["latest"])).fetchone()
        if event:
            result["message"] = f"{event['kind']}-{event['record_id']:04d} · {event['message']}"
        if request.args.get("page") == "/activity" and not g.user["kind"]:
            result["activity"] = render_template("activity_list.html", **activity_data())
    tab = request.args.get("tab")
    if (request.args.get("page") == "/admin" and g.user["is_admin"]
            and tab in ("overview", "requests", "orders")):
        version = dashboard_version(tab)
        if version != request.args.get("version"):
            result["dashboard"] = render_template("dashboard_data.html", tab=tab, **dashboard_data())
            result["version"] = version
    if request.args.get("page")=="/notifications" and (
            "message" in result or result["unread"] != request.args.get("unread",type=int)):
        result["inbox"] = render_template("inbox.html", entries=notifications.inbox())
    return result, 200, {"Cache-Control": "private, no-store"}


@app.route("/manage", methods=["GET", "POST"])
def manage():
    if not g.user or not g.user["kind"]:
        abort(403)
    org = g.user["organization_id"]
    if g.user["is_admin"]:
        org = request.args.get("org", type=int)
        if not org:
            return redirect("/admin")
    g.org = g.db.execute("SELECT * FROM organizations WHERE id=?", (org,)).fetchone()
    if not g.org:
        abort(404)
    if request.method == "POST":
        action = field("action")
        if action == "close":
            result = g.db.execute("UPDATE posts SET closed=1 WHERE id=? AND organization_id=? AND closed=0",
                                  (number("id"), org))
            if not result.rowcount:
                abort(403)
            return done("Post closed.", "/manage")
        if g.org["kind"] == "hospital":
            return hospital_action(action, org)
        return charity_action(action, org)
    return render_template("manage.html",
        posts=rows(POSTS + "WHERE p.organization_id=? ORDER BY p.id DESC", org),
        offers=rows(RESPONSES + "WHERE p.organization_id=? ORDER BY r.id DESC", org),
        requests=rows(REQUESTS + "WHERE k.organization_id=? ORDER BY h.id DESC", org),
        kits=rows("""SELECT k.*,c.kits_available FROM kits k JOIN free_kits c ON k.id=c.kit_id
                     WHERE k.organization_id=? AND k.active=1""", org),
        items=rows("""SELECT i.*,coalesce(s.available,0) AS available FROM items i
                      LEFT JOIN item_stock s ON s.item_id=i.id AND s.organization_id=?""", org))


def hospital_action(action, org):
    if action == "drive":
        try:
            date = datetime.fromisoformat(field("date"))
        except ValueError:
            raise ValueError("Choose a date and time.")
        g.db.execute("""INSERT INTO posts(organization_id,title,kind,booking_limit,venue,drive_at)
                        VALUES (?,?,'blood_drive',?,?,?)""",
                     (org, field("title"), number("limit"), field("venue"), date.strftime("%Y-%m-%d %H:%M")))
        return done("Blood drive published.", "/manage")
    if action == "attend":
        check_participant("responses", number("id"))
        result = g.db.execute("""UPDATE responses SET attended_at=CURRENT_TIMESTAMP
                                 WHERE id=? AND status='booked' AND attended_at IS NULL
                                 AND post_id IN (SELECT id FROM posts WHERE organization_id=?)""",
                              (number("id"), org))
    elif action == "total":
        total = number("total", 0)
        result = g.db.execute("""UPDATE posts SET confirmed_donation_count=?
                                 WHERE id=? AND organization_id=? AND closed=1
                                 AND ? <= (SELECT attended FROM drive_places WHERE post_id=posts.id)""",
                              (total, number("id"), org, total))
    else:
        abort(403)
    if not result.rowcount:
        raise ValueError("Check attendance and the drive status before saving.")
    return done("Drive records updated.", "/manage")


def charity_action(action, org):
    if action == "item":
        g.db.execute("INSERT INTO items(name,category,unit) VALUES (?,?,?)",
                     (field("name"), field("category"), field("unit")))
        return done("Supply added to the catalog.", "/manage")
    if action == "appeal":
        result = g.db.execute("""INSERT INTO posts(organization_id,title,kind,item_id,target_quantity)
                                 SELECT ?,?,'goods',id,? FROM items WHERE id=?""",
                              (org, field("title"), number("quantity"), number("item")))
        if not result.rowcount:
            raise ValueError("Choose an item from the catalog.")
        return done("Appeal published.", "/manage")
    if action == "kit":
        with write_transaction(g.db):
            kit = g.db.execute("INSERT INTO kits(organization_id,name) VALUES (?,?)",
                               (org, field("name"))).lastrowid
            contents = []
            for item in rows("SELECT id FROM items"):
                key = f"item_{item['id']}"
                if request.form.get(key):
                    contents.append((kit, item["id"], number(key)))
            if not contents:
                raise ValueError("Enter a quantity for at least one item.")
            g.db.executemany("INSERT INTO kit_requirements VALUES (?,?,?)", contents)
        return done("Kit added to the request form.", "/manage")
    record = number("id")
    if action == "retire":
        result = g.db.execute("UPDATE kits SET active=0 WHERE id=? AND organization_id=?", (record, org))
        if result.rowcount:
            return done("Kit retired. Existing requests keep their contents.", "/manage")
    if action in ("schedule","receive"):
        check_participant("responses", record)
    if action == "schedule":
        changed = g.db.execute("""UPDATE responses SET scheduled=CURRENT_TIMESTAMP
            WHERE id=? AND scheduled IS NULL AND status='offered' AND post_id IN
            (SELECT id FROM posts WHERE organization_id=?)""", (record, org))
        if changed.rowcount:
            return done("Pickup arranged.", "/manage")
    if action == "receive" and receive_offer(g.db, record, g.user["id"], number("quantity"), org):
        return done("Delivery recorded and offer closed.", "/manage")
    if action in ("approve", "decline", "dispatch", "fulfill"):
        return review_request(record, action, org)
    raise ValueError("Check the record status, available stock and quantity.")


def check_participant(table, record):
    # Only internal callers choose between these two tables.
    if table not in ("responses", "help_requests"):
        abort(400)
    owner = g.db.execute(f"SELECT u.id,u.removed FROM {table} t JOIN users u ON u.id=t.user_id WHERE t.id=?",
                         (record,)).fetchone()
    if not owner or owner["id"] == g.user["id"] or owner["removed"]:
        raise ValueError("A different staff account and a valid member are required.")


def review_request(record, action, org):
    label = f"REQ-{record:04d}"
    target = f"/manage?org={org}" if g.user["is_admin"] else "/manage"
    tab = request.form.get("back")
    if g.user["is_admin"] and tab in ("overview", "requests"):
        target = f"/admin?tab={tab}"
    target += f"&focus={record}" if "?" in target else f"?focus={record}"
    try:
        check_participant("help_requests", record)
        if action == "fulfill":
            if not fulfill_request(g.db, record, g.user["id"], org):
                raise ValueError("Handover unavailable. Check the current status and physical stock.")
            message = "Handover confirmed. Stock updated."
        else:
            with write_transaction(g.db):
                current = g.db.execute("""SELECT h.*,f.kits_available FROM help_requests h
                    JOIN kits k ON k.id=h.kit_id JOIN free_kits f ON f.kit_id=k.id
                    WHERE h.id=? AND k.organization_id=?""", (record,org)).fetchone()
                if not current:
                    abort(403)
                expected = "approved" if action == "dispatch" else "pending"
                if current["status"] != expected or current["dispatched"]:
                    raise ValueError("This request has already changed. Review its latest status.")
                if action == "dispatch":
                    physical = g.db.execute("SELECT kits_available FROM kit_capacity WHERE kit_id=?",
                                            (current["kit_id"],)).fetchone()[0]
                    if physical < current["quantity"]:
                        raise ValueError("Insufficient stock for delivery. Replenish supplies first.")
                    g.db.execute("UPDATE help_requests SET dispatched=CURRENT_TIMESTAMP WHERE id=?", (record,))
                    message = "Out for delivery. Confirm handover when the recipient gets the kit."
                elif action == "approve":
                    if current["quantity"] > current["kits_available"]:
                        raise ValueError(f"Only {current['kits_available']} kits available. Request still pending.")
                    g.db.execute("UPDATE help_requests SET status='approved', approved_at=CURRENT_TIMESTAMP WHERE id=?", (record,))
                    message = f"Approved. Kits reserved: {current['quantity']}."
                else:
                    g.db.execute("UPDATE help_requests SET status='declined', declined_at=CURRENT_TIMESTAMP WHERE id=?", (record,))
                    message = "Declined. The member can see this in My Activity."
        flash(f"{label} · {message}")
    except ValueError as error:
        flash(f"{label} · {error}", "error")
    return redirect(target,303)


initialize()
db = connect()
with write_transaction(db):
    upgrade(db)
    notifications.install(db)
    create_admin(db, DB.with_suffix(".admin.txt"))
db.close()
if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.getenv("ATHAR_PORT", "5088")))
