"""
Location mapper for matching store names to standardized location codes.
Loads location master data and provides fuzzy matching capabilities.
"""

from typing import Dict, Optional, List
import logging
from difflib import get_close_matches

from ..database import get_all_locations

logger = logging.getLogger(__name__)


class LocationMapper:
    """
    Maps platform-specific store names to standardized location codes.
    Caches location data for performance.
    """
    
    def __init__(self):
        self.locations: List[Dict] = []
        self.location_map: Dict[str, Dict] = {}  # location_code -> full location record
        self.name_to_code: Dict[str, str] = {}   # normalized name -> location_code
        
        # Platform-specific name mappings
        self.platform_mappings: Dict[str, Dict[str, str]] = {}  # platform -> {name -> location_code}
        
        self._load_locations()
    
    def _load_locations(self):
        """Load location master data from database."""
        logger.info("Loading location master data...")
        
        self.locations = get_all_locations()
        
        if not self.locations:
            logger.warning("No locations found in database! Location mapping will fail.")
            return
        
        # Build lookup maps
        for loc in self.locations:
            location_code = loc['location_code']
            self.location_map[location_code] = loc
            
            # Standard name mapping
            standard_name = self._normalize_name(loc['location_name'])
            self.name_to_code[standard_name] = location_code
            
            # Platform-specific mappings
            platforms = {
                'Otter': 'otter_name',
                'UberEats': 'ubereats_name',
                'GrubHub': 'grubhub_name',
                'DoorDash': 'doordash_name',
                'AppFront': 'appfront_name',
                'Square': 'square_name',
                'EZCater': 'ezcater_name',
                'Clover': 'clover_name',
            }
            
            for platform, field in platforms.items():
                if platform not in self.platform_mappings:
                    self.platform_mappings[platform] = {}
                
                platform_name = loc.get(field)
                if platform_name:
                    normalized = self._normalize_name(platform_name)
                    self.platform_mappings[platform][normalized] = location_code
        
        logger.info(f"Loaded {len(self.locations)} locations")
    
    def _normalize_name(self, name: str) -> str:
        """
        Normalize a location name for matching.
        Lowercases and removes extra whitespace.
        """
        if not name:
            return ''
        return ' '.join(name.lower().strip().split())
    
    def map_location(
        self,
        store_name: str,
        platform: str = None,
        fuzzy_threshold: float = 0.8
    ) -> Optional[Dict]:
        """
        Map a store name to a location record.
        
        Args:
            store_name: Store name from CSV
            platform: Platform name (e.g., 'Otter', 'UberEats')
            fuzzy_threshold: Minimum similarity score for fuzzy matching (0.0-1.0)
        
        Returns:
            Location record dict with location_code and location_name, or None if not found
        """
        if not store_name:
            return None
        
        normalized_name = self._normalize_name(store_name)
        
        # 1. Try exact match with platform-specific mapping first
        if platform and platform in self.platform_mappings:
            location_code = self.platform_mappings[platform].get(normalized_name)
            if location_code:
                loc = self.location_map[location_code]
                return {
                    'location_code': loc['location_code'],
                    'location_name': loc['location_name'],
                    'timezone': loc.get('timezone', 'America/Los_Angeles'),
                    'match_type': 'exact_platform'
                }
        
        # 2. Try exact match with standard name
        location_code = self.name_to_code.get(normalized_name)
        if location_code:
            loc = self.location_map[location_code]
            return {
                'location_code': loc['location_code'],
                'location_name': loc['location_name'],
                'timezone': loc.get('timezone', 'America/Los_Angeles'),
                'match_type': 'exact_standard'
            }
        
        # 3. Try fuzzy matching (only if enabled)
        if fuzzy_threshold > 0:
            # Get all possible names to match against
            all_names = list(self.name_to_code.keys())
            
            # Add platform-specific names if platform specified
            if platform and platform in self.platform_mappings:
                all_names.extend(self.platform_mappings[platform].keys())
            
            # Find close matches
            matches = get_close_matches(normalized_name, all_names, n=1, cutoff=fuzzy_threshold)
            
            if matches:
                matched_name = matches[0]
                
                # Find location code for the matched name
                if platform and matched_name in self.platform_mappings.get(platform, {}):
                    location_code = self.platform_mappings[platform][matched_name]
                else:
                    location_code = self.name_to_code.get(matched_name)
                
                if location_code:
                    loc = self.location_map[location_code]
                    logger.info(f"Fuzzy matched '{store_name}' to '{loc['location_name']}'")
                    return {
                        'location_code': loc['location_code'],
                        'location_name': loc['location_name'],
                        'timezone': loc.get('timezone', 'America/Los_Angeles'),
                        'match_type': 'fuzzy',
                        'matched_to': matched_name
                    }
        
        # No match found
        logger.warning(f"Could not map location: '{store_name}' (platform: {platform})")
        return None
    
    def get_location_by_code(self, location_code: str) -> Optional[Dict]:
        """
        Get location record by location code.
        
        Args:
            location_code: Location code
        
        Returns:
            Location record dict or None
        """
        return self.location_map.get(location_code)
    
    def reload(self):
        """Reload location data from database."""
        self.locations = []
        self.location_map = {}
        self.name_to_code = {}
        self.platform_mappings = {}
        self._load_locations()
    
    def get_stats(self) -> Dict:
        """Get statistics about loaded locations."""
        platform_counts = {
            platform: len(mappings)
            for platform, mappings in self.platform_mappings.items()
        }
        
        return {
            'total_locations': len(self.locations),
            'active_locations': sum(1 for loc in self.locations if loc.get('is_active')),
            'platform_mappings': platform_counts
        }


# Global instance for caching
_location_mapper_instance: Optional[LocationMapper] = None


def get_location_mapper() -> LocationMapper:
    """
    Get the global LocationMapper instance.
    Lazily creates and caches the instance.
    
    Returns:
        LocationMapper instance
    """
    global _location_mapper_instance
    
    if _location_mapper_instance is None:
        _location_mapper_instance = LocationMapper()
    
    return _location_mapper_instance
