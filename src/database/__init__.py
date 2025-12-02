"""Database package initialization"""

from .schema import init_database, get_connection
from .connection import (
    get_db_connection,
    get_db_cursor,
    check_database_exists,
    get_table_count
)
from .operations import (
    create_processing_batch,
    update_processing_batch,
    file_already_processed,
    log_file_processing,
    log_import_error,
    insert_sales_record,
    batch_insert_sales_records,
    check_duplicate_order,
    check_existing_orders,
    get_all_locations,
    get_location_by_code,
    insert_location,
    upsert_daily_summary,
    upsert_reconciliation_status
)

__all__ = [
    'init_database',
    'get_connection',
    'get_db_connection',
    'get_db_cursor',
    'check_database_exists',
    'get_table_count',
    'create_processing_batch',
    'update_processing_batch',
    'file_already_processed',
    'log_file_processing',
    'log_import_error',
    'insert_sales_record',
    'batch_insert_sales_records',
    'check_duplicate_order',
    'check_existing_orders',
    'get_all_locations',
    'get_location_by_code',
    'insert_location',
    'upsert_daily_summary',
    'upsert_reconciliation_status',
]
