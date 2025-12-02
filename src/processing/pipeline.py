"""
Simple pipeline for processing CSV files into the database.
Minimal version to get files processing quickly.
"""

from pathlib import Path
from typing import List, Dict
from datetime import datetime
import logging

from ..parsers import get_parser
from ..database import (
    create_processing_batch,
    update_processing_batch,
    insert_sales_record,
    batch_insert_sales_records,
    log_import_error
)
from ..processing import get_location_mapper
from ..processing.deduplicator import Deduplicator
from ..validation import Validator
from ..utils.directory_utils import parse_filename
from ..config import settings

logger = logging.getLogger(__name__)


class SimplePipeline:
    """
    Simple ETL pipeline for processing CSV files.
    """
    
    def __init__(self):
        self.location_mapper = get_location_mapper()
        self.deduplicator = Deduplicator()
        self.validator = Validator()
    
    def process_file(self, file_path: Path) -> Dict:
        """
        Process a single CSV file.
        
        Args:
            file_path: Path to CSV file
        
        Returns:
            Processing statistics dict
        """
        logger.info(f"Processing file: {file_path}")
        
        # Parse filename to get platform info
        try:
            supplier, year, month = parse_filename(file_path.name)
            prefix = file_path.name.split('_')[0]
        except Exception as e:
            logger.error(f"Could not parse filename {file_path.name}: {e}")
            return {'error': str(e)}
        
        # Create processing batch
        batch_id = create_processing_batch()
        
        stats = {
            'file': file_path.name,
            'records_read': 0,
            'records_inserted': 0,
            'records_rejected': 0,
            'errors': []
        }
        
        try:
            # Get parser and parse file
            parser = get_parser(prefix)
            records = parser.parse_file(file_path)
            stats['records_read'] = len(records)
            
            # Pre-load duplicates for this batch to avoid N+1 DB queries
            # Group order IDs by channel
            orders_by_channel = {}
            for record in records:
                if 'order_id' in record and 'channel' in record:
                    channel = record['channel']
                    if channel not in orders_by_channel:
                        orders_by_channel[channel] = []
                    orders_by_channel[channel].append(record['order_id'])
            
            # Load duplicates for each channel
            for channel, order_ids in orders_by_channel.items():
                self.deduplicator.load_db_duplicates(channel, order_ids, year)
            
            # Accumulate valid records for batch insert
            valid_records_master = []
            valid_records_otter = []
            
            # Process each record
            for record in records:
                # Skip error records
                if '_error' in record:
                    stats['records_rejected'] += 1
                    log_import_error(
                        batch_id=batch_id,
                        source_filename=file_path.name,
                        error_type='FILE_FORMAT',
                        error_message=record['_error'],
                        row_number=record.get('_row_number'),
                        raw_data=record.get('_raw_row')
                    )
                    continue
                
                # Map location
                location_info = self.location_mapper.map_location(
                    record['original_location_name'],
                    supplier
                )
                
                if not location_info:
                    stats['records_rejected'] += 1
                    log_import_error(
                        batch_id=batch_id,
                        source_filename=file_path.name,
                        error_type='MAPPING',
                        error_message=f"Location not found: {record['original_location_name']}",
                        row_number=record.get('_row_number'),
                        order_id=record.get('order_id'),
                        raw_data=record.get('_raw_row')
                    )
                    continue
                
                # Fill in location info
                record['location_code'] = location_info['location_code']
                record['location_name'] = location_info['location_name']
                
                # Validate
                validation_result = self.validator.validate_record(record)
                
                if not validation_result.is_valid:
                    stats['records_rejected'] += 1
                    log_import_error(
                        batch_id=batch_id,
                        source_filename=file_path.name,
                        error_type='VALIDATION',
                        error_message=str(validation_result),
                        row_number=record.get('_row_number'),
                        order_id=record.get('order_id'),
                        raw_data=record.get('_raw_row')
                    )
                    continue
                
                # Check for duplicates (using cache only)
                if self.deduplicator.is_duplicate(
                    record['channel'],
                    record['order_id'],
                    year,
                    check_db=False  # Disable per-row DB check
                ):
                    stats['records_rejected'] += 1
                    log_import_error(
                        batch_id=batch_id,
                        source_filename=file_path.name,
                        error_type='DUPLICATE',
                        error_message=f"Duplicate order: {record['channel']}/{record['order_id']}",
                        row_number=record.get('_row_number'),
                        order_id=record.get('order_id')
                    )
                    continue
                
                # Set validation flag if warnings
                if validation_result.warnings:
                    record['validation_flag'] = validation_result.get_validation_flag()
                
                # Add processing metadata
                record['processing_batch_id'] = batch_id
                
                # Add to appropriate batch based on routing table
                table = record.pop('_routing_table', 'master_sales')
                if table == 'otter_reconciliation':
                    valid_records_otter.append(record)
                else:
                    valid_records_master.append(record)
            
            # Batch insert all valid records
            if valid_records_master:
                inserted = batch_insert_sales_records(year, valid_records_master, 'master_sales')
                stats['records_inserted'] += inserted
                stats['records_rejected'] += len(valid_records_master) - inserted
            
            if valid_records_otter:
                inserted = batch_insert_sales_records(year, valid_records_otter, 'otter_reconciliation')
                stats['records_inserted'] += inserted
                stats['records_rejected'] += len(valid_records_otter) - inserted
            
            # Update batch
            update_processing_batch(
                batch_id=batch_id,
                status='SUCCESS',
                end_datetime=datetime.utcnow().isoformat(),
                files_processed=1,
                records_read=stats['records_read'],
                records_inserted_master=stats['records_inserted'],
                records_rejected=stats['records_rejected']
            )
            
        except Exception as e:
            logger.error(f"Error processing file: {e}", exc_info=True)
            stats['error'] = str(e)
            update_processing_batch(
                batch_id=batch_id,
                status='FAILED',
                end_datetime=datetime.utcnow().isoformat()
            )
        
        finally:
            self.deduplicator.clear_cache()
        
        return stats
