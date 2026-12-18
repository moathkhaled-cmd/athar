INSERT INTO organizations VALUES
    (1, 'Neighborhood Charity', 'charity'),
    (2, 'City Hospital', 'hospital'),
    (3, 'Westside Charity', 'charity');

INSERT INTO users VALUES
    (1, 'Sami', 'sami@example.test', NULL),
    (2, 'Noor', 'noor@example.test', NULL),
    (3, 'Charity coordinator', 'charity@example.test', 1),
    (4, 'Hospital coordinator', 'hospital@example.test', 2),
    (5, 'Westside coordinator', 'westside@example.test', 3);

INSERT INTO items VALUES
    (1, 'School bags', 'School supplies', 'pieces'),
    (2, 'Notebooks', 'School supplies', 'pieces'),
    (3, 'Pens', 'School supplies', 'pieces'),
    (4, 'Pencil cases', 'School supplies', 'pieces'),
    (5, 'Calculators', 'School supplies', 'pieces');

INSERT INTO posts (id, organization_id, title, kind, item_id, target_quantity, closed) VALUES
    (1, 1, 'Opening stock: school bags', 'goods', 1, 100, 1),
    (2, 1, 'Opening stock: notebooks', 'goods', 2, 400, 1),
    (3, 1, 'Opening stock: pens', 'goods', 3, 300, 1),
    (4, 1, 'Opening stock: pencil cases', 'goods', 4, 45, 1),
    (5, 1, 'Opening stock: calculators', 'goods', 5, 70, 1),
    (6, 1, 'Pencil cases for school kits', 'goods', 4, 25, 0);

INSERT INTO responses (post_id, user_id, status, offered_quantity, received_quantity, received_at) VALUES
    (1, 1, 'received', 100, 100, '2026-12-17'),
    (2, 1, 'received', 400, 400, '2026-12-17'),
    (3, 1, 'received', 300, 300, '2026-12-17'),
    (4, 1, 'received', 45, 45, '2026-12-17'),
    (5, 1, 'received', 70, 70, '2026-12-17');

INSERT INTO posts (id, organization_id, title, kind, booking_limit, drive_at, venue)
VALUES (7, 2, 'City Hospital blood drive', 'blood_drive', 20, '2027-01-12 10:00', 'Community Hall');

INSERT INTO kits (id, organization_id, name) VALUES (1, 1, 'School kit');
INSERT INTO kit_requirements VALUES (1, 1, 1), (1, 2, 5), (1, 3, 3), (1, 4, 1), (1, 5, 1);
INSERT INTO help_requests (user_id, kit_id, quantity, status) VALUES (2, 1, 1, 'pending');
-- Additional classroom kits use existing supplies. No receipts are invented.
INSERT INTO kits (id, organization_id, name) VALUES
    (2, 1, 'Writing kit'), (3, 1, 'Exam kit'), (4, 3, 'Notebook kit');
INSERT INTO kit_requirements VALUES
    (2, 2, 2), (2, 3, 3),
    (3, 3, 2), (3, 5, 1),
    (4, 2, 3), (4, 3, 1);
