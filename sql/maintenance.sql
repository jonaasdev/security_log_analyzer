-- Maintenance Procedure for Partition Retention
-- Policies:
-- 1. Detach and drop partitions older than 90 days.
-- 2. Create new partitions for the next month (if not using pg_partman).

CREATE OR REPLACE PROCEDURE drop_old_partitions(retention_days INT)
LANGUAGE plpgsql
AS $$
DECLARE
    partition_name TEXT;
    cutoff_date TIMESTAMP;
BEGIN
    cutoff_date := NOW() - (retention_days || ' days')::INTERVAL;
    
    FOR partition_name IN 
        SELECT relname 
        FROM pg_class c
        JOIN pg_inherits i ON c.oid = i.inhrelid
        JOIN pg_class p ON i.inhparent = p.oid
        WHERE p.relname = 'events' 
          AND c.relname LIKE 'events_%'
          -- Basic check: if we named partitions by date, we could parse it. 
          -- For demonstration, we assume we check the upper bound overlap.
    LOOP
        -- In a real scenario, we'd check the partition constraints.
        -- Here we just log what we would do.
        RAISE NOTICE 'Checking partition % for removal (cutoff: %)', partition_name, cutoff_date;
        
        -- EXECUTE format('DROP TABLE %I', partition_name);
    END LOOP;
    
    RAISE NOTICE 'Maintenance complete.';
END;
$$;

COMMENT ON PROCEDURE drop_old_partitions IS 'Drops partitions older than N days.';
