# Database Schema Documentation

## Database: `security_logs`

### Overview
This PostgreSQL database is optimized for append-heavy write patterns (typical of logging systems) and analytical reads over large time ranges.

### Tables

#### 1. `events` (Partitioned)
The core table storing all security events.
*   **Columns**:
    *   `id` (BIGSERIAL): Unique identifier.
    *   `event_time` (TIMESTAMP WITH TZ): When the event occurred. **Partition Key**.
    *   `source_id` (INT): Foreign key to `sources`.
    *   `user_id` (INT): Foreign key to `users`.
    *   `status` (VARCHAR): 'success', 'failure', 'attempt'.
    *   `details` (JSONB): Flexible metadata (e.g., User-Agent, specific error codes).

*   **Indexes**:
    *   `BRIN(event_time)`: Block Range Index for efficient time-range filtering.
    *   `btree(ip_address)`: For IP-based queries.
    *   `gin(details)`: For JSONB attribute search.
    *   `btree(status)` WHERE `status='failure'`: Partial index to speed up failure analysis.

#### 2. `users` (Normalized)
Stores unique usernames.
*   `username` (UNIQUE).
*   `is_system_account` (BOOLEAN).

#### 3. `sources` (Normalized)
Stores log sources (services).
*   `service_name` (UNIQUE).

### Partitioning Strategy
*   **Type**: RANGE Partitioning on `event_time`.
*   **Granularity**: Monthly (e.g., `events_2023_01`).
*   **Maintenance**:
    *   New partitions should be created proactively.
    *   Old partitions can be dropped via `DROP TABLE` for O(1) data deletion (Retention Policy).
