"""
Deduplication checker for detecting duplicate orders.
Checks against existing database records.
"""

from typing import Dict, Set, Optional
import logging

from ..database import check_duplicate_order, check_existing_orders

logger = logging.getLogger(__name__)


class Deduplicator:
    """
    Checks for duplicate orders before insertion.
    Maintains in-memory cache of current batch for performance.
    """
    
    def __init__(self):
        # Cache for current processing batch (channel+order_id -> True)
        self.batch_cache: Set[tuple] = set()
        # Pre-fetched duplicates from DB
        self.db_duplicates: Set[tuple] = set()
    
    def load_db_duplicates(self, channel: str, order_ids: list, year: int):
        """
        Pre-load existing duplicates from DB for a batch of orders.
        This avoids individual DB queries for each record.
        """
        existing_ids = check_existing_orders(channel, order_ids, year)
        for order_id in existing_ids:
            self.db_duplicates.add((channel, order_id))
            
    def is_duplicate(
        self,
        channel: str,
        order_id: str,
        year: int,
        check_db: bool = True
    ) -> bool:
        """
        Check if an order is a duplicate.
        
        Args:
            channel: Platform channel
            order_id: Order ID
            year: Year for partitioned table
            check_db: Whether to check database (set False for batch processing)
        
        Returns:
            True if duplicate exists
        """
        key = (channel, order_id)
        
        # 1. Check batch cache first (current processing session)
        if key in self.batch_cache:
            # logger.debug(f"Duplicate found in batch cache: {channel}/{order_id}")
            return True
            
        # 2. Check pre-loaded DB duplicates
        if key in self.db_duplicates:
            return True
        
        # 3. Check database directly if requested (slow fallback)
        if check_db:
            if check_duplicate_order(channel, order_id, year):
                # logger.debug(f"Duplicate found in database: {channel}/{order_id}")
                self.db_duplicates.add(key)
                return True
        
        # Not a duplicate
        self.batch_cache.add(key)
        return False
    
    def clear_cache(self):
        """Clear the batch cache (call between processing runs)."""
        self.batch_cache.clear()
        self.db_duplicates.clear()
        # logger.debug("Batch cache cleared")
    
    def get_cache_size(self) -> int:
        """Get number of items in batch cache."""
        return len(self.batch_cache)
