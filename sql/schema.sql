-- Security Log Analyzer Schema
-- Design choices:
-- 1. TimescaleDB-style partitioning for `events` table to handle high flush rates and efficient time-range queries.
-- 2. Normalized `users` and `sources` tables to reduce storage redundancy for repeated strings.
-- 3. BRIN index on `event_time` for compact indexing of time-ordered data.
-- 4. Partial indexes on `status` to quickly identify failures.

-- Extensions (if needed, e.g., for extensive geo-ip if we were using a plugin, but standard PG for now)
-- CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- 1. Reference Tables
CREATE TABLE IF NOT EXISTS sources (
    id SERIAL PRIMARY KEY,
    service_name VARCHAR(50) NOT NULL UNIQUE, -- e.g., 'sshd', 'nginx'
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(100) NOT NULL UNIQUE,
    is_system_account BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS ip_metadata (
    ip_address INET PRIMARY KEY,
    country_code CHAR(2),
    city VARCHAR(100),
    latitude DECIMAL(9,6),
    longitude DECIMAL(9,6),
    reputation_score INT DEFAULT 0, -- 0-100, higher is worse
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 2. Main Events Table (Partitioned)
CREATE TABLE IF NOT EXISTS events (
    id BIGSERIAL,
    event_time TIMESTAMP WITH TIME ZONE NOT NULL,
    source_id INT NOT NULL REFERENCES sources(id),
    user_id INT REFERENCES users(id), -- Nullable for anonymous access
    ip_address INET,
    event_type VARCHAR(50) NOT NULL, -- 'auth_failed', 'connection_opened', etc.
    status VARCHAR(20) CHECK (status IN ('success', 'failure', 'attempt')),
    details JSONB, -- Flexible payload for extra attributes (user_agent, port, etc.)
    CONSTRAINT pk_events PRIMARY KEY (event_time, id) -- Partitioning key must be part of PK
) PARTITION BY RANGE (event_time);

-- 3. Partitions (Example: Monthly partitions for rolling window)
-- In production, use pg_partman. Here we create a few manually for demonstration.
CREATE TABLE events_2023_01 PARTITION OF events
    FOR VALUES FROM ('2023-01-01') TO ('2023-02-01');
CREATE TABLE events_2023_02 PARTITION OF events
    FOR VALUES FROM ('2023-02-01') TO ('2023-03-01');
-- ... Future partitions would be automated ...
-- Default partition for current/future data until automated creation takes over
CREATE TABLE events_default PARTITION OF events DEFAULT;

-- 4. Indexes
-- BRIN index for time (data is naturally time-ordered)
CREATE INDEX idx_events_time_brin ON events USING BRIN (event_time);

-- B-Tree for high-cardinality interactive columns
CREATE INDEX idx_events_ip ON events(ip_address);
CREATE INDEX idx_events_user ON events(user_id);
CREATE INDEX idx_events_source ON events(source_id);
CREATE INDEX idx_events_type ON events(event_type);

-- Partial index for security analysis (e.g., finding failed logins quickly)
CREATE INDEX idx_events_failures ON events(event_time) WHERE status = 'failure';

-- Gin index for JSONB queries
CREATE INDEX idx_events_details ON events USING GIN (details);

-- Comments for documentation
COMMENT ON TABLE events IS 'Centralized log events table partitioned by time.';
COMMENT ON COLUMN events.details IS 'JSONB field for unstructured data like User-Agent, specific error codes, etc.';
