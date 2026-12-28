-- Seed data: 3 technicians, 10 booked visits for tomorrow, 4 waiting list customers
INSERT INTO technicians (technician_id, name, phone, skills) VALUES
('TECH-01', 'Rajesh Kumar', '+91-9810000101', ARRAY['AC', 'Refrigerator', 'Washing Machine']),
('TECH-02', 'Amit Verma', '+91-9810000102', ARRAY['Microwave', 'Washing Machine', 'Geyser']),
('TECH-03', 'Suresh Patel', '+91-9810000103', ARRAY['AC', 'Refrigerator', 'RO Purifier'])
ON CONFLICT DO NOTHING;

INSERT INTO customers (customer_id, name, phone, language_pref) VALUES
('CUST-01', 'Rohan Sharma', '+91-9811111001', 'en'),
('CUST-02', 'Sunita Devi', '+91-9811111002', 'hi'),
('CUST-03', 'Ananya Iyer', '+91-9811111003', 'en'),
('CUST-04', 'Manoj Tiwari', '+91-9811111004', 'hi'),
('CUST-05', 'Kavita Joshi', '+91-9811111005', 'en'),
('CUST-06', 'Deepak Malhotra', '+91-9811111006', 'en'),
('CUST-07', 'Pooja Kulkarni', '+91-9811111007', 'en'),
('CUST-08', 'Ramesh Yadav', '+91-9811111008', 'hi'),
('CUST-09', 'Meera Nair', '+91-9811111009', 'en'),
('CUST-10', 'Farhan Khan', '+91-9811111010', 'hi'),
('CUST-11', 'Priya Nair', '+91-9822222001', 'en'),
('CUST-12', 'Vikram Singh', '+91-9822222002', 'en'),
('CUST-13', 'Neha Gupta', '+91-9822222003', 'hi'),
('CUST-14', 'Arjun Mehta', '+91-9822222004', 'en')
ON CONFLICT DO NOTHING;

INSERT INTO visits (visit_id, customer_id, appliance_type, visit_date, booked_slot, assigned_technician_id, address_landmark) VALUES
('VIS-101', 'CUST-01', 'AC', '2026-12-29', '09:00-11:00', 'TECH-01', 'Near Metro Gate 2, Indiranagar'),
('VIS-102', 'CUST-02', 'Washing Machine', '2026-12-29', '09:00-11:00', 'TECH-02', 'Opposite Hanuman Mandir, Laxmi Nagar'),
('VIS-103', 'CUST-03', 'Refrigerator', '2026-12-29', '11:00-13:00', 'TECH-01', 'Behind Reliance Fresh, Koramangala'),
('VIS-104', 'CUST-04', 'Microwave', '2026-12-29', '11:00-13:00', 'TECH-02', 'Near SBI ATM, Sector 18'),
('VIS-105', 'CUST-05', 'AC', '2026-12-29', '11:00-13:00', 'TECH-03', 'Next to Apollo Pharmacy, HSR Layout'),
('VIS-106', 'CUST-06', 'Washing Machine', '2026-12-29', '14:00-16:00', 'TECH-01', 'Near Central Park, Rajouri Garden'),
('VIS-107', 'CUST-07', 'Geyser', '2026-12-29', '14:00-16:00', 'TECH-02', 'Opposite City Mall, Kothrud'),
('VIS-108', 'CUST-08', 'RO Purifier', '2026-12-29', '16:00-18:00', 'TECH-03', 'Near Water Tank, Gomti Nagar'),
('VIS-109', 'CUST-09', 'Refrigerator', '2026-12-29', '16:00-18:00', 'TECH-01', 'Beside St. Mary School, Bandra'),
('VIS-110', 'CUST-10', 'Microwave', '2026-12-29', '16:00-18:00', 'TECH-02', 'Near Jama Masjid Road, Old City')
ON CONFLICT DO NOTHING;

INSERT INTO waiting_list (wait_id, customer_id, appliance_type, preferred_slot, address_landmark, priority) VALUES
('WL-01', 'CUST-11', 'AC', '09:00-11:00', 'Near Lotus Temple Gate, Kalkaji', 1),
('WL-02', 'CUST-12', 'Washing Machine', '11:00-13:00', 'Opposite DLF Phase 3 Metro', 2),
('WL-03', 'CUST-13', 'Refrigerator', '14:00-16:00', 'Near Post Office, Malviya Nagar', 3),
('WL-04', 'CUST-14', 'Geyser', '16:00-18:00', 'Behind Green Park Market', 4)
ON CONFLICT DO NOTHING;
