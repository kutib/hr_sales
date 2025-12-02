"""
CRUD operations for database tables in the sales data integration system.
Provides high-level operations for common database interactions.
"""

import sqlite3
from typing import Dict, List, Optional, Any, Set
from datetime import datetime
from pathlib import Path
import json
import logging

from .connection import get_db_connection, execute_query, execute_many
from .. config import settings

logger = logging.getLogger(__name__)


# ==================== PROCESSING LOG OPERATIONS ====================

def create_processing_batch() -> int:
    """
    Create a new processing batch entry.
    
    Returns:
        batch_id of the newly created batch
    """
    query = """
    INSERT INTO processing_log (start_datetime, status)
    VALUES (?, 'RUNNING')
    """
    
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(query, (datetime.utcnow().isoformat(),))
        return cursor.lastrowid


def update_processing_batch(
    batch_id: int,
    status: str = None,
    end_datetime: str = None,
    **kwargs
) -> None:
    """
    Update processing batch with statistics and status.
    
    Args:
        batch_id: Processing batch ID
        status: Final status (SUCCESS, PARTIAL, FAILED)
        end_datetime: End timestamp
        **kwargs: Additional fields to update (files_processed, records_read, etc.)
    """
    updates = []
    params = []
    
    if status:
        updates.append("status = ?")
        params.append(status)
    
    if end_datetime:
        updates.append("end_datetime = ?")
        params.append(end_datetime)
    
    for key, value in kwargs.items():
        updates.append(f"{key} = ?")
        params.append(value)
    
    if not updates:
        return
    
    params.append(batch_id)
    query = f"""
    UPDATE processing_log
    SET {', '.join(updates)}
    WHERE batch_id = ?
    """
    
    with get_db_connection() as conn:
        conn.execute(query, params)


# ==================== FILE PROCESSING HISTORY ====================

def file_already_processed(filename: str, file_checksum: str) -> bool:
    """
    Check if file has already been processed.
    
    Args:
        filename: Name of the file
        file_checksum: SHA256 checksum of the file
    
    Returns:
        True if file was already processed
    """
    query = """
    SELECT id FROM file_processing_history
    WHERE filename = ? AND file_checksum = ? AND processing_status = 'PROCESSED'
    """
    results = execute_query(query, (filename, file_checksum))
    return len(results) > 0


def log_file_processing(
    filename: str,
    file_checksum: str,
    file_size_bytes: int,
    processing_batch_id: int,
    processing_status: str = 'PENDING',
    **kwargs
) -> int:
    """
    Log file processing metadata.
    
    Args:
        filename: Name of the file
        file_checksum: SHA256 checksum
        file_size_bytes: File size in bytes
        processing_batch_id: Associated batch ID
        processing_status: Status (PENDING, PROCESSED, SKIPPED, FAILED)
        **kwargs: Additional fields (records_in_file, records_processed, etc.)
    
    Returns:
        ID of the file_processing_history record
    """
    query = """
    INSERT INTO file_processing_history (
        filename, file_checksum, file_size_bytes, processing_batch_id,
        processing_status, upload_datetime
    ) VALUES (?, ?, ?, ?, ?, ?)
    """
    
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(query, (
            filename,
            file_checksum,
            file_size_bytes,
            processing_batch_id,
            processing_status,
            datetime.utcnow().isoformat()
        ))
        return cursor.lastrowid


def update_file_processing_status(file_id: int, status: str, **kwargs) -> None:
    """
    Update file processing status.
    
    Args:
        file_id: File processing history ID
        status: New status
        **kwargs: Additional fields to update
    """
    updates = ["processing_status = ?"]
    params = [status]
    
    for key, value in kwargs.items():
        updates.append(f"{key} = ?")
        params.append(value)
    
    params.append(file_id)
    
    query = f"""
    UPDATE file_processing_history
    SET {', '.join(updates)}
    WHERE id = ?
    """
    
    with get_db_connection() as conn:
        conn.execute(query, params)


# ==================== IMPORT ERRORS ====================

def log_import_error(
    batch_id: int,
    source_filename: str,
    error_type: str,
    error_message: str,
    row_number: int = None,
    order_id: str = None,
    raw_data: Dict = None,
    error_severity: str = 'ERROR'
) -> int:
    """
    Log an import error.
    
    Args:
        batch_id: Processing batch ID
        source_filename: Name of the source file
        error_type: Type of error (DUPLICATE, VALIDATION, etc.)
        error_message: Error description
        row_number: Row number in source file
        order_id: Order ID if available
        raw_data: Original row data as dict
        error_severity: ERROR or WARNING
    
    Returns:
        ID of the error record
    """
    raw_data_json = json.dumps(raw_data) if raw_data else None
    
    query = """
    INSERT INTO import_errors (
        batch_id, source_filename, row_number, order_id,
        error_type, error_severity, error_message, raw_data
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """
    
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(query, (
            batch_id,
            source_filename,
            row_number,
            order_id,
            error_type,
            error_severity,
            error_message,
            raw_data_json
        ))
        return cursor.lastrowid


# ==================== SALES DATA OPERATIONS ====================

def insert_sales_record(
    year: int,
    record: Dict[str, Any],
    table: str = 'master_sales'
) -> Optional[int]:
    """
    Insert a sales record into the appropriate year table.
    
    Args:
        year: Year for table partitioning
        record: Dictionary containing all field values
        table: 'master_sales' or 'otter_reconciliation'
    
    Returns:
        ID of inserted record, or None if failed
    """
    table_name = f"{table}_{year}"
    
    # Fields for master_sales/otter_reconciliation
    fields = [
        'processing_batch_id', 'location_code', 'location_name', 'original_location_name',
        'channel', 'is_direct_channel', 'order_id', 'order_type',
        'sales_date_local', 'sales_time_local', 'sales_datetime_utc',
        'gross_sales', 'self_delivery_charges', 'adjustments', 'tax', 'tax_remitted',
        'tips', 'discounts', 'commissions_fees', 'marketing_fees', 'delivery_tips_payable',
        'customer_name', 'customer_phone', 'customer_email',
        'net_sales', 'total_collected', 'validation_flag', 'data_quality_score',
        'source_row_checksum', 'import_filename'
    ]
    
    # Filter to only include fields present in record
    present_fields = [f for f in fields if f in record]
    placeholders = ', '.join(['?' for _ in present_fields])
    field_names = ', '.join(present_fields)
    
    query = f"""
    INSERT INTO {table_name} ({field_names})
    VALUES ({placeholders})
    """
    
    values = tuple(record[f] for f in present_fields)
    
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, values)
            return cursor.lastrowid
    except sqlite3.IntegrityError as e:
        logger.warning(f"Duplicate record detected: {e}")
        return None


def batch_insert_sales_records(
    year: int,
    records: List[Dict[str, Any]],
    table: str = 'master_sales'
) -> int:
    """
    Batch insert multiple sales records into the appropriate year table.
    Much faster than individual inserts for large datasets.
    
    Args:
        year: Year for table partitioning
        records: List of dictionaries containing field values
        table: 'master_sales' or 'otter_reconciliation'
    
    Returns:
        Number of records successfully inserted
    """
    if not records:
        return 0
    
    table_name = f"{table}_{year}"
    
    # Define all possible fields
    all_fields = [
        'processing_batch_id', 'location_code', 'location_name', 'original_location_name',
        'channel', 'is_direct_channel', 'order_id', 'order_type',
        'sales_date_local', 'sales_time_local', 'sales_datetime_utc',
        'gross_sales', 'self_delivery_charges', 'adjustments', 'tax', 'tax_remitted',
        'tips', 'discounts', 'commissions_fees', 'marketing_fees', 'delivery_tips_payable',
        'customer_name', 'customer_phone', 'customer_email',
        'net_sales', 'total_collected', 'validation_flag', 'data_quality_score',
        'source_row_checksum', 'import_filename'
    ]
    
    # Determine which fields are present in at least one record
    present_fields = []
    for field in all_fields:
        if any(field in record for record in records):
            present_fields.append(field)
    
    placeholders = ', '.join(['?' for _ in present_fields])
    field_names = ', '.join(present_fields)
    
    query = f"""
    INSERT INTO {table_name} ({field_names})
    VALUES ({placeholders})
    """
    
    # Build parameter list - use None for missing fields
    params_list = []
    for record in records:
        params = tuple(record.get(f) for f in present_fields)
        params_list.append(params)
    
    inserted_count = 0
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.executemany(query, params_list)
            inserted_count = cursor.rowcount
    except sqlite3.IntegrityError as e:
        logger.warning(f"Some duplicate records detected during batch insert: {e}")
        # Fall back to individual inserts to identify duplicates
        for record in records:
            try:
                if insert_sales_record(year, record, table):
                    inserted_count += 1
            except:
                pass
    
    return inserted_count


def check_duplicate_order(channel: str, order_id: str, year: int) -> bool:
    """
    Check if an order already exists in the database.
    
    Args:
        channel: Platform channel name
        order_id: Order ID
        year: Year to check
    
    Returns:
        True if duplicate exists
    """
    query = f"""
    SELECT id FROM master_sales_{year}
    WHERE channel = ? AND order_id = ?
    LIMIT 1
    """
    
    results = execute_query(query, (channel, order_id))
    return len(results) > 0


def check_existing_orders(channel: str, order_ids: List[str], year: int) -> Set[str]:
    """
    Check which order IDs already exist in the database.
    Optimized for batch checking.
    
    Args:
        channel: Platform channel name
        order_ids: List of Order IDs to check
        year: Year to check
    
    Returns:
        Set of order_ids that already exist
    """
    if not order_ids:
        return set()
    
    table_name = f"master_sales_{year}"
    existing_ids = set()
    
    # Process in chunks to avoid SQLite limit on variables
    chunk_size = 900  # SQLite default limit is usually 999
    
    for i in range(0, len(order_ids), chunk_size):
        chunk = order_ids[i:i + chunk_size]
        placeholders = ','.join(['?' for _ in chunk])
        
        query = f"""
        SELECT order_id FROM {table_name}
        WHERE channel = ? AND order_id IN ({placeholders})
        """
        
        params = [channel] + chunk
        
        try:
            results = execute_query(query, tuple(params))
            existing_ids.update(row['order_id'] for row in results)
        except Exception as e:
            logger.error(f"Error checking duplicates batch: {e}")
            # Fallback to individual checks if batch fails
            for order_id in chunk:
                if check_duplicate_order(channel, order_id, year):
                    existing_ids.add(order_id)
                    
    return existing_ids


# ==================== LOCATION OPERATIONS ====================

def get_all_locations() -> List[Dict]:
    """
    Get all locations from the database.
    
    Returns:
        List of location dictionaries
    """
    query = "SELECT * FROM locations WHERE is_active = 1"
    rows = execute_query(query)
    return [dict(row) for row in rows]


def get_location_by_code(location_code: str) -> Optional[Dict]:
    """
    Get location by location_code.
    
    Args:
        location_code: Location code to lookup
    
    Returns:
        Location dict or None if not found
    """
    query = "SELECT * FROM locations WHERE location_code = ?"
    results = execute_query(query, (location_code,))
    return dict(results[0]) if results else None


def insert_location(location_data: Dict) -> None:
    """
    Insert a new location.
    
    Args:
        location_data: Dictionary with location fields
    """
    fields = [
        'location_code', 'location_name', 'state', 'timezone', 'is_active',
        'otter_name', 'clover_name', 'square_name', 'appfront_name',
        'doordash_name', 'ubereats_name', 'grubhub_name', 'ezcater_name'
    ]
    
    present_fields = [f for f in fields if f in location_data]
    placeholders = ', '.join(['?' for _ in present_fields])
    field_names = ', '.join(present_fields)
    
    query = f"""
    INSERT INTO locations ({field_names})
    VALUES ({placeholders})
    """
    
    values = tuple(location_data[f] for f in present_fields)
    
    with get_db_connection() as conn:
        conn.execute(query, values)


# ==================== DAILY SUMMARY OPERATIONS ====================

def upsert_daily_summary(summary_data: Dict) -> None:
    """
    Insert or update daily summary record.
    
    Args:
        summary_data: Dictionary with summary fields
    """
    query = """
    INSERT INTO daily_summary (
        summary_date, location_code, channel, is_direct_channel,
        transaction_count, gross_sales_total, net_sales_total,
        tax_total, tips_total, discounts_total, commissions_fees_total,
        avg_order_value, flagged_count
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ON CONFLICT(summary_date, location_code, channel) 
    DO UPDATE SET
        transaction_count = excluded.transaction_count,
        gross_sales_total = excluded.gross_sales_total,
        net_sales_total = excluded.net_sales_total,
        tax_total = excluded.tax_total,
        tips_total = excluded.tips_total,
        discounts_total = excluded.discounts_total,
        commissions_fees_total = excluded.commissions_fees_total,
        avg_order_value = excluded.avg_order_value,
        flagged_count = excluded.flagged_count,
        created_at = CURRENT_TIMESTAMP
    """
    
    values = (
        summary_data['summary_date'],
        summary_data['location_code'],
        summary_data['channel'],
        summary_data['is_direct_channel'],
        summary_data['transaction_count'],
        summary_data['gross_sales_total'],
        summary_data['net_sales_total'],
        summary_data['tax_total'],
        summary_data['tips_total'],
        summary_data['discounts_total'],
        summary_data['commissions_fees_total'],
        summary_data.get('avg_order_value'),
        summary_data.get('flagged_count', 0)
    )
    
    with get_db_connection() as conn:
        conn.execute(query, values)


# ==================== RECONCILIATION OPERATIONS ====================

def upsert_reconciliation_status(recon_data: Dict) -> None:
    """
    Insert or update reconciliation status.
    
    Args:
        recon_data: Dictionary with reconciliation fields
    """
    query = """
    INSERT INTO reconciliation_status (
        reconciliation_date, location_code, platform,
        master_gross_sales, master_transaction_count,
        otter_gross_sales, otter_transaction_count,
        variance_amount, variance_percent, status, tolerance_threshold
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ON CONFLICT(reconciliation_date, location_code, platform)
    DO UPDATE SET
        master_gross_sales = excluded.master_gross_sales,
        master_transaction_count = excluded.master_transaction_count,
        otter_gross_sales = excluded.otter_gross_sales,
        otter_transaction_count = excluded.otter_transaction_count,
        variance_amount = excluded.variance_amount,
        variance_percent = excluded.variance_percent,
        status = excluded.status,
        created_at = CURRENT_TIMESTAMP
    """
    
    values = (
        recon_data['reconciliation_date'],
        recon_data['location_code'],
        recon_data['platform'],
        recon_data.get('master_gross_sales'),
        recon_data.get('master_transaction_count'),
        recon_data.get('otter_gross_sales'),
        recon_data.get('otter_transaction_count'),
        recon_data.get('variance_amount'),
        recon_data.get('variance_percent'),
        recon_data['status'],
        recon_data.get('tolerance_threshold', 2.0)
    )
    
    with get_db_connection() as conn:
        conn.execute(query, values)
