"""
Configuration management for the sales data integration system.
Loads settings from environment variables with sensible defaults.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file if it exists
load_dotenv()

# Base directories
BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = BASE_DIR / "data"
DB_DIR = DATA_DIR / "db"
UPLOADS_DIR = DATA_DIR / "uploads"
PROCESSED_DIR = DATA_DIR / "processed"
TEST_DIR = DATA_DIR / "test"
LOGS_DIR = BASE_DIR / "logs"

# Database settings
DB_NAME = os.getenv("DB_NAME", "sales.db")
DB_PATH = DB_DIR / DB_NAME

# SQLite optimization settings
SQLITE_PRAGMAS = {
    "journal_mode": "WAL",
    "synchronous": "NORMAL",
    "cache_size": -64000,  # 64MB cache
    "temp_store": "MEMORY",
    "mmap_size": 30000000000,  # 30GB memory-mapped I/O
}

# Processing settings
BATCH_SIZE = int(os.getenv("BATCH_SIZE", "1000"))  # Records per commit
MAX_ERROR_RATE = float(os.getenv("MAX_ERROR_RATE", "0.5"))  # 50% max errors per file
SLA_COMPLETE_TIME = os.getenv("SLA_COMPLETE_TIME", "14:00")  # 2:00 PM
SLA_WARNING_TIME = os.getenv("SLA_WARNING_TIME", "13:00")  # 1:00 PM

# Validation settings
THRESHOLD_MULTIPLIER = float(os.getenv("THRESHOLD_MULTIPLIER", "1.5"))
RECONCILIATION_TOLERANCE_PCT = float(os.getenv("RECONCILIATION_TOLERANCE_PCT", "2.0"))
LATE_FILE_DAYS = int(os.getenv("LATE_FILE_DAYS", "7"))
VERY_LATE_FILE_DAYS = int(os.getenv("VERY_LATE_FILE_DAYS", "30"))
HIGH_ERROR_RATE_PCT = float(os.getenv("HIGH_ERROR_RATE_PCT", "5.0"))
CRITICAL_ERROR_RATE_PCT = float(os.getenv("CRITICAL_ERROR_RATE_PCT", "20.0"))

# Date range validation
MIN_VALID_DATE = os.getenv("MIN_VALID_DATE", "2024-01-01")

# Google Drive settings
GOOGLE_DRIVE_ENABLED = os.getenv("GOOGLE_DRIVE_ENABLED", "true").lower() == "true"
GOOGLE_DRIVE_FOLDER_ID = os.getenv("GOOGLE_DRIVE_FOLDER_ID", "")
GOOGLE_CREDENTIALS_PATH = os.getenv("GOOGLE_CREDENTIALS_PATH", "credentials.json")
GOOGLE_TOKEN_PATH = os.getenv("GOOGLE_TOKEN_PATH", "token.json")

# Email/SMTP settings
EMAIL_ENABLED = os.getenv("EMAIL_ENABLED", "true").lower() == "true"
SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USERNAME = os.getenv("SMTP_USERNAME", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
SMTP_FROM = os.getenv("SMTP_FROM", "")
ALERT_RECIPIENTS = os.getenv("ALERT_RECIPIENTS", "").split(",")

# Slack settings (optional)
SLACK_ENABLED = os.getenv("SLACK_ENABLED", "false").lower() == "true"
SLACK_WEBHOOK_URL = os.getenv("SLACK_WEBHOOK_URL", "")

# Logging settings
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
LOG_FILE = LOGS_DIR / "sales_pipeline.log"

# Expected platforms
EXPECTED_PLATFORMS = [
    "Square",
    "Otter",
    "AppFront",
    "DoorDash",
    "UberEats",
    "GrubHub",
    "EZCater",
    # "Clover",  # Phasing out - uncomment when active
]

# Data quality score weights
QUALITY_SCORE_WEIGHTS = {
    "location": 0.15,
    "order_id": 0.15,
    "date": 0.15,
    "gross_sales": 0.15,
    "channel": 0.10,
    "tax": 0.10,
    "tips": 0.05,
    "discounts": 0.05,
    "customer_info": 0.05,
    "other": 0.05,
}

def ensure_directories():
    """Ensure all required directories exist."""
    for directory in [DB_DIR, UPLOADS_DIR, PROCESSED_DIR, TEST_DIR, LOGS_DIR]:
        directory.mkdir(parents=True, exist_ok=True)
    
    # Create hierarchical platform/year directories
    try:
        from src.config.platform_directories import ensure_platform_directories
        ensure_platform_directories()
    except ImportError:
        # During initial setup, platform_directories may not exist yet
        pass

# Create directories on import
ensure_directories()
