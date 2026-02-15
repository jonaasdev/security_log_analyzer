import pytest
from datetime import datetime
from src.ingest import parse_ssh_log, parse_nginx_log

def test_parse_ssh_log_success():
    line = "Feb 15 02:42:30 sshd[1234]: Accepted publickey for user from 192.168.1.1 port 5000 ssh2"
    result = parse_ssh_log(line)
    assert result is not None
    assert result['source'] == 'sshd'
    assert result['user'] == 'user'
    assert result['ip_address'] == '192.168.1.1'
    assert result['status'] == 'success'
    assert result['event_type'] == 'ssh_auth'

def test_parse_ssh_log_failure():
    line = "Feb 15 02:45:00 sshd[5678]: Failed password for root from 10.0.0.1 port 2222 ssh2"
    result = parse_ssh_log(line)
    assert result is not None
    assert result['user'] == 'root'
    assert result['status'] == 'failure'

def test_parse_invalid_ssh_log():
    line = "This is not a valid log line"
    assert parse_ssh_log(line) is None

def test_parse_nginx_log_success():
    line = '192.168.1.1 - - [15/Feb/2026:02:42:30 +0000] "GET /index.html HTTP/1.1" 200 1024 "-" "Mozilla/5.0"'
    result = parse_nginx_log(line)
    assert result is not None
    assert result['source'] == 'nginx'
    assert result['ip_address'] == '192.168.1.1'
    assert result['status'] == 'success'
    assert result['details']['method'] == 'GET'
    assert result['details']['status_code'] == 200

def test_parse_nginx_log_error():
    line = '10.0.0.1 - - [15/Feb/2026:02:43:00 +0000] "POST /login HTTP/1.1" 403 512 "-" "HackBot/1.0"'
    result = parse_nginx_log(line)
    assert result is not None
    assert result['status'] == 'failure'
    assert result['details']['status_code'] == 403
