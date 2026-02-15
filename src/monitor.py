import time
import psycopg2
from src.utils import get_db_connection_string, setup_logging

logger = setup_logging("monitor")

def get_metrics(conn):
    with conn.cursor() as cur:
        # Ingestion rate (events last 1 min)
        cur.execute("SELECT COUNT(*) FROM events WHERE event_time > NOW() - INTERVAL '1 minute'")
        events_1m = cur.fetchone()[0]
        
        # Failure rate
        cur.execute("SELECT COUNT(*) FROM events WHERE status = 'failure' AND event_time > NOW() - INTERVAL '1 minute'")
        failures_1m = cur.fetchone()[0]
        
        # Total events
        cur.execute("SELECT reltuples::bigint AS estimate FROM pg_class WHERE relname='events'")
        total_events_est = cur.fetchone()[0]
        
        return {
            'events_last_1m': events_1m,
            'failures_last_1m': failures_1m,
            'total_events_est': total_events_est
        }

def main():
    conn_str = get_db_connection_string()
    try:
        conn = psycopg2.connect(conn_str)
        conn.autocommit = True
    except Exception as e:
        logger.fatal(f"DB connection failed: {e}")
        return

    logger.info("Starting security monitor...")
    try:
        while True:
            metrics = get_metrics(conn)
            print(f"--- Metrics ---")
            print(f"Events (1m): {metrics['events_last_1m']}")
            print(f"Failures (1m): {metrics['failures_last_1m']}")
            print(f"Total (est): {metrics['total_events_est']}")
            print("---------------")
            time.sleep(5)
    except KeyboardInterrupt:
        logger.info("Stopping monitor")
    finally:
        conn.close()

if __name__ == "__main__":
    main()
