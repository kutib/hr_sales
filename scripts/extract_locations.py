"""
Extract unique store names from CSV files to create location master template.
Scans all CSV files and generates a locations template CSV.
"""

import sys
import csv
from pathlib import Path
from collections import defaultdict

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.utils.directory_utils import scan_for_csv_files


def extract_store_names():
    """Extract unique store names from all CSV files."""
    
    base_dir = Path(__file__).parent.parent / "data" / "uploads"
    
    print(f"Scanning CSV files in: {base_dir}\n")
    
    # Platform-specific store name columns
    store_name_columns = {
        'Otter': 'Store Name',
        'UberEats': 'Store name as per Uber Eats manager',
        'GrubHub': 'store_name'
    }
    
    # Collect store names by platform
    platform_stores = defaultdict(set)
    all_stores = set()
    
    # Scan for CSV files
    csv_files = scan_for_csv_files(base_dir)
    
    print(f"Found {len(csv_files)} CSV files\n")
    
    for file_path, supplier, year, month in csv_files:
        print(f"Processing: {file_path.name}")
        
        store_col = store_name_columns.get(supplier)
        if not store_col:
            print(f"  ⚠️  Unknown platform: {supplier}")
            continue
        
        try:
            with open(file_path, 'r', encoding='utf-8-sig') as f:
                reader = csv.DictReader(f)
                
                for row in reader:
                    store_name = row.get(store_col, '').strip()
                    if store_name:
                        platform_stores[supplier].add(store_name)
                        all_stores.add(store_name)
        
        except Exception as e:
            print(f"  ✗ Error: {e}")
    
    return platform_stores, all_stores


def create_locations_template(platform_stores, all_stores):
    """Create locations template CSV file."""
    
    output_file = Path(__file__).parent.parent / "data" / "locations_template.csv"
    
    # Deduplicate and normalize store names
    # Try to find the canonical name for each location
    unique_locations = {}
    
    for store_name in sorted(all_stores):
        # Simple normalization - extract base name
        # E.g., "Hummus Republic - Atlanta" -> base location
        base_name = store_name.split(' - ')[0] if ' - ' in store_name else store_name
        
        if base_name not in unique_locations:
            unique_locations[base_name] = {
                'location_name': store_name,
                'otter_name': None,
                'ubereats_name': None,
                'grubhub_name': None,
            }
        
        # Map to platform-specific field
        for platform, names in platform_stores.items():
            if store_name in names:
                if platform == 'Otter':
                    unique_locations[base_name]['otter_name'] = store_name
                elif platform == 'UberEats':
                    unique_locations[base_name]['ubereats_name'] = store_name
                elif platform == 'GrubHub':
                    unique_locations[base_name]['grubhub_name'] = store_name
    
    print(f"\n{'='*80}")
    print("RESULTS")
    print('='*80)
    print(f"\nTotal unique locations found: {len(unique_locations)}")
    print(f"\nBy platform:")
    for platform, names in platform_stores.items():
        print(f"  {platform}: {len(names)} unique stores")
    
    # Write to CSV
    with open(output_file, 'w', newline='', encoding='utf-8') as f:
        fieldnames = [
            'location_code',
            'location_name',
            'state',
            'timezone',
            'is_active',
            'otter_name',
            'clover_name',
            'square_name',
            'appfront_name',
            'doordash_name',
            'ubereats_name',
            'grubhub_name',
            'ezcater_name'
        ]
        
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        
        # Write each location
        for idx, (base_name, location_data) in enumerate(sorted(unique_locations.items()), start=1):
            row = {
                'location_code': f'LOC{idx:03d}',  # LOC001, LOC002, etc.
                'location_name': location_data['location_name'],
                'state': 'CA',  # Default - user should update
                'timezone': 'America/Los_Angeles',  # Default - user should update
                'is_active': '1',
                'otter_name': location_data.get('otter_name', ''),
                'clover_name': '',
                'square_name': '',
                'appfront_name': '',
                'doordash_name': '',
                'ubereats_name': location_data.get('ubereats_name', ''),
                'grubhub_name': location_data.get('grubhub_name', ''),
                'ezcater_name': ''
            }
            writer.writerow(row)
    
    print(f"\n✓ Template created: {output_file}")
    print(f"\nNext steps:")
    print(f"  1. Review {output_file}")
    print(f"  2. Update location_code, location_name, state, timezone as needed")
    print(f"  3. Add any missing platform-specific names")
    print(f"  4. Run: python scripts/load_locations.py")
    
    return output_file


def main():
    print("="*80)
    print("LOCATION EXTRACTOR")
    print("="*80)
    
    platform_stores, all_stores = extract_store_names()
    
    if not all_stores:
        print("\n✗ No store names found!")
        return 1
    
    template_file = create_locations_template(platform_stores, all_stores)
    
    print("\n" + "="*80)
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
