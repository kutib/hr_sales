"""
Batch process all CSV files.
Processes all files in the uploads directory.
"""

import sys
from pathlib import Path
from datetime import datetime
import json

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.utils.directory_utils import scan_for_csv_files
from src.processing.pipeline import SimplePipeline


def main():
    base_dir = Path(__file__).parent.parent / "data" / "uploads"
    
    print("="*80)
    print("BATCH FILE PROCESSOR")
    print("="*80)
    print(f"\nScanning: {base_dir}\n")
    
    # Find all CSV files
    csv_files = scan_for_csv_files(base_dir)
    
    if not csv_files:
        print("No CSV files found!")
        return 1
    
    print(f"Found {len(csv_files)} CSV files to process\n")
    
    # Initialize pipeline
    pipeline = SimplePipeline()
    
    # Track overall statistics
    overall_stats = {
        'files_processed': 0,
        'files_failed': 0,
        'total_records_read': 0,
        'total_records_inserted': 0,
        'total_records_rejected': 0,
        'start_time': datetime.now().isoformat()
    }
    
    file_results = []
    
    # Process each file
    for idx, (file_path, supplier, year, month) in enumerate(csv_files, 1):
        progress_pct = (idx / len(csv_files)) * 100
        print(f"\n[{idx}/{len(csv_files)} - {progress_pct:.1f}%] Processing: {file_path.name}")
        print("-" * 80)
        
        try:
            stats = pipeline.process_file(file_path)
            
            # Update overall stats
            overall_stats['files_processed'] += 1
            overall_stats['total_records_read'] += stats.get('records_read', 0)
            overall_stats['total_records_inserted'] += stats.get('records_inserted', 0)
            overall_stats['total_records_rejected'] += stats.get('records_rejected', 0)
            
            # Print file results
            print(f"  Records Read: {stats.get('records_read', 0)}")
            print(f"  Records Inserted: {stats.get('records_inserted', 0)}")
            print(f"  Records Rejected: {stats.get('records_rejected', 0)}")
            
            if 'error' in stats:
                print(f"  ERROR: {stats['error']}")
                overall_stats['files_failed'] += 1
                stats['status'] = 'FAILED'
            else:
                success_rate = (stats['records_inserted'] / stats['records_read'] * 100) if stats['records_read'] > 0 else 0
                print(f"  Success Rate: {success_rate:.1f}%")
                stats['status'] = 'SUCCESS'
            
            file_results.append(stats)
            
        except Exception as e:
            print(f"  ✗ EXCEPTION: {e}")
            overall_stats['files_failed'] += 1
            file_results.append({
                'file': file_path.name,
                'status': 'EXCEPTION',
                'error': str(e)
            })
    
    # Final summary
    overall_stats['end_time'] = datetime.now().isoformat()
    
    print("\n" + "="*80)
    print("FINAL SUMMARY")
    print("="*80)
    print(f"\nFiles Processed: {overall_stats['files_processed']}/{len(csv_files)}")
    print(f"Files Failed: {overall_stats['files_failed']}")
    print(f"\nTotal Records Read: {overall_stats['total_records_read']:,}")
    print(f"Total Records Inserted: {overall_stats['total_records_inserted']:,}")
    print(f"Total Records Rejected: {overall_stats['total_records_rejected']:,}")
    
    if overall_stats['total_records_read'] > 0:
        overall_success = (overall_stats['total_records_inserted'] / overall_stats['total_records_read'] * 100)
        print(f"\nOverall Success Rate: {overall_success:.1f}%")
    
    # Save detailed results to JSON
    results_file = Path(__file__).parent.parent / "data" / "batch_processing_results.json"
    with open(results_file, 'w') as f:
        json.dump({
            'overall_stats': overall_stats,
            'file_results': file_results
        }, f, indent=2)
    
    print(f"\n✓ Detailed results saved to: {results_file}")
    print("\n" + "="*80)
    
    return 0 if overall_stats['files_failed'] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
