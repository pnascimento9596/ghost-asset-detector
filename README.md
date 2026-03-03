# Ghost Asset Detector

**Detect ghost assets and inventory discrepancies in healthcare equipment databases to right-size clinical engineering service contracts.**

![Python](https://img.shields.io/badge/python-3.11+-blue.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)
![Tests](https://img.shields.io/badge/tests-69%20passed-brightgreen.svg)

## The Ghost Asset Problem

Hospital equipment inventories are notoriously inaccurate. Over time, devices are disposed of, transferred between departments, lost, or replaced — but their records remain in the Computerized Maintenance Management System (CMMS). These "ghost assets" are equipment records that no longer correspond to a physical device in the facility. They accumulate silently, often for years, because no single system or process catches them.

The financial impact is significant. When hospitals negotiate Clinical Engineering (CE) service contracts — which can range from $10M to $20M+ annually for a large health system — the device count in the CMMS directly drives the contract scope and price. Every ghost asset inflates the count, and contract vendors have no incentive to question it. A hospital paying for full-service coverage on a ventilator that was disposed of three years ago is wasting $4,000-$8,000 per year on that single device. Multiply that across thousands of ghost assets and the waste becomes substantial.

**In a real engagement, this methodology identified 20,000+ ghost assets in a 70,000-item inventory, contributing to the evaluation of a $20.4M clinical engineering service contract.** Beyond contract savings, ghost assets create Joint Commission compliance risks (maintenance records can't exist for equipment that doesn't exist), distort capital planning (replacement forecasts based on inflated installed base), and waste clinical engineering labor (technicians searching for devices that aren't there).

## How It Works

The Ghost Asset Detector uses a **multi-signal detection engine** that evaluates each equipment record against seven independent indicators of ghost status. Rather than relying on any single data point — which would produce too many false positives — the engine aggregates evidence across signals and calculates a weighted confidence score (0-100) for each asset.

Assets scoring **60 or above** are classified as **Ghost** (high confidence, recommended for immediate removal). Assets scoring **30-59** are classified as **Suspect** (moderate evidence, requires physical verification). Assets below 30 are classified as **Clean**.

## Features

- Multi-signal ghost asset detection with weighted confidence scoring
- Seven detection signals covering status, maintenance, age, location, contracts, and duplicates
- Discrepancy classification into specific categories (disposed, transferred, lost, end-of-life, duplicate, data error)
- Financial impact analysis: contract cost on ghost assets, vendor-level breakdown, right-sizing projections
- Professional markdown report generation with executive summary and recommendations
- Data quality validation and manufacturer name standardization
- Comprehensive test suite (69 tests)

## Installation

```bash
git clone https://github.com/yourusername/ghost-asset-detector.git
cd ghost-asset-detector
pip install -r requirements.txt
```

## Usage

### Run the full analysis pipeline

```bash
python examples/run_analysis.py
```

This loads the sample data, runs detection, classifies discrepancies, calculates financial impact, and generates a report at `output/ghost_asset_report.md`.

### Run tests

```bash
pytest tests/ -v
```

### Sample Output

```
============================================================
GHOST ASSET DETECTION ANALYSIS
============================================================

Loading data...
  Equipment inventory: 2,500 assets
  Service contracts: 1,979 records
  Work orders: 8,748 records
  Department census: 15 departments

Running ghost asset detection...
  Ghost assets: 501 (20.0%)
  Suspect assets: 63
  Clean assets: 1,936

Calculating financial impact...
  Current annual contract value: $8,588,018.09
  Annual cost on ghost assets: $1,907,806.06
  Projected savings: $1,907,806.06 (22.2% reduction)

============================================================
ANALYSIS COMPLETE
============================================================
```

## Architecture

```
src/
├── inventory_loader.py      # Load, validate, and standardize input CSVs
├── ghost_detector.py         # Multi-signal detection engine with confidence scoring
├── discrepancy_classifier.py # Categorize ghost/suspect assets by root cause
├── contract_impact.py        # Financial impact and right-sizing analysis
└── report.py                 # Markdown report generation
```

**Data Flow:**

```
CSV Files → inventory_loader → ghost_detector → discrepancy_classifier → contract_impact → report
```

1. **inventory_loader** reads and validates all four data sources, standardizes manufacturer names, and reports data quality issues
2. **ghost_detector** runs seven detection signals against each asset, calculates a weighted confidence score, and classifies assets as Ghost/Suspect/Clean
3. **discrepancy_classifier** assigns a specific category to each flagged asset (e.g., Ghost - Disposed, Ghost - Transferred, Duplicate Record)
4. **contract_impact** calculates the financial cost of ghost assets on service contracts, broken down by vendor, equipment type, coverage type, and risk category
5. **report** generates a professional markdown report with executive summary, methodology, findings, and recommendations

## Data Dictionary

### equipment_inventory.csv (2,500 rows)

| Column | Description |
|--------|-------------|
| asset_id | Unique equipment identifier (EQ-XXXXX) |
| asset_tag | Physical barcode tag number |
| equipment_type | Device category (e.g., Infusion Pump, Ventilator, CT Scanner) |
| manufacturer | Equipment manufacturer |
| model | Device model name |
| serial_number | Manufacturer serial number |
| department | Assigned hospital department |
| building | Building location |
| floor | Floor number |
| room | Room number |
| acquisition_date | Date equipment was acquired |
| acquisition_cost | Original purchase price |
| useful_life_years | Expected service life in years |
| depreciation_status | Active or Fully Depreciated |
| equipment_status | Active, Inactive, Disposed, Transferred, Missing, Decommissioned |
| risk_category | Critical, High, Medium, or Low |
| last_pm_date | Date of last preventive maintenance |
| next_pm_due | Next scheduled PM date |
| ownership_type | Owned, Leased, Rental, or Donated |

### service_contract_coverage.csv (~1,900 rows)

| Column | Description |
|--------|-------------|
| contract_id | Contract identifier |
| contract_name | Descriptive contract name |
| vendor_name | Service contract vendor |
| asset_id | Linked equipment asset ID |
| equipment_type | Device category |
| coverage_type | Full Service, PM Only, Parts Only, or Time & Materials |
| monthly_cost | Monthly contract cost for this asset |
| annual_cost | Annual contract cost for this asset |
| contract_start_date | Contract start date |
| contract_end_date | Contract end date |
| response_time_sla | Response time SLA (2hr, 4hr, 8hr, Next Business Day) |
| includes_parts | Whether parts are included in coverage |

### work_order_history.csv (~8,700 rows)

| Column | Description |
|--------|-------------|
| wo_number | Work order number |
| asset_id | Linked equipment asset ID |
| wo_date | Date work was performed |
| wo_type | PM, Corrective Maintenance, Safety Inspection, etc. |
| technician_id | Assigned technician |
| labor_hours | Hours of labor |
| parts_cost | Cost of parts used |
| total_cost | Total work order cost |
| wo_status | Complete, Open, Cancelled, Parts on Order |
| failure_code | Failure code or PM reason |
| resolution | Description of work performed |

### department_census.csv (15 rows)

| Column | Description |
|--------|-------------|
| department | Department name |
| department_status | Active, Closed, or Relocated |
| active_beds | Number of active beds |
| equipment_count_benchmark_per_bed | Expected equipment per bed |
| high_risk_equipment_count | Count of high-risk devices |
| notes | Additional context |

## Detection Signals

| Signal | Weight | Description |
|--------|--------|-------------|
| STATUS_MISMATCH | 30 | Status is Disposed, Decommissioned, Transferred, or Missing |
| NO_WORK_ORDERS | 25 | No work orders in 18+ months |
| DUPLICATE_SERIAL | 25 | Multiple records share the same serial number |
| PAST_USEFUL_LIFE | 20 | Age exceeds useful life + 3 years with no recent PM |
| DEPARTMENT_INVALID | 15 | Assigned to a Closed or Relocated department |
| EQUIPMENT_DEPT_MISMATCH | 10 | Equipment type inconsistent with department |
| NO_CONTRACT_CRITICAL | 10 | Critical-risk equipment with no service contract |

## Author

**Paulo Nascimento** — [LinkedIn](https://www.linkedin.com/in/paulonascimento/)

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.

---

> For the unified clinical engineering intelligence platform that incorporates and extends this analysis, see [CEIntel](https://github.com/pnascimento9596/ceintel) · [Live Demo](https://ceintel-rfp.streamlit.app)
