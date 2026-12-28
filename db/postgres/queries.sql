-- Demo SQL Query: List tomorrow's final schedule grouped/ordered by technician
SELECT
    t.technician_id,
    t.name AS technician_name,
    fs.visit_date,
    fs.time_slot,
    c.name AS customer_name,
    c.phone AS customer_phone,
    COALESCE(v.appliance_type, wl.appliance_type) AS appliance,
    COALESCE(v.address_landmark, wl.address_landmark) AS landmark,
    fs.source,
    fs.decision_reason
FROM final_schedule fs
JOIN technicians t ON fs.technician_id = t.technician_id
JOIN customers c ON fs.customer_id = c.customer_id
LEFT JOIN visits v ON fs.visit_id = v.visit_id
LEFT JOIN waiting_list wl ON fs.wait_id = wl.wait_id
WHERE fs.visit_date = '2026-12-29'
ORDER BY t.technician_id, fs.time_slot;
