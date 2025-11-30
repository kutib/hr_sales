"""
Base parser interface for CSV file parsing.
All platform-specific parsers should inherit from this base class.
"""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Dict, List, Optional, Any
import csv
import hashlib
import logging

logger = logging.getLogger(__name__)


class BaseParser(ABC):
    """
    Abstract base class for all CSV parsers.
    
    Subclasses must implement:
    - get_platform_name()
    - get_expected_columns()
    - map_fields()
    - determine_routing() (optional, defaults to 'master_sales')
    """
    
    def __init__(self):
        self.platform_name = self.get_platform_name()
    
    @abstractmethod
    def get_platform_name(self) -> str:
        """
        Return the platform name (e.g., 'Otter', 'UberEats', 'GrubHub').
        
        Returns:
            Platform name string
        """
        pass
    
    @abstractmethod
    def get_expected_columns(self) -> List[str]:
        """
        Return list of expected column names in the CSV.
        Used for validation.
        
        Returns:
            List of column name strings
        """
        pass
    
    @abstractmethod
    def map_fields(self, row: Dict[str, str]) -> Dict[str, Any]:
        """
        Map CSV row fields to database schema fields.
        
        Args:
            row: Dictionary of CSV column_name -> value
        
        Returns:
            Dictionary with database field names and values
        """
        pass
    
    def determine_routing(self, row: Dict[str, str], mapped_data: Dict[str, Any]) -> str:
        """
        Determine which table this record should go to.
        
        Args:
            row: Original CSV row
            mapped_data: Mapped database fields
        
        Returns:
            Table name: 'master_sales' or 'otter_reconciliation'
        """
        # Default routing to master_sales
        # Otter parser will override this for channel-based routing
        return 'master_sales'
    
    def parse_file(self, file_path: Path) -> List[Dict[str, Any]]:
        """
        Parse a CSV file and return list of mapped records.
        
        Args:
            file_path: Path to CSV file
        
        Returns:
            List of mapped record dictionaries
        
        Raises:
            ValueError: If file format is invalid
        """
        logger.info(f"Parsing {self.platform_name} file: {file_path}")
        
        records = []
        
        try:
            with open(file_path, 'r', encoding='utf-8-sig') as f:
                # Use csv.DictReader for automatic header parsing
                reader = csv.DictReader(f)
                
                # Validate headers
                if reader.fieldnames:
                    missing_cols = set(self.get_expected_columns()) - set(reader.fieldnames)
                    if missing_cols:
                        logger.warning(f"Missing expected columns: {missing_cols}")
                
                for row_num, row in enumerate(reader, start=2):  # Start at 2 (after header)
                    try:
                        # Calculate source row checksum
                        row_str = ','.join(str(v) for v in row.values())
                        checksum = hashlib.sha256(row_str.encode()).hexdigest()
                        
                        # Map fields to database schema
                        mapped = self.map_fields(row)
                        
                        # Add metadata
                        mapped['source_row_checksum'] = checksum
                        mapped['import_filename'] = file_path.name
                        
                        # Determine routing
                        mapped['_routing_table'] = self.determine_routing(row, mapped)
                        mapped['_row_number'] = row_num
                        mapped['_raw_row'] = row
                        
                        records.append(mapped)
                        
                    except Exception as e:
                        logger.error(f"Error parsing row {row_num}: {e}")
                        # Still include the error record for logging
                        records.append({
                            '_error': str(e),
                            '_row_number': row_num,
                            '_raw_row': row,
                            'import_filename': file_path.name
                        })
        
        except Exception as e:
            logger.error(f"Error reading file {file_path}: {e}")
            raise ValueError(f"Failed to parse {self.platform_name} file: {e}")
        
        logger.info(f"Parsed {len(records)} records from {file_path.name}")
        return records
    
    def safe_float(self, value: Any, default: float = 0.0) -> float:
        """
        Safely convert value to float.
        
        Args:
            value: Value to convert
            default: Default value if conversion fails
        
        Returns:
            Float value
        """
        if value is None or value == '':
            return default
        
        try:
            # Remove currency symbols, commas, etc.
            if isinstance(value, str):
                value = value.replace('$', '').replace(',', '').strip()
            return float(value)
        except (ValueError, TypeError):
            logger.warning(f"Could not convert '{value}' to float, using {default}")
            return default
    
    def safe_int(self, value: Any, default: int = 0) -> int:
        """
        Safely convert value to int.
        
        Args:
            value: Value to convert
            default: Default value if conversion fails
        
        Returns:
            Integer value
        """
        if value is None or value == '':
            return default
        
        try:
            # Remove commas, decimals, etc.
            if isinstance(value, str):
                value = value.replace(',', '').strip()
            return int(float(value))
        except (ValueError, TypeError):
            logger.warning(f"Could not convert '{value}' to int, using {default}")
            return default
    
    def safe_str(self, value: Any, default: str = '') -> str:
        """
        Safely convert value to string.
        
        Args:
            value: Value to convert
            default: Default value if None
        
        Returns:
            String value
        """
        if value is None:
            return default
        return str(value).strip()
    
    def calculate_net_sales(self, gross_sales: float, adjustments: float, discounts: float) -> float:
        """
        Calculate net sales: gross - adjustments - discounts
        
        Args:
            gross_sales: Gross sales amount
            adjustments: Adjustments (refunds, etc.)
            discounts: Discounts applied
        
        Returns:
            Net sales amount
        """
        return gross_sales - adjustments - discounts
    
    def calculate_total_collected(
        self,
        gross_sales: float,
        tips: float,
        tax: float,
        delivery_charges: float = 0.0
    ) -> float:
        """
        Calculate total collected: gross + tips + tax + delivery
        
        Args:
            gross_sales: Gross sales amount
            tips: Tips received
            tax: Tax collected
            delivery_charges: Delivery charges
        
        Returns:
            Total collected amount
        """
        return gross_sales + tips + tax + delivery_charges
