"""
Platform-specific configuration and field mappings.
Defines how each platform's CSV columns map to the unified database schema.
"""

from typing import Dict, List, Any, Callable
from decimal import Decimal

# Channel classification
DIRECT_CHANNELS = [
    "Square",
    "Clover",
    "Otter POS",
    "Otter Catering",
    "Otter Kiosk",
    "Otter Online Ordering",
    "App Front",
]

INDIRECT_CHANNELS = [
    "Door Dash",
    "Uber Eats",
    "Grub Hub",
    "EZ Cater",
]

# Otter routing configuration
OTTER_MASTER_CHANNELS = [
    "Otter POS",
    "Otter Catering",
    "Otter Kiosk",
    "Otter Online Ordering",
]

OTTER_RECONCILIATION_CHANNELS = [
    "DoorDash",
    "Uber Eats",
    "Grubhub",
    "EZ Cater",
    "chonow",
]

# State to timezone mapping
TIMEZONE_MAP = {
    "CA": "America/Los_Angeles",
    "AZ": "America/Phoenix",
    "NV": "America/Los_Angeles",
    "OR": "America/Los_Angeles",
    "WA": "America/Los_Angeles",
    "TX": "America/Chicago",
    "NY": "America/New_York",
    "FL": "America/New_York",
}

# Validation flags
VALIDATION_FLAGS = [
    "THRESHOLD_EXCEEDED",
    "NEGATIVE_GROSS",
    "TIPS_EXCEED_GROSS",
    "HIGH_DISCOUNT",
    "LOW_QUALITY",
    "LATE_FILE",
    "RESUBMITTED_FILE",
    "TEST_ORDER",
]

# Platform field mappings
# Format: "database_field": "csv_column_name" or calculation function

SQUARE_MAPPING = {
    "location_name": "Location",
    "order_id": "transaction id",
    "sales_date": "Date",
    "gross_sales": "Gross Sales",
    "tax": "Tax",
    "tips": "Tip",
    "discounts": "Discounts",
    "service_charges": "Service Charges",
    "commissions_fees": "Fees",
    "adjustments": "Partial Refunds",
    "order_type": "dining option",
    "customer_name": "Customer Name",
}

OTTER_MAPPING = {
    "location_name": "Store Name",
    "channel_raw": "Channel",  # Used for routing
    "order_id": "Order ID",
    "sales_datetime": "Ordered At",
    "gross_sales": "Gross Sales",
    "tax": "Tax Collected",
    "tips": "Tips",
    "discounts": "Discounts",
    "loyalty": "Loyalty",
    "commissions_fees": "Commissions & Fees",
    "service_charges": "Service Charges",
    "adjustments": "Adjustments",
    "tax_remitted": "Tax Remitted",
    "order_type": "fullfilment method",
}

APPFRONT_MAPPING = {
    "location_name": "location",
    "order_id": "posOrderId",
    "sales_datetime": "placed date",
   "amount_before_discounts": "amountBeforeDiscounts",
    "final_tax": "finalTax",
    "tip": "tip",
    "deal_discount_total": "deal discount total",
    "discount_amount": "discountAmount",
    "delivery_price": "delivery Price",
    "delivery_tip": "delivery Tip",
    "order_type": "servingOptionType",
    "customer_name": "name",
    "customer_phone": "phone",
    "customer_email": "email",
    "upsales": "addedUpsales",
}

DOORDASH_MAPPING = {
    "location_name": "Store name",
    "store_id": "Store ID",
    "order_id": "DoorDash transaction ID",
    "sales_datetime": "Timestamp local date",
    "subtotal": "Subtotal",
    "channel_type": "channel",
    "staff_tip": "Staff tip",
    "customer_tip": "Consumer tip",
    "customer_delivery_fee": "Customer delivery fee",
    "courier_tip": "Courier tip",
}

UBEREATS_MAPPING = {
    "location_name": "Store Name",
    "store_id": "Store ID",
    "order_id": "Order ID",
    "sales_datetime": "Order Date",
    "sales_excl_tax": "Sales (excl. tax)",
    "membership_status": "Customer Uber-Membership Status",
    "marketplace_fee": "Marketplace Fee",
    "other_payments": "Other payments",
    "tax_remitted": "Uber Eats Sales Tax Remitted",
    "order_error_adjustments": "Order Error Adjustments",
    "price_adjustments": "Price adjustments (excl. tax)",
}

GRUBHUB_MAPPING = {
    "location_name": "store_name",
    "order_id": "order_number",
    "sales_datetime": "transaction_date",
    "subtotal": "subtotal",
    "order_type": "fulfillment_type",
    "subtotal_sales_tax": "subtotal_sales_tax",
    "self_delivery_charge_tax": "self_delivery_charge_tax",
    "withheld_tax": "withheld_tax",
    "tip": "tip",
    "merchant_funded_promotion": "merchant_funded_promotion",
    "merchant_funded_loyalty": "merchant_funded_loyalty",
    "processing_fee": "processing_fee",
    "self_delivery_charge": "self_delivery_charg",  # Note: typo in PRD
}

EZCATER_MAPPING = {
    "location_name": "Store Name",
    "store_number": "Store Number",
    "order_id": "Order Number",
    "sales_date": "Event Date",
    "food_total": "Food Total",
    "delivery_fee": "Delivery Fee",
    "sales_tax": "Sales Tax",
    "tip": "Tip",
    "ezrewards": "ezRewards",
    "commission": "Commission",
    "payment_transaction_fee": "Payment Transaction Fee",
    "misc_fees": "Misc Fees",
    "adjustments": "Adjustments",
    "preferred_partner": "Preferred Partner Program",
    "source": "Source",
}

# Complex calculation functions
def calculate_appfront_gross_sales(row: Dict[str, Any]) -> Decimal:
    """Calculate gross_sales for AppFront per PRD section 4.1"""
    amount_before = Decimal(str(row.get("amountBeforeDiscounts", 0) or 0))
    final_tax = Decimal(str(row.get("finalTax", 0) or 0))
    tip = Decimal(str(row.get("tip", 0) or 0))
    deal_discount = Decimal(str(row.get("deal discount total", 0) or 0))
    delivery_price = Decimal(str(row.get("delivery Price", 0) or 0))
    delivery_tip = Decimal(str(row.get("delivery Tip", 0) or 0))
    
    return amount_before - final_tax - tip + deal_discount - delivery_price - delivery_tip

def calculate_appfront_delivery_tips(row: Dict[str, Any]) -> Decimal:
    """Calculate delivery_tips_payable for AppFront"""
    delivery_price = Decimal(str(row.get("delivery Price", 0) or 0))
    delivery_tip = Decimal(str(row.get("delivery Tip", 0) or 0))
    return delivery_price + delivery_tip

def calculate_appfront_discounts(row: Dict[str, Any]) -> Decimal:
    """Calculate discounts for AppFront"""
    deal_discount = Decimal(str(row.get("deal discount total", 0) or 0))
    discount_amount = Decimal(str(row.get("discountAmount", 0) or 0))
    return deal_discount - discount_amount

def calculate_doordash_tax(row: Dict[str, Any]) -> Decimal:
    """Calculate tax for DoorDash - sum of tax fields"""
    # Note: PRD mentions tax fields but doesn't list them all
    # This would need the actual column names from sample data
    return Decimal(str(row.get("Subtotal tax passed to merchant", 0) or 0))

def calculate_doordash_tax_remitted(row: Dict[str, Any]) -> Decimal:
    """Calculate tax_remitted for DoorDash"""
    return Decimal(str(row.get("Subtotal tax remitted", 0) or 0))

def calculate_doordash_discounts(row: Dict[str, Any]) -> Decimal:
    """Calculate discounts for DoorDash - sum of discount fields"""
    # Would need actual column names from sample data
    return Decimal("0")

def calculate_doordash_fees(row: Dict[str, Any]) -> Decimal:
    """Calculate commissions_fees for DoorDash"""
    # Commission + Payment processing fee + Tablet fee + Consumer small order fee + Consumer legislative fee
    return Decimal("0")

def calculate_doordash_delivery_tips(row: Dict[str, Any]) -> Decimal:
    """Calculate delivery_tips_payable for DoorDash"""
    customer_fee = Decimal(str(row.get("Customer delivery fee", 0) or 0))
    courier_tip = Decimal(str(row.get("Courier tip", 0) or 0))
    return customer_fee + courier_tip

def calculate_ubereats_tax(row: Dict[str, Any]) -> Decimal:
    """Calculate tax for UberEats"""
    # Tax on Sales + Tax on Order Error Adjustments + Tax on Price Adjustments + Tax On Offers on items
    return Decimal("0")

def calculate_ubereats_discounts(row: Dict[str, Any]) -> Decimal:
    """Calculate discounts for UberEats"""
    return Decimal("0")

def calculate_grubhub_tax(row: Dict[str, Any]) -> Decimal:
    """Calculate tax for GrubHub"""
    subtotal_tax = Decimal(str(row.get("subtotal_sales_tax", 0) or 0))
    delivery_tax = Decimal(str(row.get("self_delivery_charge_tax", 0) or 0))
    withheld = Decimal(str(row.get("withheld_tax", 0) or 0))
    return subtotal_tax + delivery_tax + withheld

def calculate_grubhub_discounts(row: Dict[str, Any]) -> Decimal:
    """Calculate discounts for GrubHub"""
    promo = Decimal(str(row.get("merchant_funded_promotion", 0) or 0))
    loyalty = Decimal(str(row.get("merchant_funded_loyalty", 0) or 0))
    return promo + loyalty

def calculate_ezcater_gross_sales(row: Dict[str, Any]) -> Decimal:
    """Calculate gross_sales for EZCater"""
    food = Decimal(str(row.get("Food Total", 0) or 0))
    delivery = Decimal(str(row.get("Delivery Fee", 0) or 0))
    return food + delivery

def calculate_ezcater_fees(row: Dict[str, Any]) -> Decimal:
    """Calculate commissions_fees for EZCater"""
    commission = Decimal(str(row.get("Commission", 0) or 0))
    transaction_fee = Decimal(str(row.get("Payment Transaction Fee", 0) or 0))
    misc = Decimal(str(row.get("Misc Fees", 0) or 0))
    return commission + transaction_fee + misc

# Platform calculation functions registry
PLATFORM_CALCULATIONS = {
    "AppFront": {
        "gross_sales": calculate_appfront_gross_sales,
        "delivery_tips_payable": calculate_appfront_delivery_tips,
        "discounts": calculate_appfront_discounts,
    },
    "DoorDash": {
        "tax": calculate_doordash_tax,
        "tax_remitted": calculate_doordash_tax_remitted,
        "discounts": calculate_doordash_discounts,
        "commissions_fees": calculate_doordash_fees,
        "delivery_tips_payable": calculate_doordash_delivery_tips,
    },
    "UberEats": {
        "tax": calculate_ubereats_tax,
        "discounts": calculate_ubereats_discounts,
    },
    "GrubHub": {
        "tax": calculate_grubhub_tax,
        "discounts": calculate_grubhub_discounts,
    },
    "EZCater": {
        "gross_sales": calculate_ezcater_gross_sales,
        "commissions_fees": calculate_ezcater_fees,
    },
}

# File naming pattern
FILE_PATTERN = r"^(Square|Otter|AppFront|Clover|DoorDash|UberEats|GrubHub|EZCater)_(\d{4}-\d{2}-\d{2})\.csv$"
