# Hummus Republic Sales Database Integration System

A comprehensive ETL platform that consolidates sales data from 8 different platforms across 49 Hummus Republic locations into a unified SQLite database for analytics and reporting.

## Overview

- **Data Sources**: 8 platforms (Square, Clover, Otter, AppFront, DoorDash, UberEats, GrubHub, EZCater)
- **Volume**: ~6,000 daily transactions
- **Locations**: 49 active locations
- **Database**: SQLite with year-based partitioning
- **Processing**: Daily automated CSV ingestion with validation, deduplication, and reconciliation

## Project Structure

```
hr_sales/
├── data/
│   ├── db/              # SQLite database files
│   ├── uploads/         # Incoming CSV files (organized by supplier/year)
│   │   ├── DoorDash/
│   │   │   ├── DoorDash 2024/
│   │   │   │   ├── DD_2024_01.csv
│   │   │   │   ├── DD_2024_02.csv
│   │   │   │   └── ...
│   │   │   └── DoorDash 2025/
│   │   │       └── DD_2025_01.csv
│   │   ├── AppFront/
│   │   │   └── AppFront 2024/
│   │   ├── Square/
│   │   │   └── Square 2024/
│   │   └── ... (other suppliers)
│   ├── processed/       # Processed CSV files
│   └── test/            # Test data files
├── src/
│   ├── config/          # Configuration and platform mappings
│   ├── database/        # Database schema and connection
│   ├── parsers/         # Platform-specific CSV parsers
│   ├── validation/      # Validation rules engine
│   ├── processing/      # ETL pipeline and orchestration
│   ├── reconciliation/  # Reconciliation logic
│   ├── aggregation/     # Daily summary calculations
│   ├── reporting/       # Error logging and alerts
│   └── utils/           # Utilities (checksum, file handling)
├── scripts/             # Operational scripts
├── tests/               # Test suite
└── logs/                # Log files
```

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Environment

Copy `.env.template` to `.env` and fill in your configuration:

```bash
cp .env.template .env
```

Edit `.env` with your settings:
- Google Drive API credentials (if using)
- SMTP email settings
- Processing parameters

### 3. Initialize Database

```bash
python scripts/init_database.py
```

This creates all tables, indexes, triggers, and views.

### 4. Load Location Master Data

Prepare a CSV file with your 49 locations containing:
- location_code, location_name, state, timezone
- Platform-specific name mappings (square_name, otter_name, etc.)

Load into the `locations` table.

### 5. Set Up Google Drive API (if using)

1. Create a project in Google Cloud Console
2. Enable Google Drive API
3. Create OAuth 2.0 credentials
4. Download `credentials.json` to project root
5. Run authentication flow (first time only)

## Usage

### Daily Processing

```bash
python scripts/run_daily_job.py
```

This will:
1. Scan for new CSV files (Google Drive or local directory)
2. Parse and validate each file
3. Check for duplicates
4. Insert records to database
5. Run daily aggregation
6. Run reconciliation
7. Send alerts if issues detected
8. Generate JSON processing report

### Load Historical Data

```bash
python scripts/load_historical.py --start-date 2024-01-01 --end-date 2024-12-31
```

## CSV File Requirements

### Directory Structure

Data is organized in a hierarchical structure under the `uploads` directory:
- **Level 1**: Data supplier subdirectory (e.g., `DoorDash`, `AppFront`, `Square`)
- **Level 2**: Year subdirectory (e.g., `DoorDash 2024`, `DoorDash 2025`)
- **Level 3**: Monthly CSV files

### Naming Convention

Files follow the pattern: `[PREFIX]_[YYYY]_[MM].csv`

**Platform Prefixes**:
- DoorDash: `DD_`
- AppFront: `AF_`
- Square: `SQ_`
- Otter: `OT_`
- UberEats: `UE_`
- GrubHub: `GH_`
- EZCater: `EZ_`
- Clover: `CL_`

**Examples**:
- `uploads/DoorDash/DoorDash 2024/DD_2024_01.csv`
- `uploads/AppFront/AppFront 2025/AF_2025_03.csv`
- `uploads/Square/Square 2024/SQ_2024_12.csv`

### File Location

- **Google Drive**: Upload to configured folder with supplier/year structure
- **Local**: Place in `data/uploads/[Supplier]/[Supplier YYYY]/` directory

## Validation Rules

The system implements comprehensive validation:

**Error Level** (rows rejected):
- Missing required fields
- Invalid date range
- Duplicate orders
- Location not found

**Warning Level** (flagged but inserted):
- Threshold exceeded
- Negative gross sales
- Tips > gross sales
- High discounts
- Low data quality score

## Reconciliation

For indirect channels (DoorDash, UberEats, GrubHub, EZCater):
- Compares direct platform data vs Otter-aggregated data
- Calculates variance percentage
- Tolerance: 2% (configurable)
- Alerts if variance exceeds thresholds

## Monitoring

### Logs

- `logs/sales_pipeline.log` - Main processing log
- `logs/db_init.log` - Database initialization log

### Alerts

Configured alerts sent via email (and optionally Slack):
- Processing SLA violations
- High error rates (>5% warning, >20% critical)
- Missing files
- Reconciliation variances

### Reports

JSON processing reports generated after each run with:
- Files processed/skipped/missing
- Records inserted/rejected/flagged
- Errors by type
- Platform-specific statistics
- Reconciliation status

## Database Schema

### Key Tables

- `locations` - Location master data
- `master_sales_YYYY` - Primary sales data (partitioned by year)
- `otter_reconciliation_YYYY` - Otter channel data
- `daily_summary` - Aggregated metrics
- `reconciliation_status` - Reconciliation results
- `processing_log` - Batch processing metadata
- `import_errors` - Error logging

### Views

- `master_sales` - Unified view across all years
- `otter_reconciliation` - Unified view across all years

## Development

### Running Tests

```bash
pytest tests/ -v
```

### Adding a New Platform

1. Add platform name to `EXPECTED_PLATFORMS` in `src/config/settings.py`
2. Create field mapping in `src/config/platforms.py`
3. Create parser in `src/parsers/[platform]_parser.py`
4. Add platform column to `locations` table
5. Update location mappings
6. Add test cases

## Documentation

- `prd.md` - Product specification document
- `architecture.md` - System architecture and design
- `implementation_plan.md` - Detailed implementation plan

## Support

For issues or questions:
1. Check logs in `logs/` directory
2. Review error records in `import_errors` table
3. Check processing reports in `processing_log` table

## License

Proprietary - Hummus Republic Internal Use Only
