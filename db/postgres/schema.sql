-- PostgreSQL Schema for Home Appliance Repair Voice AI Agent
-- Enforces strict relational integrity and prevents double-booking of technician slots.

CREATE TABLE IF NOT EXISTS customers (
    customer_id VARCHAR(20) PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    phone VARCHAR(25) NOT NULL UNIQUE,
    language_pref VARCHAR(10) NOT NULL DEFAULT 'en',
    do_not_call BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS technicians (
    technician_id VARCHAR(20) PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    phone VARCHAR(25) NOT NULL,
    skills TEXT[] NOT NULL DEFAULT '{}'
);

CREATE TABLE IF NOT EXISTS visits (
    visit_id VARCHAR(20) PRIMARY KEY,
    customer_id VARCHAR(20) NOT NULL REFERENCES customers(customer_id),
    appliance_type VARCHAR(80) NOT NULL,
    visit_date DATE NOT NULL,
    booked_slot VARCHAR(20) NOT NULL,
    assigned_technician_id VARCHAR(20) REFERENCES technicians(technician_id),
    address_landmark TEXT,
    appliance_problem TEXT,
    status VARCHAR(30) NOT NULL DEFAULT 'pending_confirmation'
        CHECK (status IN (
            'pending_confirmation', 'confirmed', 'rescheduled',
            'cancelled', 'no_answer', 'wrong_key',
            'human_handoff', 'do_not_call'
        )),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS waiting_list (
    wait_id VARCHAR(20) PRIMARY KEY,
    customer_id VARCHAR(20) NOT NULL REFERENCES customers(customer_id),
    appliance_type VARCHAR(80) NOT NULL,
    preferred_slot VARCHAR(20) NOT NULL,
    address_landmark TEXT,
    priority INT NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'waiting'
        CHECK (status IN ('waiting', 'promoted', 'expired'))
);

CREATE TABLE IF NOT EXISTS call_responses (
    response_id SERIAL PRIMARY KEY,
    visit_id VARCHAR(20) NOT NULL REFERENCES visits(visit_id),
    customer_id VARCHAR(20) NOT NULL REFERENCES customers(customer_id),
    dtmf_key VARCHAR(20) NOT NULL,
    outcome VARCHAR(30) NOT NULL
        CHECK (outcome IN ('confirmed', 'cancelled', 'rescheduled', 'no_answer', 'wrong_key', 'do_not_call')),
    agent_reply TEXT NOT NULL,
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS final_schedule (
    schedule_id SERIAL PRIMARY KEY,
    visit_date DATE NOT NULL,
    time_slot VARCHAR(20) NOT NULL,
    technician_id VARCHAR(20) NOT NULL REFERENCES technicians(technician_id),
    visit_id VARCHAR(20) REFERENCES visits(visit_id),
    wait_id VARCHAR(20) REFERENCES waiting_list(wait_id),
    customer_id VARCHAR(20) NOT NULL REFERENCES customers(customer_id),
    source VARCHAR(20) NOT NULL CHECK (source IN ('booked', 'waitlist_promoted')),
    decision_reason TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    -- CRITICAL: Guarantees the same technician slot cannot be booked twice,
    -- and the same visit cannot be scheduled twice.
    CONSTRAINT uq_technician_date_slot UNIQUE (technician_id, visit_date, time_slot),
    CONSTRAINT uq_final_schedule_visit UNIQUE (visit_id)
);
