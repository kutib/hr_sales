"""
Daily aggregation module for sales data.
Calculates daily summary statistics from master_sales tables.
"""

from datetime import datetime, date, timedelta
from typing import Optional, List, Dict
import logging

from ..database import get_db_connection, upsert_daily_summary
from ..config import settings

logger = logging.getLogger(__name__)


def calculate_daily_summary(
    target_date: Optional[date] = None,
    year: Optional[int] = None
) -> Dict:
    """
    Calculate daily summary for a specific date or entire year.
    
    Args:
        target_date: Specific date to aggregate (if None, aggregates all dates in year)
        year: Year to aggregate (defaults to current year)
    
    Returns:
        Statistics dict with counts of records aggregated
    """
    if year is None:
        year = datetime.now().year
    
    table_name = f"master_sales_{year}"
    
    logger.info(f"Calculating daily summary for year {year}" + 
                (f", date {target_date}" if target_date else ""))
    
    # Build WHERE clause
    where_clause = ""
    params = []
    if target_date:
        where_clause = "WHERE sales_date_local = ?"
        params.append(target_date.isoformat())
    
    # Aggregation query
    query = f"""
    SELECT 
        sales_date_local as summary_date,
        location_code,
        channel,
        is_direct_channel,
        COUNT(*) as transaction_count,
        SUM(gross_sales) as gross_sales_total,
        SUM(net_sales) as net_sales_total,
        SUM(tax) as tax_total,
        SUM(tips) as tips_total,
        SUM(discounts) as discounts_total,
        SUM(commissions_fees) as commissions_fees_total,
        AVG(gross_sales) as avg_order_value,
        SUM(CASE WHEN validation_flag IS NOT NULL AND validation_flag != '' THEN 1 ELSE 0 END) as flagged_count
    FROM {table_name}
    {where_clause}
    GROUP BY sales_date_local, location_code, channel, is_direct_channel
    ORDER BY sales_date_local, location_code, channel
    """
    
    stats = {
        'summaries_created': 0,
        'dates_processed': set(),
        'locations_processed': set()
    }
    
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            results = cursor.fetchall()
            
            for row in results:
                summary_data = {
                    'summary_date': row['summary_date'],
                    'location_code': row['location_code'],
                    'channel': row['channel'],
                    'is_direct_channel': row['is_direct_channel'],
                    'transaction_count': row['transaction_count'],
                    'gross_sales_total': row['gross_sales_total'],
                    'net_sales_total': row['net_sales_total'],
                    'tax_total': row['tax_total'],
                    'tips_total': row['tips_total'],
                    'discounts_total': row['discounts_total'],
                    'commissions_fees_total': row['commissions_fees_total'],
                    'avg_order_value': row['avg_order_value'],
                    'flagged_count': row['flagged_count']
                }
                
                upsert_daily_summary(summary_data)
                stats['summaries_created'] += 1
                stats['dates_processed'].add(row['summary_date'])
                stats['locations_processed'].add(row['location_code'])
        
        stats['dates_processed'] = len(stats['dates_processed'])
        stats['locations_processed'] = len(stats['locations_processed'])
        
        logger.info(f"Daily summary complete: {stats['summaries_created']} summaries created")
        return stats
        
    except Exception as e:
        logger.error(f"Error calculating daily summary: {e}", exc_info=True)
        raise


def refresh_daily_summary(days_back: int = 7) -> Dict:
    """
    Refresh daily summaries for the last N days.
    Useful for correcting data or handling late-arriving files.
    
    Args:
        days_back: Number of days to recalculate (default 7)
    
    Returns:
        Statistics dict
    """
    logger.info(f"Refreshing daily summary for last {days_back} days")
    
    today = date.today()
    all_stats = {
        'total_summaries': 0,
        'dates_processed': 0
    }
    
    for i in range(days_back):
        target_date = today - timedelta(days=i)
        year = target_date.year
        
        try:
            stats = calculate_daily_summary(target_date=target_date, year=year)
            all_stats['total_summaries'] += stats['summaries_created']
            all_stats['dates_processed'] += 1
        except Exception as e:
            logger.warning(f"Failed to refresh summary for {target_date}: {e}")
    
    logger.info(f"Refresh complete: {all_stats['total_summaries']} summaries across {all_stats['dates_processed']} dates")
    return all_stats


def get_summary_stats() -> Dict:
    """
    Get statistics about the daily_summary table.
    
    Returns:
        Dict with summary statistics
    """
    query = """
    SELECT 
        COUNT(*) as total_records,
        COUNT(DISTINCT summary_date) as unique_dates,
        COUNT(DISTINCT location_code) as unique_locations,
        COUNT(DISTINCT channel) as unique_channels,
        MIN(summary_date) as earliest_date,
        MAX(summary_date) as latest_date,
        SUM(transaction_count) as total_transactions,
        SUM(gross_sales_total) as total_gross_sales
    FROM daily_summary
    """
    
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(query)
        row = cursor.fetchone()
        
        return {
            'total_records': row['total_records'],
            'unique_dates': row['unique_dates'],
            'unique_locations': row['unique_locations'],
            'unique_channels': row['unique_channels'],
            'earliest_date': row['earliest_date'],
            'latest_date': row['latest_date'],
            'total_transactions': row['total_transactions'],
            'total_gross_sales': row['total_gross_sales']
        }
