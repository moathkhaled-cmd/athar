"""Account details and optional authenticator verification."""
import base64
import hmac
import re
import secrets
import time

from flask import g, request, session, render_template, redirect, flash, abort
from werkzeug.security import check_password_hash, generate_password_hash


def upgrade(db):
    # Add columns once, preserving earlier classroom records.
    changes = {
        "users": ["is_admin INTEGER DEFAULT 0", "blocked INTEGER DEFAULT 0", "removed INTEGER DEFAULT 0",
                  "can_offer INTEGER DEFAULT 1", "can_request INTEGER DEFAULT 1", "can_book INTEGER DEFAULT 1",
                  "session_version INTEGER DEFAULT 0", "phone TEXT", "city TEXT", "totp TEXT", "setup_key TEXT", "backup TEXT",
                  "last_step INTEGER DEFAULT -1", "failures INTEGER DEFAULT 0", "retry_at INTEGER DEFAULT 0"],
        "responses": ["phone TEXT", "location TEXT", "coordinates TEXT", "created TEXT", "scheduled TEXT"],
        "help_requests": ["phone TEXT", "location TEXT", "coordinates TEXT", "approved_at TEXT",
                          "dispatched TEXT", "declined_at TEXT"],
    }
    for table, definitions in changes.items():
        columns = {r[1] for r in db.execute(f"PRAGMA table_info({table})")}
        for definition in definitions:
            if definition.split()[0] not in columns:
                db.execute(f"ALTER TABLE {table} ADD COLUMN {definition}")


    # Physical inventory changes at handover. Until then, approved kits reserve
    # each component, including components shared by different kit designs.
    db.execute("""CREATE VIEW IF NOT EXISTS free_kits AS
        WITH reserved AS (
            SELECT k.organization_id, r.item_id, SUM(h.quantity*r.quantity_per_kit) AS held
            FROM help_requests h JOIN kits k ON k.id=h.kit_id
            JOIN kit_requirements r ON r.kit_id=k.id
            WHERE h.status='approved' GROUP BY k.organization_id,r.item_id
        )
        SELECT k.id AS kit_id, MAX(0, MIN(
            (COALESCE(s.available,0)-COALESCE(v.held,0))/r.quantity_per_kit
        )) AS kits_available
        FROM kits k JOIN kit_requirements r ON r.kit_id=k.id
        LEFT JOIN item_stock s ON s.organization_id=k.organization_id AND s.item_id=r.item_id
        LEFT JOIN reserved v ON v.organization_id=k.organization_id AND v.item_id=r.item_id
        GROUP BY k.id""")


def pakistan_phone(value):
    digits = re.sub(r"[ ()-]", "", value)
    match = re.fullmatch(r"(?:0|\+92|0092|92)(3[0-9]{9})", digits)
    if not match:
        raise ValueError("Enter a Pakistani mobile number, such as 0300 1234567 or +92 300 1234567.")
    local = match.group(1)
    return f"+92 {local[:3]} {local[3:]}"


def contact():
    phone = request.form.get("phone", "").strip()
    place = request.form.get("location", "").strip()
    phone = pakistan_phone(phone)
    if not 2 <= len(place) <= 150:
        raise ValueError("Enter your city or handover location.")
    pin = request.form.get("coordinates", "")
    if pin:
        try:
            lat, lon = map(float, pin.split(","))
            if not (-85 <= lat <= 85 and -180 <= lon <= 180):
                raise ValueError()
            pin = f"{lat:.5f},{lon:.5f}"
        except ValueError:
            raise ValueError("Choose a valid map pin.")
    return phone, place, pin


def code_at(key, step):
    digest = hmac.digest(base64.b32decode(key), step.to_bytes(8, "big"), "sha1")
    offset = digest[-1] & 15
    number = int.from_bytes(digest[offset:offset+4], "big") & 0x7fffffff
    return f"{number % 1000000:06d}"


def failed(user):
    g.db.execute("""UPDATE users SET failures=failures+1,
        retry_at=CASE WHEN failures>=4 THEN unixepoch()+120 ELSE 0 END WHERE id=?""", (user["id"],))
    raise ValueError("Check your sign-in details or verification code.")


def allowed(user):
    if not user:
        raise ValueError("Check your sign-in details or verification code.")
    if user["blocked"] or user["removed"]:
        raise ValueError("Account unavailable. Contact the administrator.")
    if user["retry_at"] > time.time():
        raise ValueError("Please wait two minutes before trying again.")


def verify(user, setup=False):
    allowed(user)
    code = request.form.get("code", "").strip()
    key = user["setup_key" if setup else "totp"]
    if not key:
        abort(403)
    if not setup and user["backup"] and len(code) == 16 and check_password_hash(user["backup"], code):
        if g.db.execute("""UPDATE users SET backup=NULL,totp=NULL,setup_key=NULL
                           WHERE id=? AND backup=?""", (user["id"], user["backup"])).rowcount:
            flash("Recovery code used. Set up your authenticator again in Account.")
            return
        abort(403)
    step = int(time.time()) // 30
    for counter in (step, step-1, step+1):
        if code.isascii() and hmac.compare_digest(code_at(key, counter), code):
            if setup:
                recovery = secrets.token_hex(8)
                changed = g.db.execute("""UPDATE users SET totp=setup_key,setup_key=NULL,
                    last_step=?,backup=?,failures=0,retry_at=0 WHERE id=? AND setup_key=? AND totp IS NULL""",
                    (counter, generate_password_hash(recovery), user["id"], key))
                if changed.rowcount:
                    return recovery
            elif g.db.execute("""UPDATE users SET last_step=? WHERE id=? AND totp=? AND last_step<?""",
                              (counter, user["id"], key, counter)).rowcount:
                return
    failed(user)


def finish(user, dest):
    g.db.execute("UPDATE users SET failures=0,retry_at=0 WHERE id=?", (user["id"],))
    session.clear()
    session["user"] = user["id"]
    session["version"] = user["session_version"]
    if user["is_admin"]:
        return redirect("/admin",303)
    return redirect("/manage" if user["organization_id"] else dest, 303)


def account(mode):
    if mode not in ("signin", "register", "verify", "settings", "recover"):
        abort(404)
    dest = request.args.get("next", "/")
    if dest == "/#needs":
        dest = "/give"
    if dest not in ("/help", "/activity", "/", "/give"):
        dest = "/"
    if mode == "settings":
        if not g.user:
            return redirect("/signin")
        user = g.db.execute("SELECT * FROM users WHERE id=?", (g.user["id"],)).fetchone()
        recovery = None
        if request.method == "POST":
            action = request.form.get("action")
            if action == "profile":
                phone, city, _ = contact()
                g.db.execute("UPDATE users SET phone=?,city=? WHERE id=?", (phone, city, user["id"]))
                flash("Contact details saved.")
                return redirect("/settings")
            if action == "enable":
                if session.get("setup_until", 0) < time.time():
                    raise ValueError("Start setup again to get a new key.")
                recovery = verify(user, True)
                session.pop("setup_until", None)
            else:
                allowed(user)
                if not check_password_hash(user["password_hash"], request.form.get("password", "")):
                    failed(user)
                if action == "setup" and not user["totp"]:
                    key = base64.b32encode(secrets.token_bytes(20)).decode()
                    g.db.execute("UPDATE users SET setup_key=? WHERE id=?", (key, user["id"]))
                    session["setup_until"] = time.time() + 600
                elif action == "disable":
                    verify(user)
                    g.db.execute("UPDATE users SET totp=NULL,backup=NULL,setup_key=NULL WHERE id=?", (user["id"],))
                else:
                    abort(400)
                return redirect("/settings")
        setup_key = user["setup_key"] if session.get("setup_until", 0) > time.time() else None
        return render_template("settings.html", user=user, setup_key=setup_key, recovery=recovery)
    if mode == "verify" and session.get("until", 0) < time.time():
        return redirect("/signin")
    if request.method == "GET":
        return render_template("account.html", mode=mode, next_page=dest)
    if mode == "verify":
        user = g.db.execute("SELECT * FROM users WHERE id=?", (session["pending"],)).fetchone()
        if not user or session.get("pending_version") != user["session_version"]:
            session.clear()
            return redirect("/signin")
        verify(user)
        return finish(user, session["dest"])
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email) or len(email)>150:
        raise ValueError("Enter a valid email address.")
    if mode in ("register","recover"):
        if not 8 <= len(password) <= 128 or password != request.form.get("confirm"):
            raise ValueError("Use 8 to 128 characters and match both passwords.")
    if mode == "register":
        phone, city, _ = contact()
        name = request.form.get("name", "").strip()
        if not 2 <= len(name) <= 80:
            raise ValueError("Enter your name.")
        result = g.db.execute("""INSERT OR IGNORE INTO users(name,email,password_hash,phone,city)
                                 VALUES (?,?,?,?,?)""", (name,email,generate_password_hash(password),phone,city))
        if not result.rowcount:
            raise ValueError("This email is already registered.")
    user = g.db.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
    allowed(user)
    if mode == "recover":
        if not user["totp"]:
            failed(user)
        verify(user)
        g.db.execute("UPDATE users SET password_hash=? WHERE id=?", (generate_password_hash(password),user["id"]))
    elif not check_password_hash(user["password_hash"], password):
        failed(user)
    elif user["totp"]:
        session.clear()
        session.update(pending=user["id"], pending_version=user["session_version"], until=time.time()+300, dest=dest)
        return redirect("/verify")
    return finish(user, dest)
