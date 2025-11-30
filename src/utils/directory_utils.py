"""
Utility functions for managing hierarchical data directory structure.

This module provides utilities to create and manage the supplier/year directory
structure used for organizing CSV data files.

Directory Structure:
    uploads/
    \u251c\u2500\u2500 {Supplier}/
    \u2502   \u251c\u2500\u2500 {Supplier YYYY}/
    \u2502   \u2502   \u251c\u2500\u2500 {PREFIX}_{YYYY}_{MM}.csv
    \u2502   \u2502   \u2514\u2500\u2500 ...
    \u2502   \u2514\u2500\u2500 {Supplier YYYY+1}/
    \u2502       \u2514\u2500\u2500 ...
    \u2514\u2500\u2500 ...

Example:
    uploads/DoorDash/DoorDash 2024/DD_2024_01.csv
"""

from pathlib import Path
from typing import List, Tuple
import re

# Platform name to prefix mapping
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

# Reverse mapping for lookup
PREFIX_TO_PLATFORM = {v: k for k, v in PLATFORM_PREFIXES.items()}


def get_supplier_directory(base_dir: Path, supplier: str, year: int) -> Path:
    """
    Get the directory path for a specific supplier and year.
    
    Args:
        base_dir: Base uploads directory path
        supplier: Supplier name (e.g., 'DoorDash', 'AppFront')
        year: Year (e.g., 2024, 2025)
    
    Returns:
        Path object for the supplier/year directory
        
    Example:
        >>> get_supplier_directory(Path('data/uploads'), 'DoorDash', 2024)
        Path('data/uploads/DoorDash/DoorDash 2024')
    """
    return base_dir / supplier / f"{supplier} {year}"


def create_supplier_directory(base_dir: Path, supplier: str, year: int) -> Path:
    """
    Create the directory structure for a supplier and year if it doesn't exist.
    
    Args:
        base_dir: Base uploads directory path
        supplier: Supplier name (e.g., 'DoorDash', 'AppFront')
        year: Year (e.g., 2024, 2025)
    
    Returns:
        Path object for the created directory
    """
    supplier_dir = get_supplier_directory(base_dir, supplier, year)
    supplier_dir.mkdir(parents=True, exist_ok=True)
    return supplier_dir


def get_expected_filename(supplier: str, year: int, month: int) -> str:
    """
    Generate the expected filename for a given supplier, year, and month.
    
    Args:
        supplier: Supplier name (e.g., 'DoorDash', 'AppFront')
        year: Year (e.g., 2024, 2025)
        month: Month (1-12)
    
    Returns:
        Filename string
        
    Example:
        >>> get_expected_filename('DoorDash', 2024, 1)
        'DD_2024_01.csv'
    """
    prefix = PLATFORM_PREFIXES.get(supplier)
    if not prefix:
        raise ValueError(f"Unknown supplier: {supplier}")
    
    return f"{prefix}_{year}_{month:02d}.csv"


def parse_filename(filename: str) -> Tuple[str, int, int]:
    """
    Parse a CSV filename to extract supplier, year, and month.
    
    Args:
        filename: CSV filename (e.g., 'DD_2024_01.csv')
    
    Returns:
        Tuple of (supplier_name, year, month)
        
    Raises:
        ValueError: If filename doesn't match expected pattern
        
    Example:
        >>> parse_filename('DD_2024_01.csv')
        ('DoorDash', 2024, 1)
    """
    pattern = r'^([A-Z]{2})_(\d{4})_(\d{2})\.csv$'
    match = re.match(pattern, filename)
    
    if not match:
        raise ValueError(f"Invalid filename format: {filename}")
    
    prefix, year_str, month_str = match.groups()
    
    supplier = PREFIX_TO_PLATFORM.get(prefix)
    if not supplier:
        raise ValueError(f"Unknown prefix: {prefix}")
    
    year = int(year_str)
    month = int(month_str)
    
    if not (1 <= month <= 12):
        raise ValueError(f"Invalid month: {month}")
    
    return supplier, year, month


def scan_for_csv_files(base_dir: Path) -> List[Tuple[Path, str, int, int]]:
    """
    Recursively scan for CSV files in the hierarchical directory structure.
    
    Args:
        base_dir: Base uploads directory path
    
    Returns:
        List of tuples: (file_path, supplier_name, year, month)
        
    Example:
        >>> files = scan_for_csv_files(Path('data/uploads'))
        >>> for path, supplier, year, month in files:
        ...     print(f"{supplier} {year}-{month:02d}: {path}")
    """
    csv_files = []
    
    # Pattern: uploads/{Supplier}/{Supplier YYYY}/*.csv
    for supplier_dir in base_dir.iterdir():
        if not supplier_dir.is_dir():
            continue
            
        supplier_name = supplier_dir.name
        
        # Check if this is a known supplier
        if supplier_name not in PLATFORM_PREFIXES:
            continue
        
        # Scan year subdirectories
        for year_dir in supplier_dir.iterdir():
            if not year_dir.is_dir():
                continue
            
            # Extract year from directory name (e.g., "DoorDash 2024" -> 2024)
            year_match = re.search(r'\b(\d{4})\b', year_dir.name)
            if not year_match:
                continue
            
            year = int(year_match.group(1))
            
            # Scan for CSV files
            for csv_file in year_dir.glob('*.csv'):
                try:
                    parsed_supplier, parsed_year, month = parse_filename(csv_file.name)
                    
                    # Validate consistency
                    if parsed_supplier == supplier_name and parsed_year == year:
                        csv_files.append((csv_file, supplier_name, year, month))
                except ValueError:
                    # Skip files that don't match the expected pattern
                    continue
    
    return sorted(csv_files, key=lambda x: (x[1], x[2], x[3]))


def initialize_directory_structure(base_dir: Path, suppliers: List[str], years: List[int]) -> None:
    """
    Initialize the complete directory structure for all suppliers and years.
    
    Args:
        base_dir: Base uploads directory path
        suppliers: List of supplier names
        years: List of years to create
        
    Example:
        >>> initialize_directory_structure(
        ...     Path('data/uploads'),
        ...     ['DoorDash', 'AppFront', 'Square'],
        ...     [2024, 2025]
        ... )
    """
    for supplier in suppliers:
        for year in years:
            create_supplier_directory(base_dir, supplier, year)


if __name__ == "__main__":
    # Example usage
    from pathlib import Path
    
    # Initialize structure
    base = Path("data/uploads")
    initialize_directory_structure(
        base,
        ["DoorDash", "AppFront", "Square", "Otter", "UberEats", "GrubHub", "EZCater"],
        [2024, 2025]
    )
    
    print("Directory structure created successfully!")
    
    # Demo file scanning
    print("\nScanning for CSV files...")
    files = scan_for_csv_files(base)
    for path, supplier, year, month in files:
        print(f"  {supplier} {year}-{month:02d}: {path}")
