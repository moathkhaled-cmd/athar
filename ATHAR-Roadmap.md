# ATHAR | Community donations and help requests

*Maram's Database Administration project · Final roadmap · 17 December 2026*

## One place to give or ask for help

Anyone can browse ATHAR. A person can offer supplies, ask a charity for help or sign up for a hospital blood drive. People use the same account for all three actions.

### Three roles in one small web app

| Who | What they can do | What stays private |
| --- | --- | --- |
| Community member | Offer goods, request a kit or join a blood drive. | Their own requests, offers and bookings appear in My Activity. |
| Charity | Publish needs, confirm deliveries and give out kits. | Only its team can manage its stock and review requests sent to it. |
| Hospital | Request blood donors, set a place and date, and manage sign-ups. | Only its team can manage its drives and view their sign-up lists. |

For the demo, visitors can create a member account. Staff accounts are set up in advance. Visitors cannot give themselves charity or hospital access.

### The first story Maram can demonstrate

**A family asks for help.** Noor chooses a charity, selects one school kit and sends a private request. She can check its status. Her name and request never appear on the public board.

**A charity posts a need.** The charity wants to prepare 70 kits. It publishes a request for 25 pencil cases. Sami offers to bring them. Staff see the offer immediately and confirm receipt when the cases arrive.

**The charity hands over the kit.** Staff review Noor’s request, confirm the handover and mark it fulfilled. Noor sees the update. The stock report reflects the supplies used exactly once.

### A hospital asks for donors

City Hospital posts a drive with 20 places. Sami signs up, leaving 19. If he cancels, the place opens again. The hospital can close the drive, mark attendance and record its confirmed donation total separately.

> Organizations share needs publicly. People ask for help privately. Only the person who asked and the selected charity can read the request.

---

## What counts as a donation?

A promise helps staff plan. Only a received item can go into a kit. Maram can show the difference by opening the same stock report before and after a delivery.

### A charity wants to prepare 70 school kits

| Item | Per kit | In stock | Kits possible |
| --- | --- | --- | --- |
| School bags | 1 | 100 | 100 |
| Notebooks | 5 | 400 | 80 |
| Pens | 3 | 300 | 100 |
| Pencil cases | 1 | 45 | 45 |
| Calculators | 1 | 70 | 70 |

**45 kits available.** Divide each stock count by the amount used in one kit. Round down and choose the smallest result. If a required item has no stock, the answer is zero.

**45 to 70 kits.** Sami’s offer leaves capacity at 45. Once staff confirm all 25 cases arrived, capacity reaches 70. The charity closes the public need.

**70 to 60 kits.** Give one kit to Noor and nine to other households. The report shows 10 kits distributed, 60 calculators left and enough supplies for 60 more. Distributing kits leaves the original appeal closed.

**Partial delivery test.** Reset to 45 kits. If 15 of 25 cases arrive, staff record 15 and close that offer. Capacity reaches 60 and the appeal stays open for 10 more cases. Sami or another donor can make a new offer. Confirming the original offer again adds zero stock.

### How to add another type

**Goods.** Staff add an item, category and counting unit. A winter kit uses two blankets, so six blankets make three kits. A single blanket can also be offered as a one-item kit.

**Events.** A hospital publishes a blood drive using the same public board. Count registrations, attendance and confirmed donations separately. For example, 18 people register, 15 attend and the hospital reports 12 donations. An unreported total stays blank.

> New goods and events can reuse these two processes. Payments and equipment loans would need their own rules. Hospitals handle screening and collection. ATHAR stores no patient records or medical histories.

---

## How we will build it

Estimate 10 study sessions of 1 to 2 hours. Use fictional accounts for two charities, a hospital, Sami, Noor and nine more households. Record opening stock as confirmed deliveries on earlier closed posts for the first charity. Reset these records between tests.

| Session | Work | Ready when Maram can… |
| --- | --- | --- |
| 01 | Write the introduction and confirm the course database software. | Explain the three roles and who can see Noor’s request. |
| 02 | Draw the entity relationship diagram (ERD) and label the keys. | Trace a public post and a private request to the same charity. |
| 03 | Create tables, constraints and sample accounts. | Rebuild the database and reject an invalid reference. |
| 04 | Add public needs, offers and receipt confirmation. | Record 15 of 25 cases, close the offer and show 10 still needed. |
| 05 | Add private requests, kit calculations and handovers. | Demonstrate 45, then 70, then 60 kits and reject a repeat handover. |
| 06 | Add hospital drives, sign-ups, cancellation and attendance. | Block a duplicate or full booking and reopen a cancelled place. |
| 07 | Compare three designs using the Product Design skill. | Find both Give and Request Help from the first screen. |
| 08 | Connect the five screens to SQL and check access for each account. | Show why one charity cannot open another charity’s requests. |
| 09 | Test failures, make a backup and restore it into a separate copy. | Compare stock, private request status and sign-up counts. |
| 10 | Capture results, write the report and rehearse. | Tell Noor’s story and explain a blood drive in three minutes. |

### Five screens, shared wherever possible

**Home** lists needs and drives. **Respond** shows an offer or booking form. **Request Help** sends a private request. **My Activity** shows personal updates. **Manage** gives each organization its own posts, actions and reports.

For the design test, ask a classmate to offer supplies and then request help. Check that they can tell which information will be public before submitting either form.

> Use the course database. If the choice is open, try SQLite, Python with Flask and plain HTML forms. Use a server database if the course requires database-level roles. This estimate covers a classroom demo only.

---

## Eight tables Maram can explain

Build the goods flow first. Blood drives reuse the public posts and responses. Private help requests have their own table so the public board never needs to read them.

| Purpose | Tables | What each record means |
| --- | --- | --- |
| Accounts | Users, Organizations | Members act for themselves. Staff belong to a charity or hospital. |
| Public board | Posts, Responses | An organization posts one item need or drive. The post type determines whether a member offers goods or books a place. |
| Private help | HelpRequests | A member asks one charity for a kit and quantity. Store the status and handover date here. |
| Supplies | Items | An item has a category, name and unit. Each goods post identifies its item. |
| Kit contents | Kits, KitRequirements | Each charity defines its kits. A requirement links one kit to an item and quantity. |

### What the SQL must prove

**Visibility.** Anyone can read open posts. Only the requester and the chosen charity can view a help request. Staff can update only their organization’s records. Test with a second charity and a different member, including by opening a record directly.

**Two calculations.** Subtract a post’s confirmed receipts from its target to find the outstanding need. For stock, total all receipts per charity and item, then subtract supplies handed out. Freeze a kit when first requested. Copy it to a new ID for revisions.

**One handover per request.** Start at Pending. Staff can approve or decline. At handover, check stock and mark an approved request Fulfilled in one transaction. Reject insufficient stock and repeated confirmations. Approval alone reserves nothing.

**Blood drives.** Only hospital staff can post a drive. Allow one active booking per person per drive. Reject full or closed drives. For the final place or kit, test two attempts together. Only one should succeed.

### Five pieces of coursework

1. Introduction describing the problem, users and limits of the classroom demo.
2. ERD showing all eight tables, primary and foreign keys, and relationships.
3. SQL scripts to create tables, load sample data, run reports and test failures.
4. Screenshots of the private request, stock changes, hospital drive and blocked access.
5. Report explaining the results, backup and restore test, limitations and future work.

> Later, AI could explain a shortage report using only totals. Version one needs no AI service. All calculations and access checks stay in the application and database.
