import argparse
import random
import time
import sys
from datetime import datetime, timedelta
from faker import Faker

fake = Faker()

# Configuration for realistic simulation
USERS = ['root', 'admin', 'user', 'deploy', 'backup', 'test'] + [fake.user_name() for _ in range(5)]
IPS = [fake.ipv4() for _ in range(20)]
USER_AGENTS = [fake.user_agent() for _ in range(10)]
ENDPOINTS = ['/login', '/api/v1/data', '/admin', '/static/style.css', '/images/logo.png', '/health']

def generate_ssh_log(timestamp):
    ip = random.choice(IPS)
    user = random.choice(USERS)
    # Simulate brute force pattern occasionally
    if random.random() < 0.1:
        status = 'Failed password'
        # Repeat same IP for brute force effect
    else:
        status = random.choice(['Accepted publickey', 'Failed password', 'Invalid user'])
    
    pid = random.randint(1000, 9999)
    return f"{timestamp.strftime('%b %d %H:%M:%S')} sshd[{pid}]: {status} for {user} from {ip} port {random.randint(1024, 65535)} ssh2"

def generate_nginx_log(timestamp):
    ip = random.choice(IPS)
    method = random.choice(['GET', 'POST', 'PUT'])
    endpoint = random.choice(ENDPOINTS)
    status_code = random.choice([200, 201, 301, 401, 403, 404, 500])
    size = random.randint(100, 5000)
    user_agent = random.choice(USER_AGENTS)
    
    # Nginx default format: $remote_addr - $remote_user [$time_local] "$request" $status $body_bytes_sent "$http_referer" "$http_user_agent"
    time_local = timestamp.strftime('%d/%b/%Y:%H:%M:%S +0000')
    return f'{ip} - - [{time_local}] "{method} {endpoint} HTTP/1.1" {status_code} {size} "-" "{user_agent}"'

def main():
    parser = argparse.ArgumentParser(description="Generate synthetic security logs")
    parser.add_argument('--type', choices=['ssh', 'nginx'], default='ssh', help="Log type to generate")
    parser.add_argument('--count', type=int, default=10, help="Number of logs to generate")
    parser.add_argument('--rate', type=float, default=1.0, help="Logs per second")
    parser.add_argument('--output', type=str, default='stdout', help="Output file path or 'stdout'")
    
    args = parser.parse_args()
    
    output_stream = sys.stdout if args.output == 'stdout' else open(args.output, 'a')
    
    try:
        for _ in range(args.count):
            now = datetime.now()
            if args.type == 'ssh':
                log_line = generate_ssh_log(now)
            else:
                log_line = generate_nginx_log(now)
            
            output_stream.write(log_line + '\n')
            output_stream.flush()
            
            if args.rate > 0:
                time.sleep(1.0 / args.rate)
                
    except KeyboardInterrupt:
        pass
    finally:
        if args.output != 'stdout':
            output_stream.close()

if __name__ == "__main__":
    main()
