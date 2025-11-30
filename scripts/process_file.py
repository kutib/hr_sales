"""
Simple script to process CSV files.
Usage: python scripts/process_file.py <path_to_csv>
"""

import sys
import logging
from pathlib import Path

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.processing.pipeline import SimplePipeline

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

def main():
    if len(sys.argv) < 2:
        print("Usage: python scripts/process_file.py <path_to_csv>")
        print("\nExample:")
        print("  python scripts/process_file.py data/uploads/Otter/Otter 2024/OT_2024_01.csv")
        return 1
    
    file_path = Path(sys.argv[1])
    
    if not file_path.exists():
        print(f"Error: File not found: {file_path}")
        return 1
    
    print(f"\n{'='*80}")
    print(f"Processing: {file_path}")
    print('='*80)
    
    pipeline = SimplePipeline()
    stats = pipeline.process_file(file_path)
    
    print(f"\n{'='*80}")
    print("RESULTS")
    print('='*80)
    print(f"  File: {stats.get('file')}")
    print(f"  Records Read: {stats.get('records_read', 0)}")
    print(f"  Records Inserted: {stats.get('records_inserted', 0)}")
    print(f"  Records Rejected: {stats.get('records_rejected', 0)}")
    
    if 'error' in stats:
        print(f"\n  ERROR: {stats['error']}")
        return 1
    
    success_rate = (stats['records_inserted'] / stats['records_read'] * 100) if stats['records_read'] > 0 else 0
    print(f"\n  Success Rate: {success_rate:.1f}%")
    print('\n' + '='*80)
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
