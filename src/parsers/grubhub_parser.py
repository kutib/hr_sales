"""
GrubHub CSV parser implementation.
Handles GrubHub transaction data.
"""

from typing import Dict, List, Any
from datetime import datetime
import logging

from .base_parser import BaseParser

logger = logging.getLogger(__name__)


class GrubHubParser(BaseParser):
    """Parser for GrubHub CSV files."""
    
    def get_platform_name(self) -> str:
        return 'GrubHub'
    
    def get_expected_columns(self) -> List[str]:
        return [
            'order_channel',
            'order_number',
            'transaction_date',
            'transaction_time_local',
            'subtotal',
            'fulfillment_type',
            'subtotal_sales_tax',
            'tip',
            'processing_fee'
        ]
    
    def map_fields(self, row: Dict[str, str]) -> Dict[str, Any]:
        """
        Map GrubHub CSV fields to database schema.
        
        GrubHub provides detailed breakdown of fees and taxes.
        """
        # Extract store and order info  
        store_name = self.safe_str(row.get('store_name'))
        order_number = self.safe_str(row.get('order_number'))
        order_channel = self.safe_str(row.get('order_channel', 'Marketplace'))
        
        # Parse date and time
        transaction_date = self.safe_str(row.get('transaction_date'))
        transaction_time = self.safe_str(row.get('transaction_time'))
        sales_datetime_utc, sales_date_local, sales_time_local = self.parse_datetime(
            transaction_date, transaction_time
        )
        
        # Financial fields
        subtotal = self.safe_float(row.get('subtotal'))
        
        # Tax fields (GrubHub has multiple tax columns)
        subtotal_sales_tax = self.safe_float(row.get('subtotal_sales_tax'))
        self_delivery_charge_tax = self.safe_float(row.get('self_delivery_charge_tax', 0))
        withheld_tax = self.safe_float(row.get('withheld_tax', 0))
        total_tax = subtotal_sales_tax + self_delivery_charge_tax + withheld_tax
        
        # Tips
        tip = self.safe_float(row.get('tip'))
        
        # Discounts (merchant-funded)
        merchant_promotion = self.safe_float(row.get('merchant_funded_promotion', 0))
        merchant_loyalty = self.safe_float(row.get('merchant_funded_loyalty', 0))
        total_discounts = merchant_promotion + merchant_loyalty
        
        # Fees
        processing_fee = self.safe_float(row.get('processing_fee'))
        delivery_charge = self.safe_float(row.get('self_delivery_charge', 0))
        
        # Adjustments
        adjustments = self.safe_float(row.get('adjustments', 0))
        
        # Gross sales = subtotal (GrubHub subtotal is pre-tax)
        gross_sales = subtotal
        
        # Calculate derived fields
        net_sales = self.calculate_net_sales(gross_sales, adjustments, total_discounts)
        total_collected = self.calculate_total_collected(gross_sales, tip, total_tax, delivery_charge)
        
        # Order type
        fulfillment_type = self.safe_str(row.get('fulfillment_type'))
        order_type = self.map_fulfillment_to_order_type(fulfillment_type)
        
        # Build mapped record
        mapped = {
            'location_code': None,
            'location_name': None,
            'original_location_name': store_name,
            'channel': 'Grub Hub',
            'is_direct_channel': 0,  # GrubHub is indirect
            'order_id': order_number,
            'order_type': order_type,
            'sales_date_local': sales_date_local,
            'sales_time_local': sales_time_local,
            'sales_datetime_utc': sales_datetime_utc,
            'gross_sales': gross_sales,
            'self_delivery_charges': delivery_charge,
            'adjustments': adjustments,
            'tax': total_tax,
            'tax_remitted': withheld_tax,  # Tax withheld by GrubHub
            'tips': tip,
            'discounts': total_discounts,
            'commissions_fees': processing_fee,
            'marketing_fees': 0.0,
            'delivery_tips_payable': delivery_charge,
            'customer_name': None,
            'customer_phone': None,
            'customer_email': None,
            'net_sales': net_sales,
            'total_collected': total_collected,
            'validation_flag': None,
            'data_quality_score': 1.0,
        }
        
        return mapped
    
    def parse_datetime(self, date_str: str, time_str: str) -> tuple:
        """
        Parse GrubHub date and time strings.
        
        Date format: "YYYY-MM-DD" (e.g., "2025-01-29")
        Time format: "HH:MM:SS AM/PM" (e.g., "11:45:00 AM")
        
        Returns:
            Tuple of (sales_datetime_utc, sales_date_local, sales_time_local)
        """
        if not date_str:
            return None, None, None
        
        try:
            # Parse date
            dt = datetime.strptime(date_str, '%Y-%m-%d')
            
            # Parse time if available
            if time_str:
                try:
                    time_obj = datetime.strptime(time_str, '%I:%M:%S %p').time()
                    dt = datetime.combine(dt.date(), time_obj)
                except ValueError:
                    logger.warning(f"Could not parse time '{time_str}'")
            
            sales_datetime_utc = dt.isoformat()
            sales_date_local = dt.date().isoformat()
            sales_time_local = dt.time().isoformat() if time_str else None
            
            return sales_datetime_utc, sales_date_local, sales_time_local
            
        except ValueError as e:
            logger.warning(f"Could not parse date '{date_str}': {e}")
            return None, None, None
    
    def map_fulfillment_to_order_type(self, fulfillment_type: str) -> str:
        """Map GrubHub fulfillment type to order type."""
        fulfillment_type = fulfillment_type.lower()
        
        if 'delivery' in fulfillment_type:
            return 'Delivery'
        elif 'pickup' in fulfillment_type or 'pick' in fulfillment_type:
            return 'Pickup'
        elif 'dine' in fulfillment_type:
            return 'Dine-in'
        else:
            return fulfillment_type.title() if fulfillment_type else None
