"""
UberEats CSV parser implementation.
Handles UberEats transaction data with complex tax and discount calculations.
"""

from typing import Dict, List, Any
from datetime import datetime
import logging

from .base_parser import BaseParser

logger = logging.getLogger(__name__)


class UberEatsParser(BaseParser):
    """Parser for UberEats CSV files."""
    
    def get_platform_name(self) -> str:
        return 'UberEats'
    
    def get_expected_columns(self) -> List[str]:
        return [
            'Store name as per Uber Eats manager',
            'Order ID as per Uber Eats manager',
            'Order Date',
            'Sales (excl. tax)',
            'Tax on Sales',
            'Marketplace Fee',
            'Uber Eats Sales Tax Remitted'
        ]
    
    def map_fields(self, row: Dict[str, str]) -> Dict[str, Any]:
        """
        Map UberEats CSV fields to database schema.
        
        UberEats has complex field names and calculations.
        """
        # Extract store and order info
        store_name = self.safe_str(row.get('Store name as per Uber Eats manager'))
        order_id = self.safe_str(row.get('Order ID as per Uber Eats manager'))
        
        # Parse date
        order_date = self.safe_str(row.get('Order Date'))
        sales_datetime_utc, sales_date_local, sales_time_local = self.parse_date(order_date)
        
        # Financial fields - UberEats provides sales excluding tax
        sales_excl_tax = self.safe_float(row.get('Sales (excl. tax)'))
        
        # Tax calculations (multiple tax fields)
        tax_on_sales = self.safe_float(row.get('Tax on Sales'))
        tax_on_adjustments = self.safe_float(row.get('Tax on Order Error Adjustments', 0))
        tax_on_price_adjustments = self.safe_float(row.get('Tax on Price Adjustments', 0))
        tax_on_offers = self.safe_float(row.get('Tax On Offers on items', 0))
        total_tax = tax_on_sales + tax_on_adjustments + tax_on_price_adjustments + tax_on_offers
        
        # Discounts (offers and promotions)
        offers_incl_tax = self.safe_float(row.get('Offers on items (incl. tax)', 0))
        delivery_offers_incl_tax = self.safe_float(row.get('Delivery Offer Redemptions (incl. tax)', 0))
        tax_on_delivery_offer = self.safe_float(row.get('Tax On Delivery Offer', 0))
        total_discounts = (offers_incl_tax - tax_on_offers) + (delivery_offers_incl_tax - tax_on_delivery_offer)
        
        # Fees
        marketplace_fee = self.safe_float(row.get('Marketplace Fee'))
        other_payments = self.safe_float(row.get('Other payments', 0))
        
        # Adjustments
        order_error_adjustments = self.safe_float(row.get('Order Error Adjustments (excl. tax)', 0))
        price_adjustments = self.safe_float(row.get('Price adjustments (excl. tax)', 0))
        total_adjustments = order_error_adjustments + price_adjustments
        
        # Tax remitted
        tax_remitted = self.safe_float(row.get('Uber Eats Sales Tax Remitted'))
        
        # Calculate gross sales (sales + tax, as UberEats gives excl. tax)
        gross_sales = sales_excl_tax
        
        # Calculate derived fields
        net_sales = self.calculate_net_sales(gross_sales, total_adjustments, total_discounts)
        total_collected = self.calculate_total_collected(gross_sales, 0, total_tax, 0)
        
        # Order type
        fulfillment_type = self.safe_str(row.get('The mode of order fulfillment whether it was delivery by courier via Uber network, delivery by merchant, Pick-up by customer or Dine-in', ''))
        order_type = self.map_fulfillment_to_order_type(fulfillment_type)
        
        # Build mapped record
        mapped = {
            'location_code': None,
            'location_name': None,
            'original_location_name': store_name,
            'channel': 'Uber Eats',
            'is_direct_channel': 0,  # UberEats is indirect
            'order_id': order_id,
            'order_type': order_type,
            'sales_date_local': sales_date_local,
            'sales_time_local': sales_time_local,
            'sales_datetime_utc': sales_datetime_utc,
            'gross_sales': gross_sales,
            'self_delivery_charges': 0.0,
            'adjustments': total_adjustments,
            'tax': total_tax,
            'tax_remitted': tax_remitted,
            'tips': 0.0,  # UberEats doesn't provide tip data in exports
            'discounts': total_discounts,
            'commissions_fees': marketplace_fee + other_payments,
            'marketing_fees': 0.0,
            'delivery_tips_payable': 0.0,
            'customer_name': None,
            'customer_phone': None,
            'customer_email': None,
            'net_sales': net_sales,
            'total_collected': total_collected,
            'validation_flag': None,
            'data_quality_score': 1.0,
        }
        
        return mapped
    
    def parse_date(self, date_str: str) -> tuple:
        """
        Parse UberEats date string.
        
        Format: "M/D/YY" (e.g., "1/8/24")
        
        Returns:
            Tuple of (sales_datetime_utc, sales_date_local, sales_time_local)
        """
        if not date_str:
            return None, None, None
        
        try:
            # Parse date (UberEats uses M/D/YY format)
            dt = datetime.strptime(date_str, '%m/%d/%y')
            
            sales_datetime_utc = dt.isoformat()
            sales_date_local = dt.date().isoformat()
            sales_time_local = None  # UberEats doesn't provide time
            
            return sales_datetime_utc, sales_date_local, sales_time_local
            
        except ValueError as e:
            logger.warning(f"Could not parse date '{date_str}': {e}")
            return None, None, None
    
    def map_fulfillment_to_order_type(self, fulfillment_type: str) -> str:
        """Map UberEats fulfillment type to order type."""
        fulfillment_type = fulfillment_type.lower()
        
        if 'delivery' in fulfillment_type and 'uber' in fulfillment_type:
            return 'Delivery'
        elif 'pick' in fulfillment_type or 'pickup' in fulfillment_type:
            return 'Pickup'
        elif 'dine' in fulfillment_type:
            return 'Dine-in'
        else:
            return fulfillment_type.title() if fulfillment_type else None
