# ATHAR database demo

Run `python database/demo.py` from the project folder using Python with SQLite 3.37 or later. The demo builds a fresh database in memory with fictional records and prints the resulting counts.

| File | What Maram can show |
| --- | --- |
| `schema.sql` | The eight tables, their keys and checks on permitted values. |
| `sample.sql` | Five opening deliveries and the example charity and hospital posts. |
| `reports.sql` | How SQL calculates what the appeal still needs, what the charity has and how many drive places remain. |
| `demo.py` | The full and partial deliveries, private request visibility, kit handover and drive booking. |

Start by opening `reports.sql` and finding the two reports that use receipts. Explain why **appeal_balance** counts only deliveries for one appeal, while **item_stock** also subtracts items handed out. Then run the demo and find the two rows that both show 60 available kits. The remaining calculator count tells you which story happened.

Community and staff accounts in this database are sample identities for the demonstration. The web app will add sign-in and use the authenticated account to enforce access. The earlier ERD lists a password hash for that stage. Run the SQL scripts in the order schema, sample data and reports when exploring the database manually.
