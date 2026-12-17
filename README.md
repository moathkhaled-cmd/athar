# ATHAR

[Open the interactive test page](https://moathkhaled-cmd.github.io/athar/). Choose an account from **Try as** to explore the app. Each tab runs its own temporary SQLite database. Refresh to reset. Use fictional data only.

GitHub Pages runs the Flask routes with Pyodide in a browser worker. The runtime loads from jsDelivr. Run `python build_demo.py` with Flask installed after editing the Python app, SQL or templates, then commit the updated demo.zip. The local setup below saves changes across restarts.

ATHAR is a local classroom app. Members can respond to charity appeals, request a kit privately or book a blood drive. Staff review responses for their own organization.

## Start the app

On Windows, install Python 3.12 or later and double-click **Start ATHAR.cmd** in the extracted folder. The first run needs internet access for Flask. Keep the terminal open and visit http://127.0.0.1:5050. Press Ctrl+C in that terminal to stop.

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

1. Sign in as Sami. Choose Give Items on the school appeal and offer 25 pencil cases. Reserve a place on the hospital drive. Sign out.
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
