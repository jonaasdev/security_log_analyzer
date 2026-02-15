-- Security Analytics Queries

-- 1. Brute-force Detection
-- Identify IPs with > 5 failures in a 5-minute window
WITH failure_counts AS (
    SELECT 
        ip_address, 
        event_time,
        COUNT(*) OVER (
            PARTITION BY ip_address 
            ORDER BY event_time 
            RANGE BETWEEN INTERVAL '5 minutes' PRECEDING AND CURRENT ROW
        ) as failures_last_5m
    FROM events 
    WHERE status = 'failure' AND event_type = 'ssh_auth'
)
SELECT DISTINCT ip_address, failures_last_5m as max_failures 
FROM failure_counts 
WHERE failures_last_5m > 5
ORDER BY max_failures DESC;

-- 2. Credential Stuffing Indicators
-- Same username attempted from > 3 distinct IPs in 1 hour
SELECT 
    u.username,
    COUNT(DISTINCT e.ip_address) as distinct_ips
FROM events e
JOIN users u ON e.user_id = u.id
WHERE e.status = 'failure' 
  AND e.event_time > NOW() - INTERVAL '1 hour'
GROUP BY u.username
HAVING COUNT(DISTINCT e.ip_address) > 3;

-- 3. Top Attackers (by total failures today)
SELECT 
    ip_address, 
    COUNT(*) as total_failures
FROM events
WHERE status = 'failure' 
  AND event_time >= NOW()::DATE
GROUP BY ip_address
ORDER BY total_failures DESC
LIMIT 10;

-- 4. Success After Many Failures (Potential Breach)
-- Find users who had > 3 failures followed by a success within 10 minutes
WITH consecutive_failures AS (
    SELECT 
        user_id,
        event_time,
        status,
        LAG(status, 1) OVER (PARTITION BY user_id ORDER BY event_time) as prev1,
        LAG(status, 2) OVER (PARTITION BY user_id ORDER BY event_time) as prev2,
        LAG(status, 3) OVER (PARTITION BY user_id ORDER BY event_time) as prev3
    FROM events
    WHERE user_id IS NOT NULL
)
SELECT 
    u.username, 
    cf.event_time as breach_time
FROM consecutive_failures cf
JOIN users u ON cf.user_id = u.id
WHERE status = 'success' 
  AND prev1 = 'failure' 
  AND prev2 = 'failure' 
  AND prev3 = 'failure';

-- 5. Attack Trend (Failures per hour)
SELECT 
    DATE_TRUNC('hour', event_time) as hour_bucket,
    COUNT(*) as failed_attempts
FROM events 
WHERE status = 'failure'
GROUP BY 1
ORDER BY 1 DESC;

-- 6. Performance Analysis
-- Check the plan for a time-range query (should use BRIN or partition pruning)
EXPLAIN (ANALYZE, BUFFERS)
SELECT * FROM events 
WHERE event_time BETWEEN NOW() - INTERVAL '1 hour' AND NOW();
