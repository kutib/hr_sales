"""
Validate location template and show what store names were found in CSVs.
Helps identify mapping issues.
"""

import sys
import csv
from pathlib import Path
from collections import defaultdict

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent.parent))


def main():
    locations_file = Path(__file__).parent.parent / "data" / "locations_template.csv"
    
    print("="*80)
    print("LOCATION TEMPLATE REVIEW")
    print("="*80)
    
    if not locations_file.exists():
        print(f"Error: {locations_file} not found")
        return 1
    
    # Read locations
    with open(locations_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        locations = list(reader)
    
    print(f"\nFound {len(locations)} locations in template\n")
    
    # Group by which platforms have names
    platforms = ['otter_name', 'ubereats_name', 'grubhub_name']
    
    for loc in locations:
        print(f"\n{loc['location_code']}: {loc['location_name']}")
        print(f"  State: {loc['state']}, Timezone: {loc['timezone']}")
        print("  Platform-specific names:")
        
        for platform in platforms:
            value = loc.get(platform, '')
            status = "✓" if value else "✗"
            print(f"    {status} {platform:15s}: {value or '(missing)'}")
    
    # Summary
    print("\n" + "="*80)
    print("SUMMARY")
    print("="*80)
    
    for platform in platforms:
        count = sum(1 for loc in locations if loc.get(platform))
        print(f"  {platform:15s}: {count}/{len(locations)} locations have names")
    
    # Check for issues
    print("\n" + "="*80)
    print("POTENTIAL ISSUES")
    print("="*80)
    
    issues = []
    
    # Check for locations without any platform names
    for loc in locations:
        has_platform = any(loc.get(p) for p in platforms)
        if not has_platform:
            issues.append(f"  ✗ {loc['location_code']} has no platform-specific names")
    
    # Check for default values
    for loc in locations:
        if loc['state'] == 'CA':
            issues.append(f"  ⚠  {loc['location_code']} has default state (CA)")
    
    if issues:
        for issue in issues[:10]:  # Show first 10
            print(issue)
        if len(issues) > 10:
            print(f"  ... and {len(issues)-10} more")
    else:
        print("  ✓ No obvious issues found")
    
    print("\n" + "="*80)
    print("\nNext steps:")
    print("  1. Edit data/locations_template.csv to fix any issues")
    print("  2. Ensure platform-specific names match EXACTLY what's in your CSVs")
    print("  3. Update state and timezone for each location")
    print("  4. Run: python scripts/load_locations.py (to reload)")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
