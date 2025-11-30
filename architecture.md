# Hummus Republic Sales Database - System Architecture

## Table of Contents
1. [System Overview](#system-overview)
2. [Architecture Diagram](#architecture-diagram)
3. [Component Details](#component-details)
4. [Data Flow](#data-flow)
5. [Database Design](#database-design)
6. [Integration Points](#integration-points)
7. [Security & Performance](#security--performance)

---

## System Overview

The Hummus Republic Sales Database Integration System is a comprehensive ETL (Extract, Transform, Load) platform that consolidates sales data from 8 different point-of-sale and delivery platforms across 49 locations into a single SQLite database for analytics and reporting.

### Key Requirements
- **Volume**: ~6,000 daily transactions, ~3M historical records
- **Sources**: 8 platforms (Square, Clover, Otter, AppFront, DoorDash, UberEats, GrubHub, EZCater)
- **Locations**: 49 active Hummus Republic locations
- **Format**: CSV files delivered daily
- **SLA**: Processing complete by 2:00 PM daily
- **Database**: SQLite (instead of MySQL as originally specified in PRD)

### Architecture Style
- **Pattern**: Modular ETL pipeline with plugin architecture
- **Language**: Python 3.10+
- **Database**: SQLite with WAL mode for concurrency
- **Deployment**: Scheduled batch processing (daily job)

---

## Architecture Diagram

### High-Level System Architecture

```mermaid
graph TB
    subgraph "Data Sources"
        S1[Square POS]
        S2[Otter POS]
        S3[AppFront]
        S4[Clover]
        S5[DoorDash]
        S6[UberEats]
        S7[GrubHub]
        S8[EZCater]
    end
    
    subgraph "File Ingestion Layer"
        GD[Google Drive / Local Directory]
        FS[File Scanner]
        FV[File Validator]
    end
    
    subgraph "ETL Processing Layer"
        P[Pipeline Orchestrator]
        subgraph "Parsers"
            P1[Square Parser]
            P2[Otter Parser]
            P3[AppFront Parser]
            P4[DoorDash Parser]
            P5[UberEats Parser]
            P6[GrubHub Parser]
            P7[EZCater Parser]
        end
        V[Validation Engine]
        DD[Duplicate Detection]
        R[Router]
        TZ[Timezone Handler]
    end
    
    subgraph "Data Storage Layer"
        DB[(SQLite Database)]
        MS[master_sales tables]
        OR[otter_reconciliation tables]
        IE[import_errors]
        PL[processing_log]
    end
    
    subgraph "Post-Processing Layer"
        AGG[Daily Aggregation]
        REC[Reconciliation Engine]
        DS[daily_summary]
        RS[reconciliation_status]
    end
    
    subgraph "Reporting & Alerts"
        LOG[Error Logger]
        ALERT[Alert System]
        RPT[JSON Reports]
    end
    
    subgraph "Data Consumers"
        LS[Looker Studio]
        AI[AI Analytics]
    end
    
    S1 & S2 & S3 & S4 & S5 & S6 & S7 & S8 --> GD
    GD --> FS
    FS --> FV
    FV --> P
    P --> P1 & P2 & P3 & P4 & P5 & P6 & P7
    P1 & P2 & P3 & P4 & P5 & P6 & P7 --> V
    V --> DD
    DD --> TZ
    TZ --> R
    R --> MS & OR
    MS & OR --> DB
    P --> IE & PL
    IE & PL --> DB
    DB --> AGG
    AGG --> DS
    DS --> DB
    DB --> REC
    REC --> RS
    RS --> DB
    P --> LOG & ALERT & RPT
    DB --> LS & AI
```

### Component Interaction Flow

```mermaid
sequenceDiagram
    participant Job as Daily Job Scheduler
    participant Pipeline as Pipeline Orchestrator
    participant Parser as Platform Parser
    participant Validator as Validation Engine
    participant Dedup as Deduplication
    participant DB as SQLite Database
    participant Agg as Aggregation
    participant Recon as Reconciliation
    
    Job->>Pipeline: Start Daily Processing
    Pipeline->>Pipeline: Create processing_log entry
    Pipeline->>Pipeline: Scan for CSV files
    
    loop For each CSV file
        Pipeline->>Parser: Parse CSV file
        Parser->>Parser: Extract and map fields
        Parser->>Parser: Calculate derived fields
        Parser-->>Pipeline: Return parsed records
        
        loop For each record
            Pipeline->>Validator: Validate record
            Validator->>Validator: Check required fields
            Validator->>Validator: Validate date range
            Validator->>Validator: Calculate quality score
            Validator-->>Pipeline: Validation result
            
            Pipeline->>Dedup: Check duplicates
            Dedup->>DB: Query existing records
            DB-->>Dedup: Duplicate status
            Dedup-->>Pipeline: Dedup result
            
            alt Record is valid and not duplicate
                Pipeline->>DB: Insert to master_sales/otter_reconciliation
                DB-->>Pipeline: Insert success
            else Record has errors
                Pipeline->>DB: Log to import_errors
            end
        end
        
        Pipeline->>Pipeline: Move file to /processed
        Pipeline->>DB: Update file_processing_history
    end
    
    Pipeline->>Agg: Trigger daily aggregation
    Agg->>DB: Calculate daily_summary
    DB-->>Agg: Aggregation complete
    
    Pipeline->>Recon: Trigger reconciliation
    Recon->>DB: Compare master vs otter
    DB-->>Recon: Reconciliation complete
    
    Pipeline->>Pipeline: Generate JSON report
    Pipeline->>DB: Update processing_log
    Pipeline-->>Job: Processing complete
```

---

## Component Details

### 1. File Ingestion Layer

#### Directory Structure

Data files are organized hierarchically for better scalability and organization:

```
uploads/
├── DoorDash/
│   ├── DoorDash 2024/
│   │   ├── DD_2024_01.csv
│   │   ├── DD_2024_02.csv
│   │   └── ...
│   └── DoorDash 2025/
│       ├── DD_2025_01.csv
│       └── ...
├── AppFront/
│   ├── AppFront 2024/
│   └── AppFront 2025/
├── Square/
│   ├── Square 2024/
│   └── Square 2025/
├── Otter/
│   └── Otter 2024/
├── UberEats/
│   └── UberEats 2024/
├── GrubHub/
│   └── GrubHub 2024/
├── EZCater/
│   └── EZCater 2024/
└── Clover/
    └── Clover 2024/
```

**Benefits of this structure**:
- Clear organization by data source
- Easy to navigate and audit
- Scalable as years progress
- Simple to archive old data
- Reduces clutter in single directory

#### File Scanner
- **Purpose**: Discover new CSV files for processing
- **Input**: Base uploads directory path (Google Drive or local)
- **Output**: List of files matching pattern `[PREFIX]_[YYYY]_[MM].csv` within supplier/year subdirectories
- **Logic**: 
  - Scan uploads directory recursively
  - Traverse supplier subdirectories
  - Traverse year subdirectories within each supplier
  - Filter by filename pattern (e.g., `DD_2024_01.csv`)
  - Extract platform from directory name or file prefix
  - Check file_processing_history for duplicates
  - Validate file checksum

**Platform Prefix Mapping**:
- DoorDash: `DD_`
- AppFront: `AF_`
- Square: `SQ_`
- Otter: `OT_`
- UberEats: `UE_`
- GrubHub: `GH_`
- EZCater: `EZ_`
- Clover: `CL_`

#### File Validator
- **Purpose**: Ensure CSV files are properly formatted
- **Validation**:
  - UTF-8 encoding
  - Proper CSV structure (comma-delimited, double-quote qualifier)
  - Expected column headers for platform
  - Non-empty file (or log warning if empty)
  - File path matches expected structure: `[Supplier]/[Supplier YYYY]/[PREFIX]_[YYYY]_[MM].csv`

### 2. ETL Processing Layer

#### Pipeline Orchestrator
- **Purpose**: Coordinate entire ETL workflow
- **Responsibilities**:
  - Initialize processing batch
  - Manage transaction boundaries
  - Handle errors and rollback
  - Update processing logs
  - Generate final reports
- **Error Handling**: Partial file processing (continue on row errors)

#### Platform Parsers

Each parser implements the `BaseParser` interface with platform-specific logic:

##### Square Parser
```python
# Field Mappings:
location_name = row["Location"]
order_id = row["transaction id"]
sales_date = row["Date"]
gross_sales = row["Gross Sales"]
tax = row["Tax"]
tips = row["Tip"]
# ... etc
```

##### Otter Parser (Complex Routing)
```python
# Special routing based on Channel field
if row["Channel"] in ["Otter POS", "Otter Catering", "Otter Kiosk", "Otter Online Ordering"]:
    destination = "master_sales"
else:  # DoorDash, Uber Eats, Grubhub, EZ Cater via Otter
    destination = "otter_reconciliation"
```

##### AppFront Parser (Complex Calculations)
```python
# Complex field calculations
gross_sales = (
    row["amountBeforeDiscounts"] 
    - row["finalTax"] 
    - row["tip"] 
    + row["deal discount total"] 
    - row["delivery Price"] 
    - row["delivery Tip"]
)
delivery_tips_payable = row["delivery Price"] + row["delivery Tip"]
```

#### Validation Engine

Implements all rules from PRD Section 5.2:

**ERROR Level Validations** (reject row):
- Required fields (location, channel, order_id, date, gross_sales)
- Date range (2024-01-01 to today+1)
- Numeric format validation
- Duplicate order_id + channel
- Duplicate source_row_checksum
- Location not found in mapping

**WARNING Level Validations** (flag and insert):
- Threshold exceeded (gross_sales > 1.5 × week average)
- Negative gross sales
- Tips > gross sales
- High discount (>50% of gross)
- Low quality score (<0.7)
- Future date (tomorrow)
- Test order detection

#### Duplicate Detection

Three levels of duplicate detection:

1. **File-level**: `filename + file_checksum`
2. **Order-level**: `channel + order_id` (unique constraint)
3. **Row-level**: `source_row_checksum` (SHA256 of raw CSV row)

#### Timezone Handler

```python
# Lookup timezone from location
timezone_map = {
    "CA": "America/Los_Angeles",
    "AZ": "America/Phoenix",
    "NV": "America/Los_Angeles",
    "TX": "America/Chicago",
    "NY": "America/New_York",
    # ...
}

# Convert local datetime to UTC
local_dt = parse_datetime(row_datetime, timezone)
utc_dt = local_dt.astimezone(UTC)
sales_date_local = local_dt.date()
sales_time_local = local_dt.time()
```

### 3. Data Storage Layer

#### SQLite Database Design

```mermaid
erDiagram
    locations ||--o{ master_sales_2024 : "location_code"
    locations ||--o{ master_sales_2025 : "location_code"
    locations ||--o{ daily_summary : "location_code"
    processing_log ||--o{ master_sales_2024 : "processing_batch_id"
    processing_log ||--o{ file_processing_history : "processing_batch_id"
    processing_log ||--o{ import_errors : "batch_id"
    master_sales_2024 ||--o{ daily_summary : "aggregates"
    otter_reconciliation_2024 ||--o{ reconciliation_status : "Otter data"
    master_sales_2024 ||--o{ reconciliation_status : "Master data"
    
    locations {
        varchar location_code PK
        varchar location_name
        varchar state
        varchar timezone
        boolean is_active
        varchar square_name
        varchar otter_name
        varchar appfront_name
    }
    
    master_sales_2024 {
        integer id PK
        integer processing_batch_id FK
        varchar location_code FK
        varchar channel
        varchar order_id
        date sales_date_local
        datetime sales_datetime_utc
        decimal gross_sales
        decimal tax
        decimal tips
        varchar validation_flag
        varchar source_row_checksum
    }
    
    daily_summary {
        integer id PK
        date summary_date
        varchar location_code FK
        varchar channel
        integer transaction_count
        decimal gross_sales_total
        decimal avg_order_value
    }
    
    reconciliation_status {
        integer id PK
        date reconciliation_date
        varchar location_code FK
        varchar platform
        decimal master_gross_sales
        decimal otter_gross_sales
        decimal variance_amount
        varchar status
    }
```

#### Key SQLite Adaptations

**Partitioning Strategy** (Manual, Year-based):
```sql
-- Separate tables by year
CREATE TABLE master_sales_2024 (...);
CREATE TABLE master_sales_2025 (...);

-- Unified view
CREATE VIEW master_sales AS
SELECT * FROM master_sales_2024
UNION ALL
SELECT * FROM master_sales_2025;
```

**Auto-increment Triggers**:
```sql
-- SQLite auto-increment via INTEGER PRIMARY KEY
CREATE TABLE master_sales_2024 (
    id INTEGER PRIMARY KEY,  -- Auto-increments
    ...
);
```

**Updated_at Triggers**:
```sql
CREATE TRIGGER update_master_sales_2024_timestamp 
AFTER UPDATE ON master_sales_2024
FOR EACH ROW
BEGIN
    UPDATE master_sales_2024 
    SET updated_at = CURRENT_TIMESTAMP 
    WHERE id = NEW.id;
END;
```

**Performance Optimizations**:
```sql
PRAGMA journal_mode = WAL;           -- Write-Ahead Logging
PRAGMA synchronous = NORMAL;         -- Balance safety/speed
PRAGMA cache_size = -64000;          -- 64MB cache
PRAGMA temp_store = MEMORY;          -- In-memory temp tables
```

### 4. Post-Processing Layer

#### Daily Aggregation

```python
# Aggregate to daily_summary
SELECT 
    sales_date_local,
    location_code,
    channel,
    is_direct_channel,
    COUNT(*) as transaction_count,
    SUM(gross_sales) as gross_sales_total,
    SUM(net_sales) as net_sales_total,
    SUM(tax) as tax_total,
    SUM(tips) as tips_total,
    AVG(gross_sales) as avg_order_value,
    SUM(CASE WHEN validation_flag IS NOT NULL THEN 1 ELSE 0 END) as flagged_count
FROM master_sales
WHERE validation_flag != 'TEST_ORDER'  -- Exclude test orders
GROUP BY sales_date_local, location_code, channel
```

#### Reconciliation Engine

Compares direct platform data vs Otter-aggregated data:

```python
# For each indirect platform (DoorDash, UberEats, GrubHub, EZCater)
master_total = SUM(gross_sales) FROM master_sales WHERE channel = platform
otter_total = SUM(gross_sales) FROM otter_reconciliation WHERE channel = platform

variance_pct = ABS(master_total - otter_total) / master_total * 100

if variance_pct <= 2.0:
    status = "MATCHED"
elif variance_pct > 2.0:
    status = "VARIANCE"
```

### 5. Reporting & Alerts

#### Error Logger
- Writes to `import_errors` table
- Includes full context: batch_id, filename, row_number, raw_data (JSON)
- Categorizes by error_type and severity

#### Alert System

Implements alerts from PRD Section 7.2:

| Condition | Level | Action |
|-----------|-------|--------|
| Processing not started by 1PM | WARNING | Email |
| Processing not complete by 2PM | CRITICAL | Email + Slack |
| Error rate > 5% | WARNING | Email |
| Error rate > 20% | CRITICAL | Email + Slack |
| File missing | WARNING | Email |
| Reconciliation variance > 5% | WARNING | Email |
| Reconciliation variance > 10% | CRITICAL | Email + Slack |

#### JSON Report Structure

```json
{
    "batch_id": 123,
    "start": "2025-11-28T12:30:00Z",
    "end": "2025-11-28T12:42:15Z",
    "duration_sec": 735,
    "status": "SUCCESS",
    "sla_met": true,
    "files": {
        "expected": 8,
        "processed": 7,
        "skipped": 0,
        "missing": ["Clover_2025-11-27.csv"]
    },
    "records": {
        "read": 6543,
        "inserted_master": 6312,
        "inserted_recon": 142,
        "rejected": 89,
        "flagged": 23
    },
    "errors_by_type": {
        "DUPLICATE": 45,
        "VALIDATION": 32,
        "MAPPING": 12
    },
    "by_platform": [
        {
            "platform": "DoorDash",
            "file": "DoorDash_2025-11-27.csv",
            "records": 1234,
            "inserted": 1198,
            "rejected": 36,
            "error_rate": 2.9
        }
    ],
    "reconciliation": {
        "matched": 6,
        "variance": 1,
        "missing": 0
    },
    "data_quality": {
        "avg_score": 0.94,
        "below_threshold": 3
    }
}
```

---

## Data Flow

### Daily Processing Flow

```mermaid
flowchart TD
    Start([Daily Job Triggered]) --> Init[Create processing_log entry]
    Init --> Scan[Scan for CSV files]
    Scan --> HasFiles{Files found?}
    HasFiles -->|No| NoFiles[Log warning, exit]
    HasFiles -->|Yes| Loop[For each file]
    
    Loop --> CheckDup{File processed before?}
    CheckDup -->|Yes| Skip[Skip file, log]
    CheckDup -->|No| Validate[Validate CSV structure]
    
    Validate --> ValidOK{Valid?}
    ValidOK -->|No| FileError[Log FILE_FORMAT error, skip]
    ValidOK -->|Yes| Parse[Parse with platform parser]
    
    Parse --> RowLoop[For each row]
    RowLoop --> Checksum[Calculate source_row_checksum]
    Checksum --> MapLoc[Lookup location_code]
    
    MapLoc --> LocFound{Location found?}
    LocFound -->|No| MappingErr[Log MAPPING error, skip row]
    LocFound -->|Yes| ConvertTZ[Convert timezone to UTC]
    
    ConvertTZ --> ValidateRow[Validate row data]
    ValidateRow --> RowValid{Valid?}
    RowValid -->|No| ValidationErr[Log VALIDATION error, skip row]
    RowValid -->|Yes| CheckRowDup[Check duplicate order_id]
    
    CheckRowDup --> IsDup{Duplicate?}
    IsDup -->|Yes| DupErr[Log DUPLICATE error, skip row]
    IsDup -->|No| CalcFields[Calculate derived fields]
    
    CalcFields --> Threshold[Check thresholds]
    Threshold --> Flag{Threshold exceeded?}
    Flag -->|Yes| SetFlag[Set validation_flag]
    Flag -->|No| NoFlag[No flag]
    
    SetFlag --> Route
    NoFlag --> Route[Route to table]
    Route --> Insert[Insert to master_sales or otter_reconciliation]
    
    Insert --> MoreRows{More rows?}
    MoreRows -->|Yes| RowLoop
    MoreRows -->|No| MoveFile[Move file to /processed]
    
    MoveFile --> UpdateHistory[Update file_processing_history]
    UpdateHistory --> MoreFiles{More files?}
    MoreFiles -->|Yes| Loop
    MoreFiles -->|No| Aggregate
    
    Skip --> MoreFiles
    FileError --> MoreFiles
    MappingErr --> MoreRows
    ValidationErr --> MoreRows
    DupErr --> MoreRows
    
    Aggregate[Run daily aggregation] --> Reconcile[Run reconciliation]
    Reconcile --> Report[Generate JSON report]
    Report --> UpdateLog[Update processing_log]
    UpdateLog --> Alerts{Errors or SLA issues?}
    Alerts -->|Yes| SendAlert[Send alerts]
    Alerts -->|No| End
    SendAlert --> End([Processing complete])
    NoFiles --> End
```

### Record Processing Detail

```mermaid
stateDiagram-v2
    [*] --> ReadCSVRow
    ReadCSVRow --> ParseFields
    ParseFields --> ValidateRequired
    
    ValidateRequired --> ValidFailed: Missing required field
    ValidateRequired --> LookupLocation: All required present
    
    LookupLocation --> ValidFailed: Location not found
    LookupLocation --> ValidateDate: Location found
    
    ValidateDate --> ValidFailed: Invalid date
    ValidateDate --> CheckDuplicate: Valid date
    
    CheckDuplicate --> ValidFailed: Duplicate found
    CheckDuplicate --> CalculateFields: Not duplicate
    
    CalculateFields --> ValidateThresholds
    ValidateThresholds --> FlagRecord: Threshold exceeded
    ValidateThresholds --> InsertRecord: Within threshold
    
    FlagRecord --> InsertRecord
    InsertRecord --> [*]: Success
    ValidFailed --> LogError
    LogError --> [*]: Row rejected
```

---

## Integration Points

### 1. File Source Integration

**Options** (to be decided by user):

#### Option A: Google Drive API
```python
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

service = build('drive', 'v3', credentials=creds)
results = service.files().list(
    q="name contains '.csv' and mimeType='text/csv'",
    fields="files(id, name, modifiedTime)"
).execute()
```

#### Option B: Local Directory Watching
```python
import os
from pathlib import Path

upload_dir = Path("data/uploads")
csv_files = list(upload_dir.glob("*_*.csv"))
```

#### Option C: AWS S3
```python
import boto3

s3 = boto3.client('s3')
response = s3.list_objects_v2(Bucket='hr-sales-data', Prefix='uploads/')
```

### 2. Analytics Consumer Integration

#### Looker Studio Connection
```python
# SQLite can be accessed via ODBC driver
# Or export to PostgreSQL/BigQuery for Looker Studio
# Or use CSV exports from daily_summary

import pandas as pd
df = pd.read_sql_query("SELECT * FROM daily_summary", conn)
df.to_csv("looker_export.csv")
```

#### AI Analytics
```python
# Direct SQLite access for AI tools
import sqlite3
conn = sqlite3.connect("data/db/sales.db")
query_result = pd.read_sql(sql_query, conn)
```

### 3. Alert Integration

#### Email Alerts
```python
import smtplib
from email.mime.text import MIMEText

# SMTP configuration (to be decided)
smtp_server = "smtp.gmail.com"  # or SendGrid, AWS SES
```

#### Slack Webhooks
```python
import requests

webhook_url = "https://hooks.slack.com/services/..."
payload = {"text": "Alert: Processing failed"}
requests.post(webhook_url, json=payload)
```

---

## Security & Performance

### Security Considerations

#### Data Classification
- **PII Fields**: customer_name, customer_phone, customer_email
  - No encryption required per PRD
  - Must support CCPA deletion requests
- **Financial Fields**: All monetary amounts
  - Standard file system protection
- **Operational Fields**: Standard protection

#### Access Control
- Database file permissions (OS-level)
- Optional encryption at rest (file system level)
- Encrypted connections if accessed remotely

#### Audit Trail
- All processing logged to `processing_log`
- All errors logged to `import_errors`
- File operations logged to `file_processing_history`
- Database changes tracked via `updated_at` timestamps

### Performance Optimization

#### Database Optimizations

```sql
-- Enable WAL mode for better concurrency
PRAGMA journal_mode = WAL;

-- Optimize cache
PRAGMA cache_size = -64000;  -- 64MB

-- Optimize for batch inserts
PRAGMA synchronous = NORMAL;

-- Memory-based temp storage
PRAGMA temp_store = MEMORY;

-- Create indexes after bulk load
CREATE INDEX idx_sales_date AFTER INSERT;
```

#### Batch Processing
```python
# Commit in batches
BATCH_SIZE = 1000
for i, record in enumerate(records):
    insert_record(record)
    if i % BATCH_SIZE == 0:
        conn.commit()
```

#### Query Performance Targets

| Query Type | Target | Notes |
|------------|--------|-------|
| Simple SELECT | <2 sec | Single location, single day |
| Complex aggregation | <10 sec | Multi-location, date range |
| Daily summary refresh | <5 min | Full recalculation |
| Full processing | <1 hour | 6,000 transactions |

#### Scalability Projections

| Year | Daily Txn | Annual Txn | DB Size | Processing Time |
|------|-----------|------------|---------|-----------------|
| Current | 6,000 | 2.2M | 2-3 GB | 15 min |
| Year 1 | 7,500 | 2.7M | 4 GB | 20 min |
| Year 3 | 12,000 | 4.4M | 10 GB | 30 min |
| Year 5 | 20,000 | 7.3M | 18 GB | 45 min |

**Note**: SQLite handles databases up to 281 TB with proper indexing, so the projected growth is well within capabilities.

---

## Deployment Architecture

### Development Environment
```
Local Machine
├── Python 3.10+ virtual environment
├── SQLite database in data/db/
├── Test CSV files in data/test/
└── pytest for testing
```

### Production Environment
```
Production Server (Windows/Linux)
├── Python runtime
├── SQLite database with WAL mode
├── File source connection (Google Drive/S3/Local)
├── Scheduled task (Windows Task Scheduler / cron)
│   └── Daily job at 12:30 PM
├── Logging directory
└── Alert configuration (SMTP/Slack)
```

### Monitoring & Observability

```mermaid
graph LR
    A[Daily Job] --> B[Processing Log]
    A --> C[Error Log]
    A --> D[JSON Report]
    B --> E[Monitoring Dashboard]
    C --> E
    D --> E
    E --> F[Alert System]
    F --> G[Email/Slack]
```

---

## Summary

This architecture provides:

✅ **Modular Design**: Clear separation of concerns with plugin architecture for parsers  
✅ **Scalability**: SQLite optimizations support 5-year growth projection  
✅ **Reliability**: Comprehensive error handling and logging  
✅ **Data Quality**: Multi-level validation and duplicate detection  
✅ **Auditability**: Full transaction trail and processing logs  
✅ **Maintainability**: Well-structured codebase with clear interfaces  
✅ **Observability**: Real-time alerts and detailed reporting  

**Next Steps**: Review this architecture and the implementation plan, then proceed with foundation component development after user decisions on integration points.
