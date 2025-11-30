"""
Parsers package initialization.
Auto-registers all available parsers.
"""

from .base_parser import BaseParser
from .otter_parser import OtterParser
from .ubereats_parser import UberEatsParser
from .grubhub_parser import GrubHubParser

# Parser registry - maps platform prefix to parser class
PARSER_REGISTRY = {
    'OT': OtterParser,
    'UE': UberEatsParser,
    'GH': GrubHubParser,
    # More parsers will be added as needed (DD, AF, SQ, EZ, CL)
}

def get_parser(prefix: str) -> BaseParser:
    """
    Get parser instance for a given platform prefix.
    
    Args:
        prefix: Platform prefix (e.g., 'OT', 'UE', 'GH')
    
    Returns:
        Parser instance
    
    Raises:
        ValueError: If no parser found for prefix
    """
    parser_class = PARSER_REGISTRY.get(prefix)
    if not parser_class:
        raise ValueError(f"No parser found for prefix: {prefix}")
    
    return parser_class()

def get_parser_by_platform(platform_name: str) -> BaseParser:
    """
    Get parser instance by platform name.
    
    Args:
        platform_name: Platform name (e.g., 'Otter', 'UberEats', 'GrubHub')
    
    Returns:
        Parser instance
    
    Raises:
        ValueError: If no parser found for platform
    """
    # Map platform names to prefixes
    platform_to_prefix = {
        'Otter': 'OT',
        'UberEats': 'UE',
        'GrubHub': 'GH',
        'DoorDash': 'DD',
        'AppFront': 'AF',
        'Square': 'SQ',
        'EZCater': 'EZ',
        'Clover': 'CL',
    }
    
    prefix = platform_to_prefix.get(platform_name)
    if not prefix:
        raise ValueError(f"Unknown platform: {platform_name}")
    
    return get_parser(prefix)

__all__ = [
    'BaseParser',
    'OtterParser',
    'UberEatsParser',
    'GrubHubParser',
    'PARSER_REGISTRY',
    'get_parser',
    'get_parser_by_platform',
]
