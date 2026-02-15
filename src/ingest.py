import re
import sys
import argparse
import logging
import psycopg2
from psycopg2.extras import execute_batch
from datetime import datetime
import time
from src.utils import setup_logging, get_db_connection_string

logger = setup_logging("log_ingestor")

# Regex Patterns
SSH_PATTERN = re.compile(
    r'(?P<timestamp>^[A-Za-z]{3}\s+\d+\s+\d{2}:\d{2}:\d{2})\s+'
    r'(?P<details>sshd\[\d+\]):\s+'
    r'(?P<status>.*?)\s+for\s+'
    r'(?P<user>.*?)\s+from\s+'
    r'(?P<ip>\d+\.\d+\.\d+\.\d+)'
)

NGINX_PATTERN = re.compile(
    r'(?P<ip>\d+\.\d+\.\d+\.\d+)\s+-\s+-\s+\['
    r'(?P<timestamp>.*?)\]\s+"'
    r'(?P<method>\w+)\s+(?P<uri>.*?)\s+HTTP/1.1"\s+'
    r'(?P<status_code>\d+)\s+(?P<size>\d+)\s+"-"\s+"'
    r'(?P<user_agent>.*?)"'
)

BATCH_SIZE = 100

def parse_ssh_log(line):
    match = SSH_PATTERN.search(line)
    if not match:
        return None
    
    data = match.groupdict()
    # Parse timestamp - assume current year as auth.log doesn't have year
    now = datetime.now()
    try:
        ts = datetime.strptime(data['timestamp'], '%b %d %H:%M:%S')
        ts = ts.replace(year=now.year)
    except ValueError:
        return None
        
    status_map = {
        'Accepted publickey': 'success',
        'Failed password': 'failure',
        'Invalid user': 'failure'
    }
    
    return {
        'event_time': ts,
        'source': 'sshd',
        'user': data['user'],
        'ip_address': data['ip'],
        'event_type': 'ssh_auth',
        'status': status_map.get(data['status'], 'attempt'),
        'details': {'raw_status': data['status']}
    }

def parse_nginx_log(line):
    match = NGINX_PATTERN.search(line)
    if not match:
        return None
    
    data = match.groupdict()
    # 15/Feb/2026:02:42:30 +0000
    try:
        ts = datetime.strptime(data['timestamp'].split(' ')[0], '%d/%b/%Y:%H:%M:%S')
    except ValueError:
        return None
        
    status_code = int(data['status_code'])
    status = 'success' if status_code < 400 else 'failure'
    
    return {
        'event_time': ts,
        'source': 'nginx',
        'user': None, # Anonymous web traffic
        'ip_address': data['ip'],
        'event_type': 'http_request',
        'status': status,
        'details': {
            'method': data['method'],
            'uri': data['uri'],
            'status_code': status_code,
            'user_agent': data['user_agent']
        }
    }

def get_or_create_source(conn, service_name):
    with conn.cursor() as cur:
        cur.execute("SELECT id FROM sources WHERE service_name = %s", (service_name,))
        res = cur.fetchone()
        if res:
            return res[0]
        cur.execute("INSERT INTO sources (service_name) VALUES (%s) RETURNING id", (service_name,))
        return cur.fetchone()[0]

def get_or_create_user(conn, username):
    if not username:
        return None
    with conn.cursor() as cur:
        cur.execute("SELECT id FROM users WHERE username = %s", (username,))
        res = cur.fetchone()
        if res:
            return res[0]
        cur.execute("INSERT INTO users (username) VALUES (%s) RETURNING id", (username,))
        return cur.fetchone()[0]

def process_batch(conn, batch):
    if not batch:
        return

    # Cache lookups could be optimized, but strict correctness first
    try:
        events_data = []
        for item in batch:
            source_id = get_or_create_source(conn, item['source'])
            user_id = get_or_create_user(conn, item['user'])
            
            events_data.append((
                item['event_time'],
                source_id,
                user_id,
                item['ip_address'],
                item['event_type'],
                item['status'],
                psycopg2.extras.Json(item['details'])
            ))

        sql = """
            INSERT INTO events (event_time, source_id, user_id, ip_address, event_type, status, details)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """
        with conn.cursor() as cur:
            execute_batch(cur, sql, events_data)
        conn.commit()
        logger.info(f"Ingested batch of {len(batch)} events")
    except Exception as e:
        conn.rollback()
        logger.error(f"Failed to ingest batch: {e}")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--input', default='stdin', help="Input source ('stdin' or filename)")
    args = parser.parse_args()
    
    conn_str = get_db_connection_string()
    try:
        conn = psycopg2.connect(conn_str)
    except Exception as e:
        logger.fatal(f"Could not connect to database: {e}")
        sys.exit(1)

    input_stream = sys.stdin if args.input == 'stdin' else open(args.input, 'r')
    
    batch = []
    
    try:
        for line in input_stream:
            line = line.strip()
            if not line:
                continue
                
            parsed = parse_ssh_log(line) or parse_nginx_log(line)
            
            if parsed:
                batch.append(parsed)
            else:
                logger.debug(f"Failed to parse line: {line[:50]}...")
                
            if len(batch) >= BATCH_SIZE:
                process_batch(conn, batch)
                batch = []
        
        # Flush remaining
        if batch:
            process_batch(conn, batch)
            
    except KeyboardInterrupt:
        logger.info("Stopping...")
    finally:
        conn.close()
        if args.input != 'stdin':
            input_stream.close()

if __name__ == "__main__":
    main()
