"""
Main daily job orchestrator.
Runs the complete ETL workflow: file processing + aggregation.
"""

import sys
from pathlib import Path
from datetime import datetime
import json
import logging

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.utils.directory_utils import scan_for_csv_files
from src.processing.pipeline import SimplePipeline
from src.aggregation import calculate_daily_summary, get_summary_stats
from src.config import settings

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(settings.LOG_FILE),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


def main():
    """Run the complete daily ETL workflow."""
    print("=" * 80)
    print("HUMMUS REPUBLIC - DAILY ETL PIPELINE")
    print("=" * 80)
    print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    
    start_time = datetime.now()
    base_dir = Path(__file__).parent.parent / "data" / "uploads"
    
    overall_stats = {
        'start_time': start_time.isoformat(),
        'files_processed': 0,
        'files_failed': 0,
        'total_records_read': 0,
        'total_records_inserted': 0,
        'total_records_rejected': 0,
        'aggregation_stats': {},
        'summary_stats': {}
    }
    
    # ========== STAGE 1: FILE PROCESSING ==========
    print("\n" + "=" * 80)
    print("STAGE 1: FILE PROCESSING")
    print("=" * 80)
    print(f"\nScanning: {base_dir}\n")
    
    # Find all CSV files
    csv_files = scan_for_csv_files(base_dir)
    
    if not csv_files:
        print("⚠️  No CSV files found to process!")
        return 0
    
    print(f"Found {len(csv_files)} CSV files to process\n")
    
    # Initialize pipeline
    pipeline = SimplePipeline()
    file_results = []
    
    # Process each file
    for idx, (file_path, supplier, year, month) in enumerate(csv_files, 1):
        progress_pct = (idx / len(csv_files)) * 100
        print(f"\n[{idx}/{len(csv_files)} - {progress_pct:.1f}%] Processing: {file_path.name}")
        print("-" * 80)
        
        try:
            stats = pipeline.process_file(file_path)
            
            # Update overall stats
            overall_stats['total_records_read'] += stats.get('records_read', 0)
            overall_stats['total_records_inserted'] += stats.get('records_inserted', 0)
            overall_stats['total_records_rejected'] += stats.get('records_rejected', 0)
            
            # Print file results
            print(f"  Records Read: {stats.get('records_read', 0)}")
            print(f"  Records Inserted: {stats.get('records_inserted', 0)}")
            print(f"  Records Rejected: {stats.get('records_rejected', 0)}")
            
            if 'error' in stats:
                print(f"  ✗ ERROR: {stats['error']}")
                overall_stats['files_failed'] += 1
                stats['status'] = 'FAILED'
            else:
                overall_stats['files_processed'] += 1
                success_rate = (stats['records_inserted'] / stats['records_read'] * 100) if stats['records_read'] > 0 else 0
                print(f"  ✓ Success Rate: {success_rate:.1f}%")
                stats['status'] = 'SUCCESS'
            
            file_results.append(stats)
            
        except Exception as e:
            logger.error(f"Exception processing {file_path.name}: {e}", exc_info=True)
            print(f"  ✗ EXCEPTION: {e}")
            overall_stats['files_failed'] += 1
            file_results.append({
                'file': file_path.name,
                'status': 'EXCEPTION',
                'error': str(e)
            })
    
    # ========== STAGE 2: DAILY AGGREGATION ==========
    print("\n" + "=" * 80)
    print("STAGE 2: DAILY AGGREGATION")
    print("=" * 80)
    
    try:
        print("\nCalculating daily summaries...")
        current_year = datetime.now().year
        agg_stats = calculate_daily_summary(year=current_year)
        
        print(f"✓ Created {agg_stats['summaries_created']} daily summaries")
        print(f"  Dates processed: {agg_stats['dates_processed']}")
        print(f"  Locations processed: {agg_stats['locations_processed']}")
        
        overall_stats['aggregation_stats'] = agg_stats
        
        # Get summary table stats
        summary_stats = get_summary_stats()
        print(f"\n✓ Daily Summary Table Statistics:")
        print(f"  Total records: {summary_stats['total_records']}")
        print(f"  Date range: {summary_stats['earliest_date']} to {summary_stats['latest_date']}")
        print(f"  Total transactions: {summary_stats['total_transactions']:,}")
        print(f"  Total gross sales: ${summary_stats['total_gross_sales']:,.2f}")
        
        overall_stats['summary_stats'] = summary_stats
        
    except Exception as e:
        logger.error(f"Error during aggregation: {e}", exc_info=True)
        print(f"✗ Aggregation failed: {e}")
        overall_stats['aggregation_stats'] = {'error': str(e)}
    
    # ========== FINAL SUMMARY ==========
    end_time = datetime.now()
    overall_stats['end_time'] = end_time.isoformat()
    overall_stats['duration_seconds'] = (end_time - start_time).total_seconds()
    
    print("\n" + "=" * 80)
    print("FINAL SUMMARY")
    print("=" * 80)
    print(f"\nExecution Time: {overall_stats['duration_seconds']:.1f} seconds")
    print(f"\nFiles Processed: {overall_stats['files_processed']}/{len(csv_files)}")
    print(f"Files Failed: {overall_stats['files_failed']}")
    print(f"\nTotal Records Read: {overall_stats['total_records_read']:,}")
    print(f"Total Records Inserted: {overall_stats['total_records_inserted']:,}")
    print(f"Total Records Rejected: {overall_stats['total_records_rejected']:,}")
    
    if overall_stats['total_records_read'] > 0:
        overall_success = (overall_stats['total_records_inserted'] / overall_stats['total_records_read'] * 100)
        print(f"\nOverall Success Rate: {overall_success:.1f}%")
    
    # Save detailed results to JSON
    results_file = Path(__file__).parent.parent / "data" / "daily_job_results.json"
    with open(results_file, 'w') as f:
        json.dump({
            'overall_stats': overall_stats,
            'file_results': file_results
        }, f, indent=2)
    
    print(f"\n✓ Detailed results saved to: {results_file}")
    print("\n" + "=" * 80)
    print(f"Completed: {end_time.strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80)
    
    return 0 if overall_stats['files_failed'] == 0 else 1


if __name__ == "__main__":
    try:
        exit_code = main()
        sys.exit(exit_code)
    except Exception as e:
        logger.error(f"Fatal error in daily job: {e}", exc_info=True)
        print(f"\n✗ FATAL ERROR: {e}")
        sys.exit(1)
