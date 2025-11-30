"""
Test script for CSV parsers.
Tests Otter, UberEats, and GrubHub parsers with real data files.
"""

import sys
from pathlib import Path

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.parsers import get_parser


def test_parser(prefix: str, file_path: Path):
    """Test a parser with a real CSV file."""
    print(f"\n{'='*80}")
    print(f"Testing {prefix} Parser: {file_path.name}")
    print('='*80)
    
    try:
        parser = get_parser(prefix)
        records = parser.parse_file(file_path)
        
        print(f"✓ Successfully parsed {len(records)} records")
        
        # Show first record details
        if records:
            first = records[0]
            print(f"\nFirst Record:")
            print(f"  Channel: {first.get('channel')}")
            print(f"  Order ID: {first.get('order_id')}")
            print(f"  Date: {first.get('sales_date_local')}")
            print(f"  Gross Sales: ${first.get('gross_sales', 0):.2f}")
            print(f"  Routing: {first.get('_routing_table')}")
            
            # Count routing destinations
            master_count = sum(1 for r in records if r.get('_routing_table') == 'master_sales')
            recon_count = sum(1 for r in records if r.get('_routing_table') == 'otter_reconciliation')
            error_count = sum(1 for r in records if '_error' in r)
            
            print(f"\nRouting Summary:")
            print(f"  → master_sales: {master_count}")
            print(f"  → otter_reconciliation: {recon_count}")
            print(f"  → errors: {error_count}")
        
        return True
        
    except Exception as e:
        print(f"✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    base_dir = Path(__file__).parent.parent / "data" / "uploads"
    
    tests = [
        ('OT', base_dir / "Otter" / "Otter 2024" / "OT_2024_01.csv"),
        ('UE', base_dir / "UberEats" / "UberEats 2024" / "UE_2024_01.csv"),
        ('GH', base_dir / "GrubHub" / "GrubHub 2025" / "GH_2025_01.csv"),
    ]
    
    results = []
    for prefix, file_path in tests:
        if file_path.exists():
            success = test_parser(prefix, file_path)
            results.append((prefix, success))
        else:
            print(f"\n✗ File not found: {file_path}")
            results.append((prefix, False))
    
    # Summary
    print(f"\n{'='*80}")
    print("SUMMARY")
    print('='*80)
    for prefix, success in results:
        status = "✓ PASS" if success else "✗ FAIL"
        print(f"  {prefix} Parser: {status}")
    
    all_passed = all(success for _, success in results)
    print(f"\nOverall: {'✓ ALL TESTS PASSED' if all_passed else '✗ SOME TESTS FAILED'}")
    
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
