-- An appeal tracks deliveries made against that particular post.
CREATE VIEW appeal_balance AS
SELECT p.id AS post_id,
       MAX(0, p.target_quantity - COALESCE(SUM(r.received_quantity), 0)) AS still_needed
FROM posts p
LEFT JOIN responses r ON r.post_id = p.id AND r.status = 'received'
WHERE p.kind = 'goods'
GROUP BY p.id;

-- Treat deliveries as stock added and fulfilled requests as stock used.
CREATE VIEW item_stock AS
SELECT organization_id, item_id, SUM(quantity_change) AS available
FROM (
    SELECT p.organization_id, p.item_id, r.received_quantity AS quantity_change
    FROM responses r
    JOIN posts p ON p.id = r.post_id
    WHERE p.kind = 'goods' AND r.status = 'received'
    UNION ALL
    SELECT k.organization_id, kr.item_id, -h.quantity * kr.quantity_per_kit
    FROM help_requests h
    JOIN kits k ON k.id = h.kit_id
    JOIN kit_requirements kr ON kr.kit_id = k.id
    WHERE h.status = 'fulfilled'
) AS movements
GROUP BY organization_id, item_id;

CREATE VIEW kit_capacity AS
SELECT k.id AS kit_id,
       COALESCE(MIN(COALESCE(s.available, 0) / kr.quantity_per_kit), 0) AS kits_available
FROM kits k
LEFT JOIN kit_requirements kr ON kr.kit_id = k.id
LEFT JOIN item_stock s ON s.item_id = kr.item_id AND s.organization_id = k.organization_id
GROUP BY k.id;

CREATE VIEW drive_places AS
SELECT p.id AS post_id,
       p.booking_limit - COUNT(r.id) AS places_left,
       COUNT(r.attended_at) AS attended,
       p.confirmed_donation_count
FROM posts p
LEFT JOIN responses r ON r.post_id = p.id AND r.status = 'booked'
WHERE p.kind = 'blood_drive'
GROUP BY p.id;
