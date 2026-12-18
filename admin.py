"""Dashboard queries and account changes for administrators."""
import re
import secrets
import sys
from flask import abort, flash, g, redirect, render_template, request
from werkzeug.security import generate_password_hash
from accounts import pakistan_phone
from database.demo import write_transaction


def create_admin(db, path):
    # Provision a separate account on first launch. Never promote an existing email.
    if db.execute("SELECT 1 FROM users WHERE is_admin=1").fetchone():
        return
    email = "admin@example.test"
    if db.execute("SELECT 1 FROM users WHERE email=?", (email,)).fetchone():
        email = f"admin-{secrets.token_hex(4)}@example.test"
    password = secrets.token_urlsafe(15)
    db.execute("""INSERT INTO users(name,email,password_hash,is_admin)
                  VALUES ('Administrator',?,?,1)""", (email, generate_password_hash(password)))
    if sys.platform != "emscripten":
        path.write_text(f"ATHAR local administrator\n{email}\n{password}\n", encoding="utf8")


def field(key):
    return request.form.get(key, "").strip()


def check_open_activity(user_id):
    pending = g.db.execute("""SELECT 1 FROM help_requests WHERE user_id=? AND status IN ('pending','approved')
        UNION ALL SELECT 1 FROM responses WHERE user_id=? AND status='offered' LIMIT 1""",
        (user_id,user_id)).fetchone()
    if pending:
        raise ValueError("Resolve this member’s open requests and donation offers before removal or promotion.")


def update_user(action):
    user_id = request.form.get("id", type=int)
    user = g.db.execute("SELECT * FROM users WHERE id=? AND removed=0", (user_id,)).fetchone()
    if not user:
        abort(404)
    own_account = user_id == g.user["id"]
    if own_account and action not in ("edit", "password"):
        raise ValueError("Use another administrator to change your access.")
    if action in ("block", "unblock"):
        g.db.execute("UPDATE users SET blocked=?, session_version=session_version+1 WHERE id=?",
                     (action == "block", user_id))
        return "Account blocked." if action == "block" else "Account unblocked."
    if action == "remove":
        if field("confirmation") != user["email"]:
            raise ValueError("Type the account email to confirm removal.")
        check_open_activity(user_id)
        g.db.execute("DELETE FROM notifications WHERE recipient=?", (user_id,))
        # Preserve foreign keys and completed stock movements, clearing personal details.
        g.db.execute("""UPDATE users SET name='Former member', email=?, password_hash=NULL,
            phone=NULL,city=NULL,organization_id=NULL,totp=NULL,setup_key=NULL,backup=NULL,
            is_admin=0,removed=1,blocked=1,session_version=session_version+1 WHERE id=?""",
            (secrets.token_hex(16), user_id))
        g.db.execute("""UPDATE responses SET phone=NULL,location=NULL,coordinates=NULL,
            status=CASE WHEN status='booked' AND attended_at IS NULL AND post_id IN
            (SELECT id FROM posts WHERE closed=0) THEN 'cancelled' ELSE status END
            WHERE user_id=?""", (user_id,))
        g.db.execute("""UPDATE help_requests SET phone=NULL,location=NULL,coordinates=NULL
                        WHERE user_id=?""", (user_id,))
        return "Account removed. Transaction history now uses Former member."
    if action == "password":
        password = request.form.get("password", "")
        if not 8 <= len(password) <= 128 or password != request.form.get("confirm"):
            raise ValueError("Use 8 to 128 characters and match both passwords.")
        g.db.execute("""UPDATE users SET password_hash=?,failures=0,retry_at=0,
                      session_version=session_version+1 WHERE id=?""",
                     (generate_password_hash(password), user_id))
        return "Password updated. Sign in again with the new password."
    if action != "edit":
        abort(400)
    name, email, city = field("name"), field("email").lower(), field("city")
    phone = pakistan_phone(field("phone")) if field("phone") else None
    if not 2 <= len(name) <= 80 or len(city)>150:
        raise ValueError("Check the name and city.")
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email) or len(email)>150:
        raise ValueError("Enter a valid email.")
    if g.db.execute("SELECT 1 FROM users WHERE email=? AND id<>?", (email,user_id)).fetchone():
        raise ValueError("Another account already uses this email.")
    role = field("role")
    admin = role == "admin"
    organization = None
    if role not in ("admin", "member"):
        org = g.db.execute("SELECT id FROM organizations WHERE id=?", (role,)).fetchone()
        if not org:
            raise ValueError("Choose a valid organization.")
        organization = org["id"]
    if own_account and not admin:
        raise ValueError("You cannot remove your own administrator role.")
    if (admin or organization) and not (user["organization_id"] or user["is_admin"]):
        check_open_activity(user_id)
        if g.db.execute("""SELECT 1 FROM responses r JOIN posts p ON r.post_id=p.id
                WHERE r.user_id=? AND r.status='booked' AND r.attended_at IS NULL AND p.closed=0""",
                (user_id,)).fetchone():
            raise ValueError("Complete or cancel the member’s booking before promotion.")
    if organization != user["organization_id"] or admin != user["is_admin"]:
        g.db.execute("DELETE FROM notifications WHERE recipient=?", (user_id,))
    permissions = [int(key in request.form) for key in ("can_offer","can_request","can_book")]
    g.db.execute("""UPDATE users SET name=?,email=?,city=?,phone=?,is_admin=?,organization_id=?,
                 can_offer=?,can_request=?,can_book=?,session_version=session_version+1 WHERE id=?""",
                 (name,email,city,phone,admin,organization,*permissions,user_id))
    return "Account updated. Changes apply at the next sign-in."


def admin_panel():
    if not g.user or not g.user["is_admin"]:
        abort(403)
    if request.method == "POST":
        action = field("action")
        target = "/admin?tab=users"
        try:
            with write_transaction(g.db):
                if not g.db.execute("""SELECT 1 FROM users WHERE id=? AND is_admin=1
                         AND blocked=0 AND session_version=?""",
                         (g.user["id"],g.user["session_version"])).fetchone():
                    abort(403)
                if action in ("charity", "hospital"):
                    name = field("name")
                    if not 2 <= len(name) <= 100:
                        raise ValueError("Enter an organization name between 2 and 100 characters.")
                    if g.db.execute("SELECT 1 FROM organizations WHERE lower(name)=lower(?)",(name,)).fetchone():
                        raise ValueError("An organization already has that name.")
                    org = g.db.execute("INSERT INTO organizations(name,kind) VALUES (?,?)",(name, action)).lastrowid
                    target = f"/manage?org={org}"
                    if action == "hospital":
                        message = "Hospital created. Publish a blood drive here or assign staff in Users."
                    else:
                        target += "&newkit=1#supplies"
                        message = "Charity created. Open Create a kit to choose supplies."
                else:
                    message = update_user(action)
                    if request.form.get("id",type=int)==g.user["id"]:
                        target = "/signin"
            flash(message)
        except ValueError as error:
            flash(str(error),"error")
            target = "/admin?tab=organizations" if action in ("hospital","charity") else target
        return redirect(target,303)

    tab = request.args.get("tab","overview")
    if tab not in ("overview","users","organizations","orders","requests"):
        abort(404)
    version = dashboard_version(tab)
    return render_template("admin.html", tab=tab, version=version, **dashboard_data())


def dashboard_version(tab):
    # Notifications cover requests, donations and bookings. The Overview
    # also displays four totals that change without a notification.
    if tab != "overview":
        return str(g.alerts["latest"])
    totals = g.db.execute("""SELECT COUNT(*), COALESCE(SUM(blocked),0),
        (SELECT COUNT(*) FROM organizations WHERE kind='charity'),
        (SELECT COUNT(*) FROM kits WHERE active=1)
        FROM users WHERE removed=0""").fetchone()
    return "-".join(map(str, [g.alerts["latest"], *totals]))


def dashboard_data():
    if not g.user or not g.user["is_admin"]:
        abort(403)

    def records(query):
        return g.db.execute(query).fetchall()

    users = records("""SELECT u.id,u.name,u.email,u.phone,u.city,u.blocked,u.is_admin,
        u.can_offer,u.can_request,u.can_book,u.organization_id,o.name AS organization,o.kind
        FROM users u LEFT JOIN organizations o ON o.id=u.organization_id
        WHERE removed=0 ORDER BY u.id DESC""")
    organizations = records("""SELECT o.*, (SELECT count(*) FROM kits WHERE organization_id=o.id AND active=1) AS kits,
        (SELECT count(*) FROM posts WHERE organization_id=o.id AND closed=0) AS appeals
        FROM organizations o ORDER BY o.id DESC""")
    orders = records("""SELECT r.id,u.name,p.title AS item,p.organization_id,o.name AS organization,
        coalesce(r.received_quantity,r.offered_quantity,1) AS quantity,p.kind,
        CASE WHEN r.attended_at IS NOT NULL THEN 'attended'
             WHEN r.scheduled IS NOT NULL AND r.status='offered' THEN 'pickup arranged'
             ELSE r.status END AS stage
        FROM responses r JOIN posts p ON p.id=r.post_id JOIN users u ON u.id=r.user_id
        JOIN organizations o ON o.id=p.organization_id ORDER BY r.id DESC""")
    requests = records("""SELECT h.id,u.name,k.name AS item,k.organization_id,o.name AS organization,
        h.quantity,(SELECT kits_available FROM free_kits WHERE kit_id=h.kit_id) AS remaining,CASE WHEN h.dispatched IS NOT NULL AND h.status='approved'
        THEN 'out for delivery' ELSE h.status END AS stage
        FROM help_requests h JOIN users u ON u.id=h.user_id JOIN kits k ON k.id=h.kit_id
        JOIN organizations o ON o.id=k.organization_id ORDER BY h.id DESC""")
    return dict(users=users, organizations=organizations, orders=orders, requests=requests)
