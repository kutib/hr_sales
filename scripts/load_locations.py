"""
Load locations from CSV file into database.
Usage: python scripts/load_locations.py [path_to_csv]
"""

import sys
import csv
from pathlib import Path

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.database import insert_location


def load_locations(csv_path: Path):
    """Load locations from CSV file into database."""
    
    print(f"Loading locations from: {csv_path}")
    
    if not csv_path.exists():
        print(f"Error: File not found: {csv_path}")
        return 1
    
    count = 0
    
    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        
        for row in reader:
            # Convert is_active to int
            row['is_active'] = int(row.get('is_active', 1))
            
            # Remove empty string values (use None instead)
            for key, value in list(row.items()):
                if value == '':
                    row[key] = None
            
            try:
                insert_location(row)
                count += 1
                print(f"  ✓ Loaded: {row['location_code']} - {row['location_name']}")
            except Exception as e:
                print(f"  ✗ Error loading {row.get('location_code')}: {e}")
    
    print(f"\n✓ Loaded {count} locations into database")
    return 0


def main():
    # Default path
    default_path = Path(__file__).parent.parent / "data" / "locations_template.csv"
    
    if len(sys.argv) > 1:
        csv_path = Path(sys.argv[1])
    else:
        csv_path = default_path
    
    print("="*80)
    print("LOCATION LOADER")
    print("="*80 + "\n")
    
    result = load_locations(csv_path)
    
    print("\n" + "="*80)
    
    return result


if __name__ == "__main__":
    sys.exit(main())
