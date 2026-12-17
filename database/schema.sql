PRAGMA foreign_keys = ON;

CREATE TABLE organizations (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    kind TEXT NOT NULL CHECK (kind IN ('charity', 'hospital'))
) STRICT;

CREATE TABLE users (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    organization_id INTEGER REFERENCES organizations(id)
) STRICT;

CREATE TABLE items (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    unit TEXT NOT NULL
) STRICT;

CREATE TABLE posts (
    id INTEGER PRIMARY KEY,
    organization_id INTEGER NOT NULL REFERENCES organizations(id),
    title TEXT NOT NULL,
    kind TEXT NOT NULL CHECK (kind IN ('goods', 'blood_drive')),
    item_id INTEGER REFERENCES items(id),
    target_quantity INTEGER,
    booking_limit INTEGER,
    drive_at TEXT,
    venue TEXT,
    confirmed_donation_count INTEGER CHECK (confirmed_donation_count >= 0),
    closed INTEGER NOT NULL DEFAULT 0 CHECK (closed IN (0, 1)),
    CHECK (
        (kind = 'goods' AND item_id IS NOT NULL
         AND target_quantity IS NOT NULL AND target_quantity > 0
         AND booking_limit IS NULL AND drive_at IS NULL AND venue IS NULL
         AND confirmed_donation_count IS NULL)
        OR
        (kind = 'blood_drive' AND item_id IS NULL AND target_quantity IS NULL
         AND booking_limit IS NOT NULL AND booking_limit > 0
         AND drive_at IS NOT NULL AND venue IS NOT NULL)
    )
) STRICT;

CREATE TABLE responses (
    id INTEGER PRIMARY KEY,
    post_id INTEGER NOT NULL REFERENCES posts(id),
    user_id INTEGER NOT NULL REFERENCES users(id),
    status TEXT NOT NULL CHECK (status IN ('offered', 'received', 'booked', 'cancelled')),
    offered_quantity INTEGER,
    received_quantity INTEGER,
    received_at TEXT,
    attended_at TEXT,
    CHECK (
        (status = 'offered' AND offered_quantity IS NOT NULL AND offered_quantity > 0
         AND received_quantity IS NULL AND received_at IS NULL AND attended_at IS NULL)
        OR
        (status = 'received' AND offered_quantity IS NOT NULL AND offered_quantity > 0
         AND received_quantity IS NOT NULL AND received_quantity BETWEEN 1 AND offered_quantity
         AND received_at IS NOT NULL AND attended_at IS NULL)
        OR
        (status IN ('booked', 'cancelled') AND offered_quantity IS NULL
         AND received_quantity IS NULL AND received_at IS NULL
         AND (status = 'booked' OR attended_at IS NULL))
    )
) STRICT;

CREATE UNIQUE INDEX one_booking_per_drive
ON responses(post_id, user_id)
WHERE status IN ('booked', 'cancelled');

CREATE TABLE kits (
    id INTEGER PRIMARY KEY,
    organization_id INTEGER NOT NULL REFERENCES organizations(id),
    name TEXT NOT NULL,
    active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1))
) STRICT;

CREATE TABLE kit_requirements (
    kit_id INTEGER NOT NULL REFERENCES kits(id),
    item_id INTEGER NOT NULL REFERENCES items(id),
    quantity_per_kit INTEGER NOT NULL CHECK (quantity_per_kit > 0),
    PRIMARY KEY (kit_id, item_id)
) STRICT;

CREATE TABLE help_requests (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    kit_id INTEGER NOT NULL REFERENCES kits(id),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'approved', 'declined', 'fulfilled')),
    requested_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    fulfilled_at TEXT,
    CHECK ((status = 'fulfilled') = (fulfilled_at IS NOT NULL))
) STRICT;
