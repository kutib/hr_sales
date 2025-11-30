"""
Verify uploaded CSV files are in the correct locations.
Lists all CSV files found and validates their naming convention.
"""

from pathlib import Path
import sys

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.utils.directory_utils import scan_for_csv_files

def main():
    base_dir = Path(__file__).parent.parent / "data" / "uploads"
    
    print("Scanning for CSV files...")
    print(f"Base directory: {base_dir}\n")
    
    files = scan_for_csv_files(base_dir)
    
    if not files:
        print("⚠️  No CSV files found!")
        print("\nPlease upload your CSV files to the appropriate directories:")
        print("  Format: data/uploads/{Supplier}/{Supplier YYYY}/{PREFIX}_{YYYY}_{MM}.csv")
        print("  Example: data/uploads/DoorDash/DoorDash 2024/DD_2024_01.csv")
        return
    
    # Group by supplier and year
    by_supplier = {}
    for path, supplier, year, month in files:
        key = (supplier, year)
        if key not in by_supplier:
            by_supplier[key] = []
        by_supplier[key].append((month, path))
    
    print(f"✓ Found {len(files)} CSV files\n")
    print("=" * 80)
    
    for (supplier, year), months in sorted(by_supplier.items()):
        print(f"\n{supplier} {year}: {len(months)} files")
        print("-" * 40)
        for month, path in sorted(months):
            rel_path = path.relative_to(base_dir.parent)
            print(f"  ✓ Month {month:02d}: {rel_path}")
    
    print("\n" + "=" * 80)
    print(f"\nTotal: {len(files)} files across {len(by_supplier)} supplier/year combinations")
    print("\nFiles are ready for processing! ✓")

if __name__ == "__main__":
    main()
