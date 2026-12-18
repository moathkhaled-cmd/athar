# ATHAR

The browser test page is in index.html. Serve this folder locally using a static HTTP server. Choose an account from **Try as** to explore the app. Each tab runs its own temporary SQLite database. Refresh to reset. Use fictional data only.

GitHub Pages runs the Flask routes with Pyodide in a browser worker. The runtime loads from jsDelivr. Run `python build_demo.py` with Flask installed after editing the Python app, SQL or templates, then commit the updated demo.zip. The local setup below saves changes across restarts.

ATHAR is a local classroom app. Members can respond to charity appeals, request a kit privately or book a blood drive. Staff review responses for their own organization.

## Start the app

On Windows, install Python 3.12 or later and double-click **Start ATHAR.cmd** in the extracted folder. The first run needs internet access for Flask. Keep the terminal open and visit http://127.0.0.1:5088. Press Ctrl+C in that terminal to stop.

Alternatively, from the project folder run these commands with Python 3.12 or later.

```
python -m pip install -r requirements.txt
python app.py
```

The first launch creates athar.sqlite3 from the SQL files. Each subsequent launch reuses it. The app signs users out when the server restarts. To repeat the original demo, stop the server and rename athar.sqlite3 to a new backup filename before restarting. Use fictional data on this laptop.

## Practice accounts

Use **SchoolKit25** for each sample account. Registering through Create Account always creates a community member.

| Account | What to try |
| --- | --- |
| sami@example.test | Give items and reserve a place at the blood drive. |
| noor@example.test | Check the existing private request in My Activity. |
| charity@example.test | Confirm deliveries and approve or fulfill requests. |
| hospital@example.test | Manage drives, attendance and confirmed totals. |
| westside@example.test | Check how a second charity sees its own requests. |

## Maram’s walkthrough

1. Sign in as Sami. Choose Give Items on the school appeal and offer 25 pencil cases with a fictional phone number and pickup address. Reserve a place on the hospital drive. Sign out.
2. Sign in as the charity. Point to the 45 available kits. Enter 15 for Sami’s delivery and confirm it. The closed offer records 15 received. The public appeal still needs 10, and the charity can make 60 kits.
3. Approve Noor’s pending request. Confirm the handover. Capacity falls to 59 kits. Sign in as Noor to see the fulfilled request.
4. Sign in as the hospital. Mark Sami present. Close the drive and save the confirmed donation count. One booking takes a place, while attendance and confirmed totals are entered separately.

## Reading the code

- Start with database/schema.sql for the eight tables. The web app adds a password hash when it creates the sample accounts.
- Read database/reports.sql for the calculations. The tightest supply limits how many complete kits can be assembled.
- In app.py follow the /respond route. The offer goes into responses, and the charity uses receive_offer in database/demo.py to confirm what arrived.
- The /manage route uses the signed-in staff member’s organization. A private request reaches that organization through the kit it belongs to.
- Templates contain the page layouts. static/app.js handles filters, dialogs and previews. static/style.css controls layout and motion.
- Run `python database/demo.py` to rehearse both delivery scenarios independently of the web app.

The sample staff credentials are shared for classroom practice. Stock reports refresh after saving or reloading a page. Browser forms use the hospital's local date and time. The hospital handles medical screening outside ATHAR.


## Tracking and account settings

Use the app at http://127.0.0.1:5088. Try the following with fictional information.

1. Choose **Account** to save a phone number and city. These prefill future forms. Edit the handover address before sending.
2. Staff can mark pickup arranged for donations or mark an approved kit request out for delivery. My Activity shows the tracking number and time of each recorded step in UTC. Direct handovers may skip transport steps.
3. The optional location button asks the browser for a pin. The map shows that point when you open it. Opening a map sends coordinates or the address to OpenStreetMap. The app does not follow a vehicle.
4. For two-step login, use a new test account. Open Account, enter your password and add the setup key to an authenticator as a time-based account. Enter the six-digit code and save the recovery code offline. Wait for the next code before signing in again. Password reset is available to enrolled accounts. Using a recovery code disables verification until you enroll again.
5. The browser tester allows switching among fictional roles. It resets on reload. Use the Flask version to demonstrate persistent accounts. Protect the SQLite file because it holds contact details and authenticator secrets.

## Ask ATHAR

The assistant in guide.py uses a small local classifier to select approved answers. It cannot access personal records, change orders or return arbitrary model text. No paid service is required.

For optional local model routing, set ATHAR_MODEL to an installed model name before starting Flask. The adapter uses a local chat completions endpoint at http://127.0.0.1:11434/v1/chat/completions and supports ATHAR_API_KEY in the server environment if the local service requires it. It sends only recognized topic words. Never put keys in demo.js or the public repository.

## Administrator walkthrough

1. Run the Flask app and open /signin. The first launch creates a random password and saves the initial sign-in details next to the database in athar.admin.txt. Keep this file private. After changing the password, the original file is out of date. In the separate browser demo, use the Administrator role with fictional data only.
2. Open Dashboard. The figures count unblocked accounts, charities, goods offers and help requests. The ring shows the percentage of goods offers marked received, including partial deliveries. The item total uses actual receipts. Blood bookings appear under Orders separately from the goods totals.
3. Choose Add charity. Name the charity, then enter a kit name and quantities for at least one item. A kit defines the supplies needed for one handover. Creating it adds no stock.
4. In Users, choose Manage. A member can offer items, request help or book drives according to the checked permissions. Charity and hospital staff work within one organization. Administrators manage all organizations and can read private requests. Use a Pakistani mobile such as 0300 1234567 or +92 300 1234567.
5. Block keeps a reversible record. Remove requires the account email and clears identifying fields while keeping transactions under Former member. Resolve open handovers first. Changes invalidate earlier sessions. An administrator cannot block, remove or demote their own account.
6. Select a row in Orders or Requests to open its organization and update progress. Recording a receipt adds stock. Confirming handover subtracts the kit contents.

Run `python test_admin.py` to verify the permissions and main workflows on a temporary database.

## Approval and handover

On Overview or Requests, use Approve to reserve supplies. The dashboard highlights the request, updates the counts and shows the next actions. If a kit needs one calculator, approving ten kits leaves ten fewer calculators available to every kit at that charity. The free_kits view subtracts reservations from physical stock. Confirm handover only after the member receives the items. This converts the reservation to a stock deduction. Use Out for delivery first for deliveries, or confirm directly for collection.

The server checks the request status inside a SQLite write transaction. A second reviewer cannot approve the same request again. If supplies are insufficient, the request stays pending. Refresh the dashboard after supplies arrive. My Activity updates automatically while the tab is visible. Resolve open requests and offers before removing or promoting an account.

## Live updates and notifications

Use the Flask app for shared testing. Sign in as a member in one browser and an administrator in another browser or a private window. Submit a request, leave My Activity visible and approve it from the dashboard. The member timeline updates within a polling cycle, normally four seconds. Returning to a hidden tab checks immediately.

SQLite triggers in notifications.py save alerts for the member, assigned organization and admins when a request, donation or booking changes. The bell shows an unread count. Notifications lists the latest 50 entries with tracking links. Mark all as read only affects that account through the last update shown. Events start when this feature is installed. Alerts stay inside ATHAR.

The static browser demo uses a separate database per tab. Switch roles within the same demo tab to see saved alerts. Cross-browser updates need the shared Flask server.

On the shared Flask server, the admin Overview, Requests and Orders tabs check for changes every four seconds while visible. The Live badge changes to Reconnecting if a check fails. New offers count toward donation orders immediately. Items collected increases only when staff confirm receipt. The percentage is received orders divided by all goods orders, including opening stock.

## Hospitals and Arabic

Use Dashboard → Add hospital to create an organization for blood drives. Enter the name and select Create hospital. Publish a drive with a title, venue, date, time and number of places. Use Users → Manage to assign an account to that hospital. Staff can manage their assigned hospital only.

Use العربية or English in the header. The browser remembers the language on this site. The switch preserves unfinished form values. Arabic uses right-to-left navigation and forms. Contact numbers and email inputs retain left-to-right entry. The local guide recognizes Arabic terms for tracking, donations, blood drives and account help.
