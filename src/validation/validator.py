"""
Validation engine for sales records.
Implements ERROR and WARNING level validation rules from PRD.
"""

from typing import Dict, List, Tuple, Optional, Any
from datetime import datetime, date, timedelta
import logging

from ..config import settings

logger = logging.getLogger(__name__)


class ValidationResult:
    """Result of validation with level and messages."""
    
    def __init__(self):
        self.is_valid = True
        self.errors: List[str] = []
        self.warnings: List[str] = []
        self.flags: List[str] = []
    
    def add_error(self, message: str):
        """Add an ERROR level issue (will reject record)."""
        self.is_valid = False
        self.errors.append(message)
    
    def add_warning(self, message: str, flag: str = None):
        """Add a WARNING level issue (will flag but insert record)."""
        self.warnings.append(message)
        if flag:
            self.flags.append(flag)
    
    def get_validation_flag(self) -> Optional[str]:
        """Get the first validation flag, or None."""
        return self.flags[0] if self.flags else None
    
    def __str__(self):
        parts = []
        if self.errors:
            parts.append(f"ERRORS: {', '.join(self.errors)}")
        if self.warnings:
            parts.append(f"WARNINGS: {', '.join(self.warnings)}")
        return "; ".join(parts) if parts else "VALID"


class Validator:
    """
    Validates sales records according to business rules.
    
    ERROR level (reject record):
    - Missing required fields
    - Invalid date range
    - Location not found
    
    WARNING level (flag but insert):
    - Threshold exceeded
    - Negative gross sales
    - Tips > gross sales
    - High discounts
    - Future date
    - Test order
    """
    
    # Required fields
    REQUIRED_FIELDS = [
        'location_code',
        'channel',
        'order_id',
        'sales_date_local',
        'gross_sales'
    ]
    
    def __init__(self):
        self.min_date = datetime.strptime(settings.MIN_VALID_DATE, '%Y-%m-%d').date()
        self.max_date = date.today() + timedelta(days=1)  # Tomorrow
    
    def validate_record(
        self,
        record: Dict[str, Any],
        location_threshold: float = None
    ) -> ValidationResult:
        """
        Validate a single record.
        
        Args:
            record: Mapped record dictionary
            location_threshold: Average gross sales for location (for threshold check)
        
        Returns:
            ValidationResult with errors/warnings
        """
        result = ValidationResult()
        
        # ERROR LEVEL VALIDATIONS (reject record)
        
        # 1. Required fields
        for field in self.REQUIRED_FIELDS:
            if field not in record or record[field] is None or record[field] == '':
                result.add_error(f"Missing required field: {field}")
        
        # If location_code is missing, can't continue
        if not record.get('location_code'):
            return result
        
        # 2. Date range validation
        sales_date = record.get('sales_date_local')
        if sales_date:
            try:
                if isinstance(sales_date, str):
                    sales_date = datetime.fromisoformat(sales_date).date()
                
                if sales_date < self.min_date:
                    result.add_error(f"Date before minimum ({self.min_date}): {sales_date}")
                elif sales_date > self.max_date:
                    result.add_error(f"Date after maximum ({self.max_date}): {sales_date}")
            except Exception as e:
                result.add_error(f"Invalid date format: {sales_date}")
        
        # 3. Numeric field validation
        numeric_fields = [
            'gross_sales', 'tax', 'tips', 'discounts',
            'commissions_fees', 'adjustments'
        ]
        for field in numeric_fields:
            value = record.get(field)
            if value is not None and not isinstance(value, (int, float)):
                result.add_error(f"Non-numeric value for {field}: {value}")
        
        # WARNING LEVEL VALIDATIONS (flag but insert)
        
        gross_sales = record.get('gross_sales', 0)
        tips = record.get('tips', 0)
        discounts = record.get('discounts', 0)
        order_id = str(record.get('order_id', ''))
        
        # 4. Threshold exceeded
        if location_threshold and gross_sales > (location_threshold * settings.THRESHOLD_MULTIPLIER):
            result.add_warning(
                f"Gross sales ${gross_sales:.2f} exceeds threshold ${location_threshold * settings.THRESHOLD_MULTIPLIER:.2f}",
                flag='THRESHOLD_EXCEEDED'
            )
        
        # 5. Negative gross sales
        if gross_sales < 0:
            result.add_warning(f"Negative gross sales: ${gross_sales:.2f}", flag='NEGATIVE_GROSS')
        
       # 6. Tips > gross sales
        if tips > gross_sales and gross_sales > 0:
            result.add_warning(f"Tips ${tips:.2f} exceed gross sales ${gross_sales:.2f}", flag='TIPS_EXCEED_GROSS')
        
        # 7. High discount (>50% of gross)
        if discounts > (gross_sales * 0.5) and gross_sales > 0:
            result.add_warning(f"High discount: ${discounts:.2f} (>{50}% of gross)", flag='HIGH_DISCOUNT')
        
        # 8. Future date (tomorrow)
        if sales_date and sales_date == self.max_date:
            result.add_warning("Future date (tomorrow)", flag='FUTURE_DATE')
        
        # 9. Test order detection
        test_indicators = ['test', 'void', 'demo']
        if any(indicator in order_id.lower() for indicator in test_indicators):
            result.add_warning("Possible test order detected", flag='TEST_ORDER')
        
        if gross_sales in [0.00, 0.01]:
            result.add_warning("Suspicious amount (test order?)", flag='TEST_ORDER')
        
        return result
    
    def validate_batch(
        self,
        records: List[Dict[str, Any]],
        thresholds: Dict[str, float] = None
    ) -> List[Tuple[Dict, ValidationResult]]:
        """
        Validate a batch of records.
        
        Args:
            records: List of mapped records
            thresholds: Dict of location_code -> threshold value
        
        Returns:
            List of tuples (record, ValidationResult)
        """
        results = []
        thresholds = thresholds or {}
        
        for record in records:
            location_code = record.get('location_code')
            threshold = thresholds.get(location_code)
            result = self.validate_record(record, threshold)
            results.append((record, result))
        
        return results
