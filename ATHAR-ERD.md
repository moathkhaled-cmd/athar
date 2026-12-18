# ATHAR | First ERD and presentation guide

The diagram shows eight tables. **PK** means primary key, the unique ID of a row. **FK** means foreign key, a link to a row in another table. A crow’s foot means many. A circle means zero is allowed.

```mermaid
erDiagram
    Organizations o|--o{ Users : has_staff
    Organizations ||--o{ Posts : publishes
    Organizations ||--o{ Kits : defines
    Items o|--o{ Posts : requested_in
    Posts ||--o{ Responses : receives
    Users ||--o{ Notifications : receives
    Notifications {
        int id PK
        int recipient FK
        string kind
        int record_id
        string message
        string created
        int seen
    }
    Users ||--o{ Responses : submits
    Users ||--o{ HelpRequests : makes
    Kits ||--o{ HelpRequests : requested_as
    Kits ||--|{ KitRequirements : contains
    Items ||--o{ KitRequirements : used_in

    Organizations {
        int organization_id PK
        string name
        string organization_type
    }
    Users {
        int user_id PK
        int organization_id FK "Empty for members and admins"
        string display_name
        string email UK
        int is_admin
        int blocked
        int removed
        int can_offer
        int can_request
        int can_book
        int session_version
        string password_hash
        string phone
        string city
        string totp
        string setup_key
        string backup
        int last_step
        int failures
        int retry_at
    }
    Items {
        int item_id PK
        string name
        string category
        string unit
    }
    Posts {
        int post_id PK
        int organization_id FK
        int item_id FK "Goods posts only"
        string post_type
        string title
        string status
        int target_quantity
        datetime drive_at
        string venue
        int booking_limit
        int confirmed_donation_count
    }
    Responses {
        int response_id PK
        int post_id FK
        int user_id FK
        string status
        int offered_quantity
        int received_quantity
        datetime received_at
        datetime attended_at
        string phone
        string location
        string coordinates
        datetime created
        datetime scheduled
    }
    Kits {
        int kit_id PK
        int organization_id FK
        string name
        boolean active
    }
    KitRequirements {
        int kit_id PK, FK
        int item_id PK, FK
        int quantity_per_kit
    }
    HelpRequests {
        int request_id PK
        int user_id FK
        int kit_id FK
        int quantity
        string status
        datetime requested_at
        datetime fulfilled_at
        string phone
        string location
        string coordinates
        datetime approved_at
        datetime dispatched
        datetime declined_at
    }
```

## What each table stores

| Table | One row represents | Relationship Maram can explain |
| --- | --- | --- |
| **Organizations** | A charity or hospital | One organization can have many staff and posts. A charity can also define several kits. |
| **Users** | A person with an account | A community member has no organization. A staff user belongs to one organization. A member can send many responses and help requests. |
| **Items** | One kind of supply, such as a pencil case | A goods post asks for one item. The same item can appear in several posts and kits. |
| **Posts** | One public goods appeal or blood drive | Each post belongs to one organization and can receive many responses. A drive records its date, venue and booking limit. |
| **Responses** | One goods offer or one drive booking | Each response points to one person and one post. A person can make a fresh goods offer after an earlier offer closes. |
| **Kits** | One version of a kit, such as a school kit | Each kit belongs to one charity. Many people can request the same kit. |
| **KitRequirements** | One item and its quantity in one kit | The pair of kit ID and item ID is the primary key. This table lets one kit contain many items and one item belong to many kits. |
| **HelpRequests** | One private request for a quantity of a kit | Each request belongs to one person and points to one kit. Follow the kit to find the charity that can review it. |

## Rules to explain during the demo

1. **Goods.** A charity publishes an appeal for one item and a positive target. A member offers a positive quantity. Staff record the amount received, up to the offered quantity, and close that offer once. If Sami brings 15 of 25 pencil cases, stock gains 15 and the appeal still needs 10. A new offer can cover the balance.
2. **Blood drives.** A hospital sets a date, venue and booking limit. One member gets one booking row per drive. Cancelling frees the place. Rebooking can reactivate the same row if places remain. The hospital marks attendance separately and enters the confirmed donation count when available.
3. **Private help.** Noor submits a pending request for a kit. Her charity can approve or decline it. At handover, staff check available stock and mark it fulfilled in the same transaction. Only Noor and staff from the kit’s charity can view her request. Approval alone leaves stock available.
4. **Kit contents.** Each published kit needs at least one item. Once someone requests it, keep its requirements fixed. Create a new kit ID for a revised recipe and retire the old kit from new requests. Existing requests keep their original quantities and contents.

The public appeal counts receipts against that post. The stock report totals all received goods for the charity and subtracts the supplies in fulfilled requests. Those two calculations let a completed appeal stay closed while stock falls as kits go out.

## Maram’s one-minute walkthrough

> “I’ll start with Noor. Her help request links her account to the school kit she chose. The kit belongs to one charity, so the system knows which staff can review it. KitRequirements tells us what goes inside. It links each kit to its items and stores the quantity of each.
>
> “Sami sees the charity’s public appeal for 25 pencil cases. He offers 25 and delivers 15. Staff record 15 and close his offer. The appeal still shows 10 needed, and the charity can now prepare 60 kits. When staff hand a kit to Noor, her request becomes fulfilled and the stock report counts those items as used.
>
> “The hospital uses the same public board for a blood drive. A response to that post takes one place. The hospital records attendance and the confirmed donation total separately.”

## Questions to practice

- **Why keep quantity in KitRequirements?** A school kit might use five notebooks while another kit uses two. The quantity belongs to the pairing.
- **How do you find who can review Noor’s request?** Follow HelpRequests to Kits, then to Organizations. Compare that organization with the staff user’s organization.
- **Why store what Sami offered and what arrived?** Staff need both numbers to show what was promised and how much actually went into stock.

This is the first logical design. Field types are generic until the course database is confirmed. The ERD shows how records connect. Staff access, one-time confirmations and the final available place also need rules in the app and database.

## How access works

The app adds access fields through accounts.upgrade when opening the database. An administrator has is_admin set to 1. Otherwise an organization link gives the user that organization's staff role. Members have no organization and use three permission flags. When an administrator changes an account, session_version increases. On the next request the app rejects an older session. Removing an account clears its personal details and keeps its ID so the stock history still works.

Notifications belong to one recipient each. REQ points to a help request. DON and DRV point to responses. Each person has a separate read flag.
