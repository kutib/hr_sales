"""
Otter CSV parser implementation.
Handles Otter POS data with channel-based routing logic.
"""

from typing import Dict, List, Any
from datetime import datetime
import logging

from .base_parser import BaseParser

logger = logging.getLogger(__name__)


class OtterParser(BaseParser):
    """Parser for Otter POS CSV files."""
    
    # Otter channels that go to master_sales (direct channels)
    DIRECT_CHANNELS = [
        'Otter POS',
        'Otter Catering',
        'Otter Kiosk',
        'Otter Online Ordering'
    ]
    
    # Otter channels that go to otter_reconciliation (indirect via Otter)
    INDIRECT_CHANNELS = [
        'DoorDash',
        'Uber Eats',
        'Grubhub',
        'EZ Cater',
        'chonow',
        'google-ordering',
        'caviar'
    ]
    
    def get_platform_name(self) -> str:
        return 'Otter'
    
    def get_expected_columns(self) -> List[str]:
        return [
            'Ordered At',
            'Store Name',
            'Order ID',
            'Channel',
            'Fulfillment Mode',
            'Gross Sales',
            'Tax Collected',
            'Tips',
            'Discounts',
            'Commissions & Fees',
            'Adjustments'
        ]
    
    def determine_routing(self, row: Dict[str, str], mapped_data: Dict[str, Any]) -> str:
        """
        Route based on Channel field.
        - Direct Otter channels -> master_sales
        - Third-party channels via Otter -> otter_reconciliation
        """
        channel = row.get('Channel', '').strip()
        
        if channel in self.DIRECT_CHANNELS:
            return 'master_sales'
        elif channel in self.INDIRECT_CHANNELS:
            return 'otter_reconciliation'
        else:
            # Unknown channel - log warning and default to master_sales
            logger.warning(f"Unknown Otter channel: '{channel}', routing to master_sales")
            return 'master_sales'
    
    def map_fields(self, row: Dict[str, str]) -> Dict[str, Any]:
        """
        Map Otter CSV fields to database schema.
        
        Otter CSV columns (from header):
        - Ordered At
        - Store Name
        - Order ID
        - Staff
        - Channel
        - Fulfillment Mode
        - Payment Mode
        - Gross Sales
        - Tax Collected
        - Tips
        - Discounts
        - Loyalty
        - Commissions & Fees
        - Service Charges
        - Adjustments
        - Tax Remitted
        - and more...
        """
        # Extract and clean fields
        store_name = self.safe_str(row.get('Store Name'))
        order_id = self.safe_str(row.get('Order ID'))
        channel = self.safe_str(row.get('Channel'))
        
        # Determine if direct channel
        is_direct = 1 if channel in self.DIRECT_CHANNELS else 0
        
        # Parse date time
        ordered_at = self.safe_str(row.get('Ordered At'))
        sales_datetime_utc, sales_date_local, sales_time_local = self.parse_datetime(ordered_at)
        
        # Financial fields
        gross_sales = self.safe_float(row.get('Gross Sales'))
        tax = self.safe_float(row.get('Tax Collected'))
        tax_remitted = self.safe_float(row.get('Tax Remitted'))
        tips = self.safe_float(row.get('Tips'))
        discounts = self.safe_float(row.get('Discounts')) + self.safe_float(row.get('Loyalty', 0))
        commissions_fees = self.safe_float(row.get('Commissions & Fees'))
        adjustments = self.safe_float(row.get('Adjustments'))
        service_charges = self.safe_float(row.get('Service Charges', 0))
        
        # Calculate derived fields
        net_sales = self.calculate_net_sales(gross_sales, adjustments, discounts)
        total_collected = self.calculate_total_collected(gross_sales, tips, tax, service_charges)
        
        # Order type
        fulfillment_mode = self.safe_str(row.get('Fulfillment Mode'))
        order_type = self.map_fulfillment_to_order_type(fulfillment_mode)
        
        # Build the mapped record
        mapped = {
            'location_code': None,  # Will be filled by location mapper
            'location_name': None,  # Will be filled by location mapper
            'original_location_name': store_name,
            'channel': channel,
            'is_direct_channel': is_direct,
            'order_id': order_id,
            'order_type': order_type,
            'sales_date_local': sales_date_local,
            'sales_time_local': sales_time_local,
            'sales_datetime_utc': sales_datetime_utc,
            'gross_sales': gross_sales,
            'self_delivery_charges': service_charges,
            'adjustments': adjustments,
            'tax': tax,
            'tax_remitted': tax_remitted,
            'tips': tips,
            'discounts': discounts,
            'commissions_fees': commissions_fees,
            'marketing_fees': 0.0,
            'delivery_tips_payable': 0.0,
            'customer_name': None,
            'customer_phone': None,
            'customer_email': None,
            'net_sales': net_sales,
            'total_collected': total_collected,
            'validation_flag': None,
            'data_quality_score': 1.0,  # Will be calculated by quality scorer
        }
        
        return mapped
    
    def parse_datetime(self, datetime_str: str) -> tuple:
        """
        Parse Otter datetime string to UTC datetime, local date, and local time.
        
        Format: "MM/DD/YYYY HH:MM:SS" (e.g., "01/30/2024 11:48:15")
        
        Returns:
            Tuple of (sales_datetime_utc, sales_date_local, sales_time_local)
        """
        if not datetime_str:
            return None, None, None
        
        try:
            # Parse the datetime (assuming local time)
            dt = datetime.strptime(datetime_str, '%m/%d/%Y %H:%M:%S')
            
            # For now, store as-is (timezone conversion will be handled by pipeline)
            sales_datetime_utc = dt.isoformat()
            sales_date_local = dt.date().isoformat()
            sales_time_local = dt.time().isoformat()
            
            return sales_datetime_utc, sales_date_local, sales_time_local
            
        except ValueError as e:
            logger.warning(f"Could not parse datetime '{datetime_str}': {e}")
            return None, None, None
    
    def map_fulfillment_to_order_type(self, fulfillment_mode: str) -> str:
        """
        Map Otter fulfillment mode to order type.
        
        Args:
            fulfillment_mode: Otter fulfillment mode
        
        Returns:
            Order type string
        """
        fulfillment_mode = fulfillment_mode.lower()
        
        if 'delivery' in fulfillment_mode:
            return 'Delivery'
        elif 'pickup' in fulfillment_mode:
            return 'Pickup'
        elif 'dine' in fulfillment_mode or 'in' in fulfillment_mode:
            return 'Dine-in'
        else:
            return fulfillment_mode.title() if fulfillment_mode else None
