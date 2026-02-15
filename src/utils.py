import logging
import logging.config
import os
import sys
import yaml

def setup_logging(name: str = "security_log_analyzer") -> logging.Logger:
    """Configures structured logging for the application."""
    config_path = os.path.join(os.path.dirname(__file__), '../config/logging.yaml')
    if os.path.exists(config_path):
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f.read())
            logging.config.dictConfig(config)
    else:
        # Fallback
        logging.basicConfig(level=logging.INFO)

    return logging.getLogger(name)

def get_db_connection_string() -> str:
    """Constructs DB connection string from environment variables."""
    user = os.getenv("DB_USER", "sec_analyzer")
    password = os.getenv("DB_PASSWORD", "secure_password_123")
    host = os.getenv("DB_HOST", "localhost")
    port = os.getenv("DB_PORT", "5432")
    dbname = os.getenv("DB_NAME", "security_logs")
    
    return f"postgresql://{user}:{password}@{host}:{port}/{dbname}"
