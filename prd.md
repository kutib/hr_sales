# **Product Specification Document**

Hummus Republic Master Sales Database

Version 3.0 | November 2025 | Status: Draft

| Property | Value |
| :---- | :---- |
| Project | Unified Sales Data Integration Platform |
| Database | MySQL (private hosting, SSL required) |
| Consumers | Looker Studio, AI Analytics Tools |
| Locations | 49 active |
| Platforms | 8 (7 active \+ 1 phasing out) |
| Daily Volume | 5,000-7,000 transactions |
| Historical | Jan 1, 2024 \- Present (\~3M records) |
| Currency | USD |
| Retention | Indefinite (archive after 3 years) |
| Backup | Daily, 90-day retention |
| SLA | Daily processing complete by 2:00 PM |

# **Table of Contents**

# **1\. Executive Summary**

This system consolidates sales data from 8 platforms across 49 Hummus Republic locations into a normalized MySQL database. It processes \~6,000 daily transactions via CSV ingestion from Google Drive, with initial bulk load of 2024-2025 historical data (\~3M records). Key capabilities: multi-platform field mapping, location standardization, Otter channel routing for reconciliation, duplicate detection, dynamic validation thresholds, comprehensive error logging, daily aggregation, and full audit trail.

# **2\. Data Sources**

## **2.1 Platform Summary**

| Platform | Type | Channel | Status | Location Field | Order ID Field |
| :---- | :---- | :---- | :---- | :---- | :---- |
| Otter | POS (Primary) | Direct | Active | Store Name | Order ID |
| Square | POS | Direct | Active | Location | transaction id |
| Clover | POS | Direct | Phasing Out | TBD | TBD |
| AppFront | Online Ordering | Direct | Active | location | posOrderId |
| DoorDash | Delivery | Indirect | Active | Store name | DoorDash transaction ID |
| UberEats | Delivery | Indirect | Active | Store Name | Order ID |
| GrubHub | Delivery | Indirect | Active | store\_name | order\_number |
| EZCater | Catering | Indirect | Active | Store Name | Order Number |

## **2.2 Expected CSV Headers by Platform**

| Platform | Required Columns (minimum) |
| :---- | :---- |
| Otter | Store Name, Channel, Order ID, Ordered At, Gross Sales, Tax Collected, Tips, Discounts, Loyalty, Commissions & Fees, Service Charges, Adjustments, Tax Remitted, fullfilment method |
| Square | Location, transaction id, Date, Gross Sales, Tax, Tip, Discounts, Service Charges, Fees, Partial Refunds, dining option, Customer Name |
Tables: master\_sales, otter\_reconciliation, locations, processing\_log, import\_errors, location\_thresholds, daily\_summary, reconciliation\_status. Key relationships: master\_sales.location\_code → locations.location\_code; master\_sales.processing\_batch\_id → processing\_log.batch\_id; daily\_summary aggregates master\_sales by date/location/channel.

## **3.2 master\_sales Table**

| Field | Type | Null | Default | Description |
| :---- | :---- | :---- | :---- | :---- |
| id | INT | NO | AUTO\_INCREMENT | Primary key |
| processing\_batch\_id | INT | NO | \- | FK to processing\_log.batch\_id |
| location\_code | VARCHAR(20) | NO | \- | Standardized location ID |
| location\_name | VARCHAR(100) | NO | \- | Standardized location name |
| original\_location\_name | VARCHAR(200) | YES | NULL | Raw location from source |
| channel | VARCHAR(50) | NO | \- | Source platform name |
| is\_direct\_channel | BOOLEAN | NO | \- | TRUE=POS/AppFront, FALSE=3rd party |
| order\_id | VARCHAR(100) | NO | \- | Order ID from source |
| order\_type | VARCHAR(50) | YES | NULL | Delivery/Pickup/Dine-in |
| sales\_date\_local | DATE | NO | \- | Transaction date (local TZ) |
| sales\_time\_local | TIME | YES | NULL | Transaction time (local TZ) |
| sales\_datetime\_utc | DATETIME | NO | \- | Transaction datetime (UTC) |
| gross\_sales | DECIMAL(10,2) | NO | 0.00 | Sales excl. taxes/tips/fees |
| self\_delivery\_charges | DECIMAL(10,2) | NO | 0.00 | Merchant delivery charges |
| adjustments | DECIMAL(10,2) | NO | 0.00 | Refunds/corrections |
| tax | DECIMAL(10,2) | NO | 0.00 | Sales tax collected |
| tax\_remitted | DECIMAL(10,2) | NO | 0.00 | Tax remitted by platform |
| tips | DECIMAL(10,2) | NO | 0.00 | Customer gratuities |
| discounts | DECIMAL(10,2) | NO | 0.00 | Promotions/coupons/loyalty |
| commissions\_fees | DECIMAL(10,2) | NO | 0.00 | Platform fees |
| marketing\_fees | DECIMAL(10,2) | NO | 0.00 | Marketing charges |
| delivery\_tips\_payable | DECIMAL(10,2) | NO | 0.00 | Delivery fees/tips payable |
| customer\_name | VARCHAR(200) | YES | NULL | PII: Customer name |
| customer\_phone | VARCHAR(50) | YES | NULL | PII: Customer phone |
| customer\_email | VARCHAR(200) | YES | NULL | PII: Customer email |
| net\_sales | DECIMAL(10,2) | NO | 0.00 | CALC: gross-adjustments-discounts |
| total\_collected | DECIMAL(10,2) | NO | 0.00 | CALC: gross+tips+tax+delivery |
| validation\_flag | VARCHAR(50) | YES | NULL | THRESHOLD\_EXCEEDED, NEGATIVE\_GROSS, etc. |
| data\_quality\_score | DECIMAL(3,2) | NO | 1.00 | 0.00-1.00 completeness score |
| source\_row\_checksum | VARCHAR(64) | NO | \- | SHA256 of raw source row |
| import\_datetime | DATETIME | NO | CURRENT\_TIMESTAMP | Import timestamp |
| import\_filename | VARCHAR(255) | NO | \- | Source filename |
| created\_at | DATETIME | NO | CURRENT\_TIMESTAMP | Record creation time |
| updated\_at | DATETIME | NO | ON UPDATE CURRENT\_TIMESTAMP | Last update time |

**Indexes:** PRIMARY(id); UNIQUE(channel,order\_id); INDEX(location\_code,sales\_date\_local); INDEX(processing\_batch\_id); INDEX(validation\_flag); INDEX(sales\_datetime\_utc); INDEX(source\_row\_checksum)

**Partitioning:** PARTITION BY RANGE (YEAR(sales\_date\_local)\*100+MONTH(sales\_date\_local)) \- monthly partitions for query performance

## **3.3 otter\_reconciliation Table**

Identical structure to master\_sales. Stores Otter records where Channel NOT IN ('Otter POS','Otter Catering','Otter Kiosk','Otter Online Ordering'). Used for cross-platform reconciliation.

## **3.4 locations Table**

| Field | Type | Description |
| :---- | :---- | :---- |
| location\_code | VARCHAR(20) PK | Standardized code (e.g., 94501-1) |
| location\_name | VARCHAR(100) | Display name (e.g., Alameda) |
| state | VARCHAR(2) | State abbreviation (e.g., CA) |
| timezone | VARCHAR(50) | IANA timezone (e.g., America/Los\_Angeles) |
| is\_active | BOOLEAN | Active location flag |
| otter\_name | VARCHAR(100) | Location name in Otter |
| clover\_name | VARCHAR(100) | Location name in Clover |
| square\_name | VARCHAR(100) | Location name in Square |
| appfront\_name | VARCHAR(100) | Location name in AppFront |
| doordash\_name | VARCHAR(100) | Location name in DoorDash |
| ubereats\_name | VARCHAR(100) | Location name in UberEats |
| grubhub\_name | VARCHAR(100) | Location name in GrubHub |
| ezcater\_name | VARCHAR(100) | Location name in EZCater |
| created\_at | DATETIME | Record creation time |
| updated\_at | DATETIME | Last update time |

## **3.5 processing\_log Table**

| Field | Type | Description |
| :---- | :---- | :---- |
| batch\_id | INT AUTO\_INCREMENT PK | Processing run ID |
| start\_datetime | DATETIME | Start timestamp |
| end\_datetime | DATETIME | End timestamp |
| status | ENUM('RUNNING','SUCCESS','PARTIAL','FAILED') | Final status |
| files\_expected | INT | Expected file count |
| files\_processed | INT | Processed file count |
| files\_skipped | INT | Skipped (duplicate/empty) |
| records\_read | INT | Total records read |
| records\_inserted\_master | INT | Inserted to master\_sales |
| records\_inserted\_recon | INT | Inserted to otter\_reconciliation |
| records\_rejected | INT | Rejected records |
| records\_flagged | INT | Flagged for review |
| error\_count | INT | Total errors |
| processing\_duration\_sec | INT | Duration in seconds |
| report\_json | JSON | Full processing report |

## **3.6 import\_errors Table**

| Field | Type | Description |
| :---- | :---- | :---- |
| id | INT AUTO\_INCREMENT PK | Primary key |
| batch\_id | INT FK | FK to processing\_log |
| error\_datetime | DATETIME | Error timestamp |
| source\_filename | VARCHAR(255) | Source file |
| row\_number | INT | Row in source |
| order\_id | VARCHAR(100) | Order ID if parseable |
| error\_type | ENUM | DUPLICATE/VALIDATION/MAPPING/CALCULATION/FILE\_FORMAT/DATE\_RANGE/CHECKSUM |
| error\_severity | ENUM('ERROR','WARNING') | Severity level |
| error\_message | TEXT | Error details |
| raw\_data | JSON | Original row data |
| created\_at | DATETIME | Record creation |

## **3.7 location\_thresholds Table**

| Field | Type | Description |
| :---- | :---- | :---- |
| location\_code | VARCHAR(20) PK | FK to locations |
| week\_start\_date | DATE PK | Week start (Monday) |
| avg\_gross\_sales | DECIMAL(10,2) | Avg gross sales |
| median\_gross\_sales | DECIMAL(10,2) | Median gross sales |
| std\_dev\_gross\_sales | DECIMAL(10,2) | Standard deviation |
| transaction\_count | INT | Transaction count |
| threshold\_multiplier | DECIMAL(3,2) | Multiplier (default 1.5) |
| calculated\_threshold | DECIMAL(10,2) | avg × multiplier |

## **3.8 daily\_summary Table**

| Field | Type | Description |
| :---- | :---- | :---- |
| id | INT AUTO\_INCREMENT PK | Primary key |
| summary\_date | DATE | Summary date |
| location\_code | VARCHAR(20) | Location |
| channel | VARCHAR(50) | Platform |
| is\_direct\_channel | BOOLEAN | Direct channel flag |
| transaction\_count | INT | Order count |
| gross\_sales\_total | DECIMAL(12,2) | Sum of gross\_sales |
| net\_sales\_total | DECIMAL(12,2) | Sum of net\_sales |
| tax\_total | DECIMAL(12,2) | Sum of tax |
| tips\_total | DECIMAL(12,2) | Sum of tips |
| discounts\_total | DECIMAL(12,2) | Sum of discounts |
| commissions\_fees\_total | DECIMAL(12,2) | Sum of commissions |
| avg\_order\_value | DECIMAL(10,2) | AOV |
| flagged\_count | INT | Flagged transactions |
| created\_at | DATETIME | Aggregation timestamp |

**Unique Index:** (summary\_date, location\_code, channel)

## **3.9 reconciliation\_status Table**

| Field | Type | Description |
| :---- | :---- | :---- |
| id | INT AUTO\_INCREMENT PK | Primary key |
| reconciliation\_date | DATE | Date being reconciled |
| location\_code | VARCHAR(20) | Location |
| platform | VARCHAR(50) | Platform (DoorDash, UberEats, etc.) |
| master\_gross\_sales | DECIMAL(12,2) | Total from master\_sales |
| master\_transaction\_count | INT | Count from master\_sales |
| otter\_gross\_sales | DECIMAL(12,2) | Total from otter\_reconciliation |
| otter\_transaction\_count | INT | Count from otter\_reconciliation |
| variance\_amount | DECIMAL(12,2) | master \- otter |
| variance\_percent | DECIMAL(5,2) | Variance % |
| status | ENUM('MATCHED','VARIANCE','MISSING\_MASTER','MISSING\_OTTER') | Reconciliation status |
| tolerance\_threshold | DECIMAL(5,2) | Acceptable variance % (default 2.0) |
| created\_at | DATETIME | Record creation |

## **3.10 file\_processing\_history Table**

| Field | Type | Description |
| :---- | :---- | :---- |
| id | INT AUTO\_INCREMENT PK | Primary key |
| filename | VARCHAR(255) | Original filename |
| file\_checksum | VARCHAR(64) | SHA256 of file content |
| file\_size\_bytes | BIGINT | File size |
| upload\_datetime | DATETIME | Upload to Google Drive |
| processing\_batch\_id | INT FK | FK to processing\_log |
| processing\_status | ENUM('PENDING','PROCESSED','SKIPPED','FAILED') | Status |
| records\_in\_file | INT | Row count |
| records\_processed | INT | Successfully processed |
| records\_rejected | INT | Rejected |
| moved\_to\_processed | BOOLEAN | Moved to /processed folder |
| created\_at | DATETIME | Record creation |

# **4\. Field Mapping**

## **4.1 Complex Calculations**

| Platform | Field | Calculation |
| :---- | :---- | :---- |
| AppFront | gross\_sales | amountBeforeDiscounts \- finalTax \- tip \+ deal discount total \- delivery Price \- delivery Tip |
| AppFront | delivery\_tips\_payable | delivery Price \+ delivery Tip |
| AppFront | discounts | deal discount total \- discountAmount |
| DoorDash | tax | Subtotal tax passed to merchant \+ Commission Tax \+ Customer delivery fee tax |
| DoorDash | tax\_remitted | Subtotal tax remitted \+ Customer fee tax remitted \+ Tax remitted on fees |
| DoorDash | discounts | Sum of all Customer discounts fields \+ DoorDash marketing credit |
| DoorDash | commissions\_fees | Commission \+ Payment processing fee \+ Tablet fee \+ Consumer small order fee \+ Consumer legislative fee |
| DoorDash | delivery\_tips\_payable | Customer delivery fee \+ Courier tip |
| UberEats | tax | Tax on Sales \+ Tax on Order Error Adjustments \+ Tax on Price Adjustments \+ Tax On Offers on items |
| UberEats | discounts | Offers on items (incl. tax) \- Tax On Offers \+ Delivery Offer Redemptions (incl. tax) \- Tax On Delivery Offer |
| GrubHub | tax | subtotal\_sales\_tax \+ self\_delivery\_charge\_tax \+ withheld\_tax |
| GrubHub | discounts | merchant\_funded\_promotion \+ merchant\_funded\_loyalty |
| EZCater | gross\_sales | Food Total \+ Delivery Fee |
| EZCater | commissions\_fees | Commission \+ Payment Transaction Fee \+ Misc Fees |

## **4.2 Channel Routing**

| Source | channel Value | is\_direct | Destination |
| :---- | :---- | :---- | :---- |
| Square file | Square | TRUE | master\_sales |
| Clover file | Clover | TRUE | master\_sales |
| Otter file (Channel=Otter POS) | Otter POS | TRUE | master\_sales |
| Otter file (Channel=Otter Catering) | Otter Catering | TRUE | master\_sales |
| Otter file (Channel=Otter Kiosk) | Otter Kiosk | TRUE | master\_sales |
| Otter file (Channel=Otter Online Ordering) | Otter Online Ordering | TRUE | master\_sales |
| Otter file (Channel=DoorDash) | DoorDash | FALSE | otter\_reconciliation |
| Otter file (Channel=Uber Eats) | Uber Eats | FALSE | otter\_reconciliation |
| Otter file (Channel=Grubhub) | Grubhub | FALSE | otter\_reconciliation |
| Otter file (Channel=EZ Cater) | EZ Cater | FALSE | otter\_reconciliation |
| Otter file (Channel=chonow) | chonow | FALSE | otter\_reconciliation |
| AppFront file | App Front | TRUE | master\_sales |
| DoorDash file | Door Dash | FALSE | master\_sales |
| UberEats file | Uber Eats | FALSE | master\_sales |
| GrubHub file | Grub Hub | FALSE | master\_sales |
| EZCater file | EZ Cater | FALSE | master\_sales |

## **4.3 Data Quality Score Calculation**

Score \= (fields\_populated / expected\_fields) × field\_weights. Weights: location(0.15), order\_id(0.15), date(0.15), gross\_sales(0.15), channel(0.10), tax(0.10), tips(0.05), discounts(0.05), customer\_info(0.05), other(0.05). Score \< 0.7 triggers WARNING; Score \< 0.5 triggers ERROR.

# **5\. Processing Logic**

## **5.1 Daily Workflow**

| Step | Action | On Error |
| :---- | :---- | :---- |
| 1 | Create processing\_log entry (status=RUNNING) | Abort |
| 2 | Scan Google Drive for files matching \[Platform\]\_\[YYYY-MM-DD\].csv | Log, continue |
| 3 | For each file: Check file\_processing\_history for duplicate (filename+checksum) | Skip file |
| 4 | Validate filename format and CSV structure | Log FILE\_FORMAT, skip file |
| 5 | For each row: Calculate source\_row\_checksum (SHA256) | Log, skip row |
| 6 | Check if checksum exists in master\_sales | Log CHECKSUM duplicate, skip row |
| 7 | Parse fields per platform mapping | Log VALIDATION, skip row |
| 8 | Lookup location\_code from locations table | Log MAPPING, skip row |
| 9 | Convert datetime to UTC using location timezone | Log VALIDATION, skip row |
| 10 | Validate: date \>= 2024-01-01, date \<= today+1 | Log DATE\_RANGE, skip row |
| 11 | Check duplicate: channel \+ order\_id | Log DUPLICATE, skip row |
| 12 | Calculate: net\_sales, total\_collected, is\_direct\_channel, data\_quality\_score | Log CALCULATION, skip row |
| 13 | Check threshold (gross\_sales \> 1.5 × prev week avg) | Set validation\_flag, continue |
| 14 | Check negative gross\_sales | Set validation\_flag, continue |
| 15 | Check cross-field rules (e.g., tips \> gross\_sales) | Set validation\_flag, continue |
| 16 | Route Otter records by Channel value | N/A |
| 17 | Insert record | Log, continue |
| 18 | Move file to /processed subfolder | Log warning |
| 19 | Update file\_processing\_history | Log warning |
| 20 | Aggregate to daily\_summary table | Log warning |
| 21 | Update reconciliation\_status (for indirect channels) | Log warning |
| 22 | Update processing\_log (status, counts, duration) | Log critical |
| 23 | Generate JSON report | Log critical |

## **5.2 Validation Rules**

| Rule | Condition | Severity | Action |
| :---- | :---- | :---- | :---- |
| Required Fields | location, channel, order\_id, date, gross\_sales NULL | ERROR | Reject row |
| Date Range | date \< 2024-01-01 OR date \> today+1 | ERROR | Reject row |
| Numeric Format | Monetary field non-numeric | ERROR | Reject row |
| Duplicate Order | channel+order\_id exists | ERROR | Reject row |
| Duplicate Checksum | source\_row\_checksum exists | ERROR | Reject row |
| Location Mapping | Location not in locations table | ERROR | Reject row |
| Threshold Exceeded | gross\_sales \> 1.5 × week avg | WARNING | Flag, insert |
| Negative Gross | gross\_sales \< 0 | WARNING | Flag, insert |
| Tips \> Gross | tips \> gross\_sales | WARNING | Flag, insert |
| High Discount | discounts \> gross\_sales × 0.5 | WARNING | Flag, insert |
| Low Quality Score | data\_quality\_score \< 0.7 | WARNING | Flag, insert |
| Future Date | date \= today+1 | WARNING | Flag, insert |
| Test Order | order\_id contains 'TEST' or gross\_sales \= 0.01 | WARNING | Flag, insert |

## **5.3 Timezone Handling**

1\. Lookup timezone from locations.timezone using location\_code. 2\. Parse source datetime (assume local if no TZ specified). 3\. Convert to UTC → sales\_datetime\_utc. 4\. Extract local date → sales\_date\_local, local time → sales\_time\_local. State mapping: CA/NV/OR/WA → America/Los\_Angeles; AZ → America/Phoenix; TX → America/Chicago; NY/FL → America/New\_York.

## **5.4 Partial File Handling**

Best Practice: Commit successful rows, skip failed rows. Rationale: Maximizes data availability; errors logged individually for resolution. If error rate \> 50% of file, mark file as PARTIAL in processing\_log and flag for manual review.

## **5.5 Late File Handling**

Files ≤7 days late: Process normally. Files \>7 days late: Process with validation\_flag='LATE\_FILE'. Files \>30 days late: Require manual approval before processing.

## **5.6 Duplicate File Handling**

Check file\_processing\_history for matching filename+checksum. If match found: Skip file, log as SKIPPED. If filename matches but checksum differs: Process as new file (likely corrected data), set validation\_flag='RESUBMITTED\_FILE' on all rows.

## **5.7 Test/Void Transaction Handling**

Identify by: order\_id contains 'TEST', 'VOID', 'DEMO'; gross\_sales \= 0.00 or 0.01; customer\_name \= 'Test'. Action: Insert with validation\_flag='TEST\_ORDER'. Excluded from daily\_summary aggregations.

# **6\. Reconciliation**

## **6.1 Reconciliation Logic**

Daily job compares master\_sales (direct platform files) vs otter\_reconciliation (Otter-aggregated data) by date/location/platform. Calculates variance\_amount and variance\_percent. Tolerance: 2% variance acceptable. Status: MATCHED (≤2%), VARIANCE (\>2%), MISSING\_MASTER (no direct data), MISSING\_OTTER (no Otter data).

## **6.2 Reconciliation Query**

SELECT m.sales\_date\_local, m.location\_code, m.channel, SUM(m.gross\_sales) as master\_total, COUNT(\*) as master\_count, COALESCE(o.otter\_total,0) as otter\_total, COALESCE(o.otter\_count,0) as otter\_count, SUM(m.gross\_sales) \- COALESCE(o.otter\_total,0) as variance FROM master\_sales m LEFT JOIN (SELECT sales\_date\_local, location\_code, channel, SUM(gross\_sales) as otter\_total, COUNT(\*) as otter\_count FROM otter\_reconciliation GROUP BY 1,2,3) o ON m.sales\_date\_local=o.sales\_date\_local AND m.location\_code=o.location\_code AND m.channel=o.channel WHERE m.is\_direct\_channel=FALSE GROUP BY 1,2,3;

# **7\. Error Handling & Monitoring**

## **7.1 Error Types**

| Type | Severity | Description | Resolution |
| :---- | :---- | :---- | :---- |
| DUPLICATE | ERROR | order\_id+channel exists | Verify true duplicate vs data issue |
| CHECKSUM | ERROR | source\_row\_checksum exists | Exact duplicate raw data |
| VALIDATION | ERROR | Missing required field, bad data type | Check source format |
| MAPPING | ERROR | Location not found | Add to locations table |
| CALCULATION | ERROR | Derived field computation failed | Check numeric values |
| FILE\_FORMAT | ERROR | CSV parse error, wrong columns | Verify file format |
| DATE\_RANGE | ERROR | Date out of valid range | Check source dates |

## **7.2 Alerting Rules**

| Condition | Alert Level | Action |
| :---- | :---- | :---- |
| Processing not started by 1:00 PM | WARNING | Email notification |
| Processing not complete by 2:00 PM (SLA) | CRITICAL | Email \+ Slack notification |
| Error rate \> 5% for any file | WARNING | Email notification |
| Error rate \> 20% for any file | CRITICAL | Email \+ Slack \+ flag for review |
| Expected file missing | WARNING | Email notification |
| Multiple files missing (\>2) | CRITICAL | Email \+ Slack notification |
| Reconciliation variance \> 5% | WARNING | Email notification |
| Reconciliation variance \> 10% | CRITICAL | Email \+ Slack notification |
| Processing failure (status=FAILED) | CRITICAL | Email \+ Slack \+ page on-call |

## **7.3 End-of-Process Report (JSON)**

{"batch\_id":123,"start":"2025-01-15T12:30:00Z","end":"2025-01-15T12:42:15Z","duration\_sec":735,"status":"SUCCESS","sla\_met":true,"files":{"expected":8,"processed":7,"skipped":0,"missing":\["Clover\_2025-01-14.csv"\]},"records":{"read":6543,"inserted\_master":6312,"inserted\_recon":142,"rejected":89,"flagged":23},"errors\_by\_type":{"DUPLICATE":45,"VALIDATION":32,"MAPPING":12},"by\_platform":\[{"platform":"DoorDash","file":"DoorDash\_2025-01-14.csv","records":1234,"inserted":1198,"rejected":36,"error\_rate":2.9}\],"reconciliation":{"matched":6,"variance":1,"missing":0},"data\_quality":{"avg\_score":0.94,"below\_threshold":3}}

# **8\. Operational Procedures**

## **8.1 Adding New Location**

1\. Insert row into locations table with all platform-specific names. 2\. Verify mapping works by processing test file. 3\. Location will use company-wide average for threshold until 1 week of data exists.

## **8.2 Adding New Platform**

1\. Define field mapping in configuration. 2\. Add platform name column to locations table. 3\. Populate location mappings. 4\. Add to expected files list. 5\. Test with sample file. 6\. Update documentation.

## **8.3 Handling Mapping Errors**

1\. Query import\_errors for error\_type='MAPPING'. 2\. Identify unmapped location name. 3\. Add mapping to locations table (correct platform column). 4\. Records cannot be reprocessed; must wait for next day's file or request re-upload with different filename.

## **8.4 Manual Data Correction**

Direct database updates discouraged. Preferred: Request corrected file from platform, upload with modified filename (e.g., DoorDash\_2025-01-14\_corrected.csv). If direct update required: Document in processing\_log.notes, update updated\_at timestamp.

## **8.5 Backup & Recovery**

Backup: Daily full backup at 3:00 AM UTC, retained 90 days. Transaction logs retained 7 days. Recovery: Point-in-time recovery available within 7 days. Full restore from daily backup within 90 days. RTO: 4 hours. RPO: 24 hours.

# **9\. Security & Compliance**

## **9.1 Data Classification**

| Classification | Fields | Handling |
| :---- | :---- | :---- |
| PII | customer\_name, customer\_phone, customer\_email | No special encryption (per requirements); document for CCPA |
| Financial | All monetary fields | Standard protection |
| Operational | All other fields | Standard protection |

## **9.2 Access Controls**

Database: MySQL user authentication, SSL required for connections, IP whitelist for allowed connections. Google Drive: Folder-level access control, audit logging enabled. No application-level user management required (private hosting).

## **9.3 Audit Logging**

All queries logged to MySQL general log (retained 30 days). Processing activity logged to processing\_log table. File operations logged to file\_processing\_history. Error details logged to import\_errors.

## **9.4 Data Deletion (CCPA)**

If deletion request received: 1\. Identify records by customer\_email or customer\_phone. 2\. Set customer\_name='\[DELETED\]', customer\_phone=NULL, customer\_email=NULL. 3\. Log deletion in audit table. 4\. Retain transaction data for financial reporting.

# **10\. Performance & Scalability**

## **10.1 Capacity Planning**

| Metric | Current | Year 1 | Year 3 | Year 5 |
| :---- | :---- | :---- | :---- | :---- |
| Daily transactions | 6,000 | 7,500 | 12,000 | 20,000 |
| Total records | 3M | 5.5M | 14M | 25M |
| Storage (data) | 2 GB | 4 GB | 10 GB | 18 GB |
| Storage (indexes) | 1 GB | 2 GB | 5 GB | 9 GB |
| Daily processing time | 15 min | 20 min | 30 min | 45 min |

## **10.2 Performance Targets**

| Operation | Target | Maximum |
| :---- | :---- | :---- |
| Daily processing (SLA) | \< 1 hour | 2 hours |
| Dashboard query (simple) | \< 2 seconds | 5 seconds |
| Dashboard query (complex) | \< 10 seconds | 30 seconds |
| Daily summary refresh | \< 5 minutes | 15 minutes |
| Reconciliation job | \< 10 minutes | 30 minutes |

## **10.3 Archival Strategy**

Data \> 3 years old: Move to master\_sales\_archive table (same structure). Archived data excluded from daily queries but available for historical analysis. Partitioning enables efficient archival by dropping old partitions.

# **11\. Testing Requirements**

## **11.1 Test Cases**

| ID | Category | Test Case | Expected Result |
| :---- | :---- | :---- | :---- |
| TC-01 | Parsing | Valid CSV for each platform | All fields mapped correctly |
| TC-02 | Parsing | CSV with missing columns | FILE\_FORMAT error logged |
| TC-03 | Parsing | CSV with extra columns | Process successfully, ignore extra |
| TC-04 | Parsing | Empty CSV file | Skip with warning |
| TC-05 | Validation | Missing required field | VALIDATION error, row rejected |
| TC-06 | Validation | Invalid date format | VALIDATION error, row rejected |
| TC-07 | Validation | Date before 2024-01-01 | DATE\_RANGE error, row rejected |
| TC-08 | Validation | Future date (tomorrow) | Flag WARNING, row inserted |
| TC-09 | Duplicate | Same order\_id+channel | DUPLICATE error, row rejected |
| TC-10 | Duplicate | Same checksum different order\_id | CHECKSUM error, row rejected |
| TC-11 | Mapping | Unknown location name | MAPPING error, row rejected |
| TC-12 | Threshold | Gross sales \> 1.5x average | Flag set, row inserted |
| TC-13 | Threshold | Negative gross sales | Flag set, row inserted |
| TC-14 | Routing | Otter record with DoorDash channel | Inserted to otter\_reconciliation |
| TC-15 | Timezone | CA location | UTC \= local \+ 7/8 hours |
| TC-16 | Calculation | Net sales calculation | gross \- adjustments \- discounts |
| TC-17 | Aggregation | Daily summary | Totals match sum of transactions |
| TC-18 | Reconciliation | Matching records exist | Status \= MATCHED |
| TC-19 | File Handling | Duplicate file upload | File skipped |
| TC-20 | File Handling | Late file (\>7 days) | Processed with flag |

## **11.2 UAT Checklist**

| Item | Verified |
| :---- | :---- |
| All 8 platforms process successfully | \[ \] |
| Location mapping 100% for all 49 locations | \[ \] |
| Calculated fields match manual verification | \[ \] |
| Duplicate detection works correctly | \[ \] |
| Threshold flagging works correctly | \[ \] |
| Daily summary totals match transaction totals | \[ \] |
| Reconciliation identifies variances correctly | \[ \] |
| Error logging captures all required fields | \[ \] |
| End-of-process report complete and accurate | \[ \] |
| Looker Studio connected and querying successfully | \[ \] |
| Historical data (2024-2025) loaded and verified | \[ \] |

# **12\. Acceptance Criteria**

| ID | Criterion | Validation |
| :---- | :---- | :---- |
| AC-01 | All 8 platform CSVs parsed correctly | Process sample files |
| AC-02 | Location mapping 100% accurate | Verify all 49 locations |
| AC-03 | Otter routing correct by Channel | Test all channel values |
| AC-04 | Duplicate order\_id+channel rejected | Insert duplicate test |
| AC-05 | Duplicate checksum rejected | Insert same raw data |
| AC-06 | Calculated fields accurate | Manual calculation check |
| AC-07 | UTC and local timezone correct | Cross-timezone tests |
| AC-08 | Threshold flagging works | Test with known breaches |
| AC-09 | Data quality score calculated | Verify scoring logic |
| AC-10 | Errors logged with full context | Review error table |
| AC-11 | Daily summary aggregates correct | Sum verification |
| AC-12 | Reconciliation status accurate | Variance calculation check |
| AC-13 | End-of-process report complete | Verify JSON structure |
| AC-14 | File history tracked | Check file\_processing\_history |
| AC-15 | Processing completes within SLA | Time \< 2 hours |
| AC-16 | Historical data loaded (2024-2025) | Record count check |
| AC-17 | Looker Studio queryable | Run test queries |

# **13\. Risks & Mitigations**

| Risk | Probability | Impact | Mitigation |
| :---- | :---- | :---- | :---- |
| Platform changes file format | Medium | High | Schema validation; alert on new columns; periodic review |
| Incomplete location mapping | High | Medium | Pre-launch validation; alert on MAPPING errors |
| New Otter channel values | Medium | Medium | Alert on unknown channels; configurable routing |
| Late/missing files | Medium | Low | Missing file alerts; allow late processing |
| Historical data quality issues | Medium | Medium | Sample validation before bulk load; iterative cleansing |
| Threshold baseline insufficient | Low | Low | Use company average for new locations |
| Processing performance degradation | Low | Medium | Partitioning; index maintenance; monitoring |
| Reconciliation false positives | Medium | Low | Adjustable tolerance; manual review workflow |

# **14\. Assumptions & Constraints**

## **14.1 Assumptions**

| ID | Assumption |
| :---- | :---- |
| A-01 | Historical files (2024-2025) available in same format as current |
| A-02 | Complete location mapping (49 × 8\) provided before development |
| A-03 | Platform file structures stable; changes communicated in advance |
| A-04 | Files uploaded to Google Drive by 12:00 PM daily |
| A-05 | Clover integration deferred until phaseout finalized |
| A-06 | Otter channel list complete and stable |
| A-07 | All monetary values in USD |
| A-08 | Source timestamps in location local time unless specified |
| A-09 | No order amendments after initial submission |

## **14.2 Constraints**

| ID | Constraint |
| :---- | :---- |
| C-01 | Processed files cannot be deleted from Google Drive |
| C-02 | No delete & reload reprocessing capability |
| C-03 | Earliest valid date: January 1, 2024 |
| C-04 | No user management (private hosting) |
| C-05 | No PII encryption required |
| C-06 | Immutable transaction records (no updates to core data) |

# **15\. Future Considerations**

| Item | Priority | Description |
| :---- | :---- | :---- |
| Platform APIs | High | Replace CSV uploads with direct API integration |
| Real-time streaming | Medium | Near-real-time data via webhooks or streaming |
| Auto-reconciliation | Medium | Automated matching of master vs otter records |
| Item-level data | Medium | Line-item details beyond ticket-level |
| Alerting system | High | Email/Slack notifications for errors |
| Data quality dashboard | Medium | Visual monitoring of quality scores |
| Additional platforms | Low | Support for new delivery platforms |
| Predictive analytics | Low | ML-based sales forecasting |
| Mobile reporting | Low | Mobile-optimized dashboards |

# **16\. Glossary**

| Term | Definition |
| :---- | :---- |
| AOV | Average Order Value \- gross\_sales / transaction\_count |
| Direct Channel | Sales through Hummus Republic systems (POS, website) |
| ETL | Extract, Transform, Load \- data integration process |
| Indirect Channel | Sales through third-party platforms (DoorDash, etc.) |
| PII | Personally Identifiable Information |
| POS | Point of Sale \- in-store transaction system |
| Reconciliation | Comparing data sources for consistency |
| RTO | Recovery Time Objective \- max acceptable downtime |
| RPO | Recovery Point Objective \- max acceptable data loss |
| SLA | Service Level Agreement \- performance commitment |
| UTC | Coordinated Universal Time \- standard timezone reference |

# **17\. Document History**

| Version | Date | Changes |
| :---- | :---- | :---- |
| 1.0 | Nov 2025 | Initial draft |
| 2.0 | Nov 2025 | Added: timezone handling, processing\_log, thresholds, JSON schemas |
| 3.0 | Nov 2025 | Added: data quality score, checksums, reconciliation tables, daily\_summary, file history, test cases, operational procedures, security, performance targets, archival, alerting, CSV headers |

# **18\. Database DDL**

\-- LOCATIONS TABLECREATE TABLE locations (  location\_code VARCHAR(20) PRIMARY KEY,  location\_name VARCHAR(100) NOT NULL,  state VARCHAR(2) NOT NULL,  timezone VARCHAR(50) NOT NULL DEFAULT 'America/Los\_Angeles',  is\_active BOOLEAN NOT NULL DEFAULT TRUE,  otter\_name VARCHAR(100), clover\_name VARCHAR(100), square\_name VARCHAR(100),  appfront\_name VARCHAR(100), doordash\_name VARCHAR(100), ubereats\_name VARCHAR(100),  grubhub\_name VARCHAR(100), ezcater\_name VARCHAR(100),  created\_at DATETIME NOT NULL DEFAULT CURRENT\_TIMESTAMP,  updated\_at DATETIME NOT NULL DEFAULT CURRENT\_TIMESTAMP ON UPDATE CURRENT\_TIMESTAMP);-- PROCESSING LOG TABLECREATE TABLE processing\_log (  batch\_id INT AUTO\_INCREMENT PRIMARY KEY,  start\_datetime DATETIME NOT NULL,  end\_datetime DATETIME,  status ENUM('RUNNING','SUCCESS','PARTIAL','FAILED') DEFAULT 'RUNNING',  files\_expected INT DEFAULT 0, files\_processed INT DEFAULT 0, files\_skipped INT DEFAULT 0,  records\_read INT DEFAULT 0, records\_inserted\_master INT DEFAULT 0,  records\_inserted\_recon INT DEFAULT 0, records\_rejected INT DEFAULT 0, records\_flagged INT DEFAULT 0,  error\_count INT DEFAULT 0, processing\_duration\_sec INT,  report\_json JSON);-- FILE PROCESSING HISTORY TABLECREATE TABLE file\_processing\_history (  id INT AUTO\_INCREMENT PRIMARY KEY,  filename VARCHAR(255) NOT NULL,  file\_checksum VARCHAR(64) NOT NULL,  file\_size\_bytes BIGINT,  upload\_datetime DATETIME,  processing\_batch\_id INT,  processing\_status ENUM('PENDING','PROCESSED','SKIPPED','FAILED') DEFAULT 'PENDING',  records\_in\_file INT, records\_processed INT, records\_rejected INT,  moved\_to\_processed BOOLEAN DEFAULT FALSE,  created\_at DATETIME NOT NULL DEFAULT CURRENT\_TIMESTAMP,  UNIQUE INDEX idx\_file\_checksum (filename, file\_checksum),  FOREIGN KEY (processing\_batch\_id) REFERENCES processing\_log(batch\_id));-- MASTER SALES TABLE (with partitioning)CREATE TABLE master\_sales (  id INT AUTO\_INCREMENT,  processing\_batch\_id INT NOT NULL,  location\_code VARCHAR(20) NOT NULL,  location\_name VARCHAR(100) NOT NULL,  original\_location\_name VARCHAR(200),  channel VARCHAR(50) NOT NULL,  is\_direct\_channel BOOLEAN NOT NULL,  order\_id VARCHAR(100) NOT NULL,  order\_type VARCHAR(50),  sales\_date\_local DATE NOT NULL,  sales\_time\_local TIME,  sales\_datetime\_utc DATETIME NOT NULL,  gross\_sales DECIMAL(10,2) NOT NULL DEFAULT 0.00,  self\_delivery\_charges DECIMAL(10,2) NOT NULL DEFAULT 0.00,  adjustments DECIMAL(10,2) NOT NULL DEFAULT 0.00,  tax DECIMAL(10,2) NOT NULL DEFAULT 0.00,  tax\_remitted DECIMAL(10,2) NOT NULL DEFAULT 0.00,  tips DECIMAL(10,2) NOT NULL DEFAULT 0.00,  discounts DECIMAL(10,2) NOT NULL DEFAULT 0.00,  commissions\_fees DECIMAL(10,2) NOT NULL DEFAULT 0.00,  marketing\_fees DECIMAL(10,2) NOT NULL DEFAULT 0.00,  delivery\_tips\_payable DECIMAL(10,2) NOT NULL DEFAULT 0.00,  customer\_name VARCHAR(200), customer\_phone VARCHAR(50), customer\_email VARCHAR(200),  net\_sales DECIMAL(10,2) NOT NULL DEFAULT 0.00,  total\_collected DECIMAL(10,2) NOT NULL DEFAULT 0.00,  validation\_flag VARCHAR(50),  data\_quality\_score DECIMAL(3,2) NOT NULL DEFAULT 1.00,  source\_row\_checksum VARCHAR(64) NOT NULL,  import\_datetime DATETIME NOT NULL DEFAULT CURRENT\_TIMESTAMP,  import\_filename VARCHAR(255) NOT NULL,  created\_at DATETIME NOT NULL DEFAULT CURRENT\_TIMESTAMP,  updated\_at DATETIME NOT NULL DEFAULT CURRENT\_TIMESTAMP ON UPDATE CURRENT\_TIMESTAMP,  PRIMARY KEY (id, sales\_date\_local),  UNIQUE INDEX idx\_channel\_order (channel, order\_id, sales\_date\_local),  INDEX idx\_location\_date (location\_code, sales\_date\_local),  INDEX idx\_batch (processing\_batch\_id),  INDEX idx\_validation (validation\_flag),  INDEX idx\_checksum (source\_row\_checksum)) PARTITION BY RANGE (YEAR(sales\_date\_local)\*100+MONTH(sales\_date\_local)) (  PARTITION p202401 VALUES LESS THAN (202402),  PARTITION p202402 VALUES LESS THAN (202403),  PARTITION p202403 VALUES LESS THAN (202404),  PARTITION p202404 VALUES LESS THAN (202405),  PARTITION p202405 VALUES LESS THAN (202406),  PARTITION p202406 VALUES LESS THAN (202407),  PARTITION p202407 VALUES LESS THAN (202408),  PARTITION p202408 VALUES LESS THAN (202409),  PARTITION p202409 VALUES LESS THAN (202410),  PARTITION p202410 VALUES LESS THAN (202411),  PARTITION p202411 VALUES LESS THAN (202412),  PARTITION p202412 VALUES LESS THAN (202501),  PARTITION p202501 VALUES LESS THAN (202502),  PARTITION p202502 VALUES LESS THAN (202503),  PARTITION p202503 VALUES LESS THAN (202504),  PARTITION p202504 VALUES LESS THAN (202505),  PARTITION p202505 VALUES LESS THAN (202506),  PARTITION p202506 VALUES LESS THAN (202507),  PARTITION p202507 VALUES LESS THAN (202508),  PARTITION p202508 VALUES LESS THAN (202509),  PARTITION p202509 VALUES LESS THAN (202510),  PARTITION p202510 VALUES LESS THAN (202511),  PARTITION p202511 VALUES LESS THAN (202512),  PARTITION p202512 VALUES LESS THAN (202601),  PARTITION pmax VALUES LESS THAN MAXVALUE);-- OTTER RECONCILIATION TABLE (same structure)CREATE TABLE otter\_reconciliation LIKE master\_sales;-- IMPORT ERRORS TABLECREATE TABLE import\_errors (  id INT AUTO\_INCREMENT PRIMARY KEY,  batch\_id INT NOT NULL,  error\_datetime DATETIME NOT NULL DEFAULT CURRENT\_TIMESTAMP,  source\_filename VARCHAR(255) NOT NULL,  row\_number INT,  order\_id VARCHAR(100),  error\_type ENUM('DUPLICATE','CHECKSUM','VALIDATION','MAPPING','CALCULATION','FILE\_FORMAT','DATE\_RANGE') NOT NULL,  error\_severity ENUM('ERROR','WARNING') NOT NULL DEFAULT 'ERROR',  error\_message TEXT,  raw\_data JSON,  created\_at DATETIME NOT NULL DEFAULT CURRENT\_TIMESTAMP,  INDEX idx\_batch (batch\_id),  INDEX idx\_error\_type (error\_type),  FOREIGN KEY (batch\_id) REFERENCES processing\_log(batch\_id));-- LOCATION THRESHOLDS TABLECREATE TABLE location\_thresholds (  location\_code VARCHAR(20) NOT NULL,  week\_start\_date DATE NOT NULL,  avg\_gross\_sales DECIMAL(10,2) NOT NULL,  median\_gross\_sales DECIMAL(10,2),  std\_dev\_gross\_sales DECIMAL(10,2),  transaction\_count INT NOT NULL,  threshold\_multiplier DECIMAL(3,2) NOT NULL DEFAULT 1.50,  calculated\_threshold DECIMAL(10,2) NOT NULL,  PRIMARY KEY (location\_code, week\_start\_date),  FOREIGN KEY (location\_code) REFERENCES locations(location\_code));-- DAILY SUMMARY TABLECREATE TABLE daily\_summary (  id INT AUTO\_INCREMENT PRIMARY KEY,  summary\_date DATE NOT NULL,  location\_code VARCHAR(20) NOT NULL,  channel VARCHAR(50) NOT NULL,  is\_direct\_channel BOOLEAN NOT NULL,  transaction\_count INT NOT NULL DEFAULT 0,  gross\_sales\_total DECIMAL(12,2) NOT NULL DEFAULT 0.00,  net\_sales\_total DECIMAL(12,2) NOT NULL DEFAULT 0.00,  tax\_total DECIMAL(12,2) NOT NULL DEFAULT 0.00,  tips\_total DECIMAL(12,2) NOT NULL DEFAULT 0.00,  discounts\_total DECIMAL(12,2) NOT NULL DEFAULT 0.00,  commissions\_fees\_total DECIMAL(12,2) NOT NULL DEFAULT 0.00,  avg\_order\_value DECIMAL(10,2),  flagged\_count INT NOT NULL DEFAULT 0,  created\_at DATETIME NOT NULL DEFAULT CURRENT\_TIMESTAMP,  UNIQUE INDEX idx\_date\_loc\_chan (summary\_date, location\_code, channel),  FOREIGN KEY (location\_code) REFERENCES locations(location\_code));-- RECONCILIATION STATUS TABLECREATE TABLE reconciliation\_status (  id INT AUTO\_INCREMENT PRIMARY KEY,  reconciliation\_date DATE NOT NULL,  location\_code VARCHAR(20) NOT NULL,  platform VARCHAR(50) NOT NULL,  master\_gross\_sales DECIMAL(12,2), master\_transaction\_count INT,  otter\_gross\_sales DECIMAL(12,2), otter\_transaction\_count INT,  variance\_amount DECIMAL(12,2), variance\_percent DECIMAL(5,2),  status ENUM('MATCHED','VARIANCE','MISSING\_MASTER','MISSING\_OTTER') NOT NULL,  tolerance\_threshold DECIMAL(5,2) NOT NULL DEFAULT 2.00,  created\_at DATETIME NOT NULL DEFAULT CURRENT\_TIMESTAMP,  UNIQUE INDEX idx\_date\_loc\_plat (reconciliation\_date, location\_code, platform),  FOREIGN KEY (location\_code) REFERENCES locations(location\_code));

# **19\. Machine-Readable Schemas**

## **19.1 master\_sales Record Schema**

{"$schema":"http://json-schema.org/draft-07/schema\#","type":"object","required":\["location\_code","channel","order\_id","sales\_date\_local","sales\_datetime\_utc","gross\_sales","is\_direct\_channel","source\_row\_checksum"\],"properties":{"location\_code":{"type":"string","maxLength":20},"channel":{"type":"string","enum":\["Square","Clover","Otter POS","Otter Catering","Otter Kiosk","Otter Online Ordering","App Front","Door Dash","Uber Eats","Grub Hub","EZ Cater"\]},"order\_id":{"type":"string","maxLength":100},"sales\_date\_local":{"type":"string","format":"date"},"sales\_datetime\_utc":{"type":"string","format":"date-time"},"gross\_sales":{"type":"number"},"is\_direct\_channel":{"type":"boolean"},"validation\_flag":{"type":\["string","null"\],"enum":\["THRESHOLD\_EXCEEDED","NEGATIVE\_GROSS","TIPS\_EXCEED\_GROSS","HIGH\_DISCOUNT","LOW\_QUALITY","LATE\_FILE","RESUBMITTED\_FILE","TEST\_ORDER",null\]},"data\_quality\_score":{"type":"number","minimum":0,"maximum":1}}}

## **19.2 Configuration Objects**

{"channels":{"direct":\["Square","Clover","Otter POS","Otter Catering","Otter Kiosk","Otter Online Ordering","App Front"\],"indirect":\["Door Dash","Uber Eats","Grub Hub","EZ Cater"\]},"otter\_routing":{"master":\["Otter POS","Otter Catering","Otter Kiosk","Otter Online Ordering"\],"reconciliation":\["DoorDash","Uber Eats","Grubhub","EZ Cater","chonow"\]},"timezones":{"CA":"America/Los\_Angeles","AZ":"America/Phoenix","NV":"America/Los\_Angeles","TX":"America/Chicago","NY":"America/New\_York"},"thresholds":{"gross\_sales\_multiplier":1.5,"reconciliation\_tolerance\_pct":2.0,"late\_file\_days":7,"very\_late\_file\_days":30,"high\_error\_rate\_pct":5,"critical\_error\_rate\_pct":20},"sla":{"processing\_complete\_by":"14:00","processing\_warning\_at":"13:00"},"validation\_flags":\["THRESHOLD\_EXCEEDED","NEGATIVE\_GROSS","TIPS\_EXCEED\_GROSS","HIGH\_DISCOUNT","LOW\_QUALITY","LATE\_FILE","RESUBMITTED\_FILE","TEST\_ORDER"\]}

## **19.3 Processing Report Schema**

{"$schema":"http://json-schema.org/draft-07/schema\#","type":"object","required":\["batch\_id","start","end","status","files","records"\],"properties":{"batch\_id":{"type":"integer"},"start":{"type":"string","format":"date-time"},"end":{"type":"string","format":"date-time"},"duration\_sec":{"type":"integer"},"status":{"type":"string","enum":\["SUCCESS","PARTIAL","FAILED"\]},"sla\_met":{"type":"boolean"},"files":{"type":"object","properties":{"expected":{"type":"integer"},"processed":{"type":"integer"},"skipped":{"type":"integer"},"missing":{"type":"array","items":{"type":"string"}}}},"records":{"type":"object","properties":{"read":{"type":"integer"},"inserted\_master":{"type":"integer"},"inserted\_recon":{"type":"integer"},"rejected":{"type":"integer"},"flagged":{"type":"integer"}}},"errors\_by\_type":{"type":"object"},"by\_platform":{"type":"array"},"reconciliation":{"type":"object"},"data\_quality":{"type":"object"}}}

# **20\. Data Flow Diagram**

┌─────────────────────────────────────────────────────────────────────────────────┐│                              DATA FLOW OVERVIEW                                  │├─────────────────────────────────────────────────────────────────────────────────┤│                                                                                  ││  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐                            ││  │  Square  │ │  Otter   │ │ AppFront │ │  Clover  │  DIRECT CHANNELS           ││  └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘                            ││       │            │            │            │                                   ││  ┌────┴────┐ ┌─────┴────┐ ┌─────┴────┐ ┌─────┴────┐                             ││  │DoorDash │ │ UberEats │ │ GrubHub  │ │ EZCater  │  INDIRECT CHANNELS          ││  └────┬────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘                             ││       │           │            │            │                                    ││       └───────────┴─────┬──────┴────────────┘                                   ││                         ▼                                                        ││              ┌─────────────────────┐                                            ││              │    Google Drive     │  CSV Files (daily upload by noon)          ││              │   /uploads folder   │                                            ││              └──────────┬──────────┘                                            ││                         │                                                        ││                         ▼                                                        ││              ┌─────────────────────┐                                            ││              │   ETL PROCESSOR     │  Scheduled job (runs after noon)           ││              │  ┌───────────────┐  │                                            ││              │  │ Parse CSV     │  │                                            ││              │  │ Validate      │  │                                            ││              │  │ Transform     │  │                                            ││              │  │ Map Locations │  │                                            ││              │  │ Check Dupes   │  │                                            ││              │  │ Calculate     │  │                                            ││              │  │ Route         │  │                                            ││              │  └───────────────┘  │                                            ││              └──────────┬──────────┘                                            ││                         │                                                        ││         ┌───────────────┼───────────────┐                                       ││         ▼               ▼               ▼                                        ││  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐                                ││  │master\_sales │ │   otter\_    │ │  import\_    │                                ││  │             │ │reconciliation│ │  errors     │                                ││  └──────┬──────┘ └──────┬──────┘ └─────────────┘                                ││         │               │                                                        ││         └───────┬───────┘                                                        ││                 ▼                                                                 ││         ┌─────────────┐                                                          ││         │daily\_summary│  Aggregated data                                         ││         └──────┬──────┘                                                          ││                │                                                                 ││                ▼                                                                 ││  ┌─────────────────────────────────────┐                                        ││  │         DATA CONSUMERS              │                                        ││  │  ┌─────────────┐  ┌──────────────┐  │                                        ││  │  │Looker Studio│  │ AI Analytics │  │                                        ││  │  └─────────────┘  └──────────────┘  │                                        ││  └─────────────────────────────────────┘                                        ││                                                                                  │└─────────────────────────────────────────────────────────────────────────────────┘

# **21\. Contact & Escalation**

| Issue Type | First Contact | Escalation | Response Time |
| :---- | :---- | :---- | :---- |
| Missing file | Operations Team | IT Manager | 4 hours |
| Processing failure | IT Support | IT Manager | 2 hours |
| Data quality issue | Business Analyst | Operations Manager | 8 hours |
| Location mapping error | Business Analyst | Operations Manager | 4 hours |
| Reconciliation variance | Finance Team | CFO | 24 hours |
| System outage | IT Support | IT Director | 1 hour |
| Security incident | IT Security | CTO | Immediate |

