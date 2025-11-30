"""
Configuration for platform-specific file naming and directory structure.
Extends base settings with hierarchical directory support.
"""

from pathlib import Path
from src.config.settings import UPLOADS_DIR, EXPECTED_PLATFORMS

# Platform name to file prefix mapping
PLATFORM_PREFIXES = {
    "DoorDash": "DD",
    "AppFront": "AF",
    "Square": "SQ",
    "Otter": "OT",
    "UberEats": "UE",
    "GrubHub": "GH",
    "EZCater": "EZ",
    "Clover": "CL",
}

# Reverse mapping: prefix to platform name
PREFIX_TO_PLATFORM = {v: k for k, v in PLATFORM_PREFIXES.items()}

# Years to support (can be extended as needed)
SUPPORTED_YEARS = [2024, 2025, 2026]


def get_platform_upload_dir(platform: str, year: int) -> Path:
    """
    Get the upload directory for a specific platform and year.
    
    Args:
        platform: Platform name (e.g., 'DoorDash')
        year: Year (e.g., 2024)
    
    Returns:
        Path to the platform/year directory
    
    Example:
        >>> get_platform_upload_dir('DoorDash', 2024)
        Path('data/uploads/DoorDash/DoorDash 2024')
    """
    return UPLOADS_DIR / platform / f"{platform} {year}"


def ensure_platform_directories():
    """
    Create all platform/year directories for expected platforms.
    Called during initialization to ensure directory structure exists.
    """
    for platform in EXPECTED_PLATFORMS:
        for year in SUPPORTED_YEARS:
            platform_dir = get_platform_upload_dir(platform, year)
            platform_dir.mkdir(parents=True, exist_ok=True)
