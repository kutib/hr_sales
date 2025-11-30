"""
SQLite database schema for the sales data integration system.
Adapts MySQL DDL from PRD to SQLite with appropriate modifications.
"""

import sqlite3
from pathlib import Path
from typing import Optional
import logging

from ..config import settings

logger = logging.getLogger(__name__)

# SQLite schema DDL statements

CREATE_LOCATIONS_TABLE = """
CREATE TABLE IF NOT EXISTS locations (
    location_code TEXT PRIMARY KEY,
    location_name TEXT NOT NULL,
    state TEXT NOT NULL,
    timezone TEXT NOT NULL DEFAULT 'America/Los_Angeles',
    is_active INTEGER NOT NULL DEFAULT 1,
    otter_name TEXT,
    clover_name TEXT,
    square_name TEXT,
    appfront_name TEXT,
    doordash_name TEXT,
    ubereats_name TEXT,
    grubhub_name TEXT,
    ezcater_name TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""

CREATE_PROCESSING_LOG_TABLE = """
CREATE TABLE IF NOT EXISTS processing_log (
    batch_id INTEGER PRIMARY KEY AUTOINCREMENT,
    start_datetime TEXT NOT NULL,
    end_datetime TEXT,
    status TEXT CHECK(status IN ('RUNNING','SUCCESS','PARTIAL','FAILED')) DEFAULT 'RUNNING',
    files_expected INTEGER DEFAULT 0,
    files_processed INTEGER DEFAULT 0,
    files_skipped INTEGER DEFAULT 0,
    records_read INTEGER DEFAULT 0,
    records_inserted_master INTEGER DEFAULT 0,
    records_inserted_recon INTEGER DEFAULT 0,
    records_rejected INTEGER DEFAULT 0,
    records_flagged INTEGER DEFAULT 0,
    error_count INTEGER DEFAULT 0,
    processing_duration_sec INTEGER,
    report_json TEXT
);
"""

CREATE_FILE_PROCESSING_HISTORY_TABLE = """
CREATE TABLE IF NOT EXISTS file_processing_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    filename TEXT NOT NULL,
    file_checksum TEXT NOT NULL,
    file_size_bytes INTEGER,
    upload_datetime TEXT,
    processing_batch_id INTEGER,
    processing_status TEXT CHECK(processing_status IN ('PENDING','PROCESSED','SKIPPED','FAILED')) DEFAULT 'PENDING',
    records_in_file INTEGER,
    records_processed INTEGER,
    records_rejected INTEGER,
    moved_to_processed INTEGER DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (processing_batch_id) REFERENCES processing_log(batch_id)
);
"""

CREATE_FILE_HISTORY_INDEX = """
CREATE UNIQUE INDEX IF NOT EXISTS idx_file_checksum 
ON file_processing_history(filename, file_checksum);
"""

def create_master_sales_table(year: int) -> str:
    """Generate CREATE TABLE statement for master_sales by year"""
    return f"""
CREATE TABLE IF NOT EXISTS master_sales_{year} (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    processing_batch_id INTEGER NOT NULL,
    location_code TEXT NOT NULL,
    location_name TEXT NOT NULL,
    original_location_name TEXT,
    channel TEXT NOT NULL,
    is_direct_channel INTEGER NOT NULL,
    order_id TEXT NOT NULL,
    order_type TEXT,
    sales_date_local TEXT NOT NULL,
    sales_time_local TEXT,
    sales_datetime_utc TEXT NOT NULL,
    gross_sales REAL NOT NULL DEFAULT 0.00,
    self_delivery_charges REAL NOT NULL DEFAULT 0.00,
    adjustments REAL NOT NULL DEFAULT 0.00,
    tax REAL NOT NULL DEFAULT 0.00,
    tax_remitted REAL NOT NULL DEFAULT 0.00,
    tips REAL NOT NULL DEFAULT 0.00,
    discounts REAL NOT NULL DEFAULT 0.00,
    commissions_fees REAL NOT NULL DEFAULT 0.00,
    marketing_fees REAL NOT NULL DEFAULT 0.00,
    delivery_tips_payable REAL NOT NULL DEFAULT 0.00,
    customer_name TEXT,
    customer_phone TEXT,
    customer_email TEXT,
    net_sales REAL NOT NULL DEFAULT 0.00,
    total_collected REAL NOT NULL DEFAULT 0.00,
    validation_flag TEXT,
    data_quality_score REAL NOT NULL DEFAULT 1.00,
    source_row_checksum TEXT NOT NULL,
    import_datetime TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    import_filename TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (processing_batch_id) REFERENCES processing_log(batch_id),
    FOREIGN KEY (location_code) REFERENCES locations(location_code)
);
"""

def create_master_sales_indexes(year: int) -> list:
    """Generate index statements for master_sales table"""
    return [
        f"""CREATE UNIQUE INDEX IF NOT EXISTS idx_master_sales_{year}_channel_order 
        ON master_sales_{year}(channel, order_id);""",
        
        f"""CREATE INDEX IF NOT EXISTS idx_master_sales_{year}_location_date 
        ON master_sales_{year}(location_code, sales_date_local);""",
        
        f"""CREATE INDEX IF NOT EXISTS idx_master_sales_{year}_batch 
        ON master_sales_{year}(processing_batch_id);""",
        
        f"""CREATE INDEX IF NOT EXISTS idx_master_sales_{year}_validation 
        ON master_sales_{year}(validation_flag);""",
        
        f"""CREATE INDEX IF NOT EXISTS idx_master_sales_{year}_checksum 
        ON master_sales_{year}(source_row_checksum);""",
        
        f"""CREATE INDEX IF NOT EXISTS idx_master_sales_{year}_datetime 
        ON master_sales_{year}(sales_datetime_utc);""",
    ]

def create_master_sales_trigger(year: int) -> str:
    """Generate updated_at trigger for master_sales table"""
    return f"""
CREATE TRIGGER IF NOT EXISTS update_master_sales_{year}_timestamp 
AFTER UPDATE ON master_sales_{year}
FOR EACH ROW
BEGIN
    UPDATE master_sales_{year} 
    SET updated_at = CURRENT_TIMESTAMP 
    WHERE id = NEW.id;
END;
"""

def create_otter_reconciliation_table(year: int) -> str:
    """Generate CREATE TABLE statement for otter_reconciliation (same structure as master_sales)"""
    table_sql = create_master_sales_table(year)
    return table_sql.replace(f"master_sales_{year}", f"otter_reconciliation_{year}")

def create_otter_reconciliation_indexes(year: int) -> list:
    """Generate index statements for otter_reconciliation table"""
    indexes = create_master_sales_indexes(year)
    return [idx.replace(f"master_sales_{year}", f"otter_reconciliation_{year}") for idx in indexes]

def create_otter_reconciliation_trigger(year: int) -> str:
    """Generate updated_at trigger for otter_reconciliation table"""
    trigger = create_master_sales_trigger(year)
    return trigger.replace(f"master_sales_{year}", f"otter_reconciliation_{year}")

CREATE_IMPORT_ERRORS_TABLE = """
CREATE TABLE IF NOT EXISTS import_errors (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    batch_id INTEGER NOT NULL,
    error_datetime TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    source_filename TEXT NOT NULL,
    row_number INTEGER,
    order_id TEXT,
    error_type TEXT CHECK(error_type IN (
        'DUPLICATE','CHECKSUM','VALIDATION','MAPPING','CALCULATION','FILE_FORMAT','DATE_RANGE'
    )) NOT NULL,
    error_severity TEXT CHECK(error_severity IN ('ERROR','WARNING')) NOT NULL DEFAULT 'ERROR',
    error_message TEXT,
    raw_data TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (batch_id) REFERENCES processing_log(batch_id)
);
"""

CREATE_IMPORT_ERRORS_INDEXES = [
    "CREATE INDEX IF NOT EXISTS idx_import_errors_batch ON import_errors(batch_id);",
    "CREATE INDEX IF NOT EXISTS idx_import_errors_type ON import_errors(error_type);",
]

CREATE_LOCATION_THRESHOLDS_TABLE = """
CREATE TABLE IF NOT EXISTS location_thresholds (
    location_code TEXT NOT NULL,
    week_start_date TEXT NOT NULL,
    avg_gross_sales REAL NOT NULL,
    median_gross_sales REAL,
    std_dev_gross_sales REAL,
    transaction_count INTEGER NOT NULL,
    threshold_multiplier REAL NOT NULL DEFAULT 1.50,
    calculated_threshold REAL NOT NULL,
    PRIMARY KEY (location_code, week_start_date),
    FOREIGN KEY (location_code) REFERENCES locations(location_code)
);
"""

CREATE_DAILY_SUMMARY_TABLE = """
CREATE TABLE IF NOT EXISTS daily_summary (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    summary_date TEXT NOT NULL,
    location_code TEXT NOT NULL,
    channel TEXT NOT NULL,
    is_direct_channel INTEGER NOT NULL,
    transaction_count INTEGER NOT NULL DEFAULT 0,
    gross_sales_total REAL NOT NULL DEFAULT 0.00,
    net_sales_total REAL NOT NULL DEFAULT 0.00,
    tax_total REAL NOT NULL DEFAULT 0.00,
    tips_total REAL NOT NULL DEFAULT 0.00,
    discounts_total REAL NOT NULL DEFAULT 0.00,
    commissions_fees_total REAL NOT NULL DEFAULT 0.00,
    avg_order_value REAL,
    flagged_count INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (location_code) REFERENCES locations(location_code)
);
"""

CREATE_DAILY_SUMMARY_INDEX = """
CREATE UNIQUE INDEX IF NOT EXISTS idx_daily_summary_unique 
ON daily_summary(summary_date, location_code, channel);
"""

CREATE_RECONCILIATION_STATUS_TABLE = """
CREATE TABLE IF NOT EXISTS reconciliation_status (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    reconciliation_date TEXT NOT NULL,
    location_code TEXT NOT NULL,
    platform TEXT NOT NULL,
    master_gross_sales REAL,
    master_transaction_count INTEGER,
    otter_gross_sales REAL,
    otter_transaction_count INTEGER,
    variance_amount REAL,
    variance_percent REAL,
    status TEXT CHECK(status IN ('MATCHED','VARIANCE','MISSING_MASTER','MISSING_OTTER')) NOT NULL,
    tolerance_threshold REAL NOT NULL DEFAULT 2.00,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (location_code) REFERENCES locations(location_code)
);
"""

CREATE_RECONCILIATION_STATUS_INDEX = """
CREATE UNIQUE INDEX IF NOT EXISTS idx_reconciliation_unique 
ON reconciliation_status(reconciliation_date, location_code, platform);
"""

def create_master_sales_view(years: list) -> str:
    """Create unified view across all master_sales year tables"""
    union_parts = [f"SELECT * FROM master_sales_{year}" for year in years]
    union_sql = " UNION ALL ".join(union_parts)
    return f"""
CREATE VIEW IF NOT EXISTS master_sales AS
{union_sql};
"""

def create_otter_reconciliation_view(years: list) -> str:
    """Create unified view across all otter_reconciliation year tables"""
    union_parts = [f"SELECT * FROM otter_reconciliation_{year}" for year in years]
    union_sql = " UNION ALL ".join(union_parts)
    return f"""
CREATE VIEW IF NOT EXISTS otter_reconciliation AS
{union_sql};
"""

def init_database(db_path: Optional[Path] = None) -> None:
    """
    Initialize the database with all tables, indexes, triggers, and views.
    
    Args:
        db_path: Path to database file. Uses settings.DB_PATH if not provided.
    """
    if db_path is None:
        db_path = settings.DB_PATH
    
    db_path.parent.mkdir(parents=True, exist_ok=True)
    
    logger.info(f"Initializing database at {db_path}")
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        # Set SQLite optimizations
        for pragma, value in settings.SQLITE_PRAGMAS.items():
            cursor.execute(f"PRAGMA {pragma} = {value};")
        
        # Create base tables
        logger.info("Creating base tables...")
        cursor.execute(CREATE_LOCATIONS_TABLE)
        cursor.execute(CREATE_PROCESSING_LOG_TABLE)
        cursor.execute(CREATE_FILE_PROCESSING_HISTORY_TABLE)
        cursor.execute(CREATE_FILE_HISTORY_INDEX)
        cursor.execute(CREATE_IMPORT_ERRORS_TABLE)
        for idx_sql in CREATE_IMPORT_ERRORS_INDEXES:
            cursor.execute(idx_sql)
        cursor.execute(CREATE_LOCATION_THRESHOLDS_TABLE)
        cursor.execute(CREATE_DAILY_SUMMARY_TABLE)
        cursor.execute(CREATE_DAILY_SUMMARY_INDEX)
        cursor.execute(CREATE_RECONCILIATION_STATUS_TABLE)
        cursor.execute(CREATE_RECONCILIATION_STATUS_INDEX)
        
        # Create year-partitioned tables (2024, 2025, 2026)
        years = [2024, 2025, 2026]
        
        for year in years:
            logger.info(f"Creating tables for year {year}...")
            
            # Master sales table
            cursor.execute(create_master_sales_table(year))
            for idx_sql in create_master_sales_indexes(year):
                cursor.execute(idx_sql)
            cursor.execute(create_master_sales_trigger(year))
            
            # Otter reconciliation table
            cursor.execute(create_otter_reconciliation_table(year))
            for idx_sql in create_otter_reconciliation_indexes(year):
                cursor.execute(idx_sql)
            cursor.execute(create_otter_reconciliation_trigger(year))
        
        # Create unified views
        logger.info("Creating unified views...")
        cursor.execute(create_master_sales_view(years))
        cursor.execute(create_otter_reconciliation_view(years))
        
        conn.commit()
        logger.info("Database initialization complete!")
        
    except Exception as e:
        conn.rollback()
        logger.error(f"Error initializing database: {e}")
        raise
    finally:
        conn.close()

def get_connection(db_path: Optional[Path] = None) -> sqlite3.Connection:
    """
    Get a database connection with optimized settings.
    
    Args:
        db_path: Path to database file. Uses settings.DB_PATH if not provided.
    
    Returns:
        SQLite connection object
    """
    if db_path is None:
        db_path = settings.DB_PATH
    
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row  # Enable dict-like access to rows
    
    # Set SQLite optimizations
    for pragma, value in settings.SQLITE_PRAGMAS.items():
        conn.execute(f"PRAGMA {pragma} = {value};")
    
    return conn
