# Security Log Analyzer

A production-inspired security analytics platform designed to ingest, parse, and analyze log data for threat detection. This project simulates a small-scale SIEM (Security Information and Event Management) pipeline using PostgreSQL, Python, and Docker.

## Problem Statement

Security teams need to detect threats like brute-force attacks and impossible travel in near real-time. This system provides a modular pipeline to:
1.  Ingest raw logs (SSH, Nginx) from various sources.
2.  Normalize and store structured data in a partitioned database.
3.  Execute advanced SQL analytics to identify anomalies.

## Architecture

The system is containerized with Docker Compose:

*   **Ingestion Service**: A Python ETL pipeline that validates, parses (Regex), and batch-inserts logs into PostgreSQL.
*   **Database**: PostgreSQL 15 with time-based partitioning and BRIN indexes for high write throughput and efficient time-range queries.
*   **Analytics**: SQL procedures for detecting patterns like credential stuffing and top attackers.

> [!NOTE]
> For more details, see [Architecture](docs/architecture.md) and [Schema Design](docs/schema.md).

### Schema Rationale

*   **Partitioning**: The `events` table is partitioned by month. This allows for efficient data retention (dropping old partitions) without expensive `DELETE` operations.
*   **Normalization**: `users` and `sources` are normalized to reduce storage overhead for repetitive string data.
*   **Indexing**: 
    *   `BRIN` index on `event_time` for compact storage on time-ordered data.
    *   Partial indexes on `status='failure'` to speed up threat detection queries.

## Performance Considerations

*   **Batch Inserts**: The ingestor commits data in batches (default: 100) to minimize transaction overhead.
*   **Partition Pruning**: Queries filtering by time range (e.g., "last hour") only scan relevant partitions.
*   **Efficient Indexing**: BRIN indexes are significantly smaller than B-Trees, suitable for large historical logs.

## Getting Started

### Prerequisites
*   Docker & Docker Compose
*   Make (optional, for convenience)

### Running Locally

1.  **Start Services**:
    ```bash
    make up
    ```
    This brings up PostgreSQL and the Python environment.

2.  **Generate & Ingest Logs**:
    To simulate traffic, generate synthetic logs and pipe them to the ingestor:
    ```bash
    # Generate 1000 SSH logs and ingest them
    docker compose exec analyzer sh -c "python -m src.generator --count 1000 | python -m src.ingest"
    ```

3.  **Run Analytics**:
    Execute the pre-defined security analysis queries:
    ```bash
    cat sql/analytics.sql | docker compose exec -T db psql -U sec_analyzer -d security_logs
    ```

4.  **Monitor Metrics**:
    View real-time ingestion stats:
    ```bash
    docker compose exec analyzer python -m src.monitor
    ```

5.  **Run Tests**:
    ```bash
    make test
    ```

## Relevance for DevOps/SecOps

This project demonstrates core competencies:
*   **Infrastructure as Code**: Dockerized environment with healthchecks and networking.
*   **Database Optimization**: Advanced schema design for time-series data.
*   **Automation**: ETL pipelines and Makefile workflows.
*   **Observability**: Structured logging and metrics monitoring.
