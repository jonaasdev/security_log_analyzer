# System Architecture

The Security Log Analyzer follows a standard ETL (Extract, Transform, Load) pattern, designed for modularity and scalability.

## High-Level Overiew

```mermaid
graph LR
    LogSources[Log Sources] --> Generator[Synthetic Generator]
    Generator --> |Raw Logs| Ingestor[Ingestion Service]
    Ingestor --> |Regex Parse| Validator[Validation Logic]
    Validator --> |Batch Insert| DB[(PostgreSQL)]
    DB --> |SQL Analytics| Dashboard[Monitoring & Alerts]
```

## Components

### 1. Ingestion Service (`src/ingest.py`)
*   **Role**: Consumes valid log streams, parses them into structured data, and loads them into the database.
*   **Key Design Decisions**:
    *   **Batching**: Inserts are grouped (default: 100 rows) to reduce database round-trips.
    *   **Regex Parsing**: compiled regular expressions are used for performance.
    *   **Idempotency**: The system is designed to handle potential duplicate log delivery (though strict deduplication logic is a future enhancement).

### 2. Database (`db` container)
*   **Technology**: PostgreSQL 15.
*   **Schema**: Star-schema variant. Central `events` fact table with normalized `users` and `sources` dimensions.
*   **Partitioning**: Time-based partitioning (Range) on `event_time`. This is critical for:
    *   **Performance**: Smaller indexes per partition.
    *   **Retention**: Dropping old partitions is an O(1) operation compared to massive `DELETE` queries.

### 3. Analytics Engine (`sql/analytics.sql`)
*   **Role**: Detects threats using SQL.
*   **Logic**: Complex pattern matching using Window Functions (`COUNT(*) OVER ...`) and CTEs.
