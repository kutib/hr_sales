"""
Processing package initialization.
"""

from .location_mapper import LocationMapper, get_location_mapper
from .deduplicator import Deduplicator
from .pipeline import SimplePipeline

__all__ = [
    'LocationMapper',
    'get_location_mapper',
    'Deduplicator',
    'SimplePipeline',
]
