# Equipment Inventory Ghost Asset Detector

## Purpose
A Python tool that detects ghost assets and inventory discrepancies in healthcare equipment databases by cross-referencing equipment lists against service contracts and maintenance records. Built by a healthcare procurement analyst who identified 20,000+ ghost assets in a 70,000-item hospital equipment inventory, reducing a $20.4M service contract scope.

## Tech Stack
- Python 3.11+
- pandas for all data manipulation
- matplotlib + seaborn for visualizations
- pytest for testing

## Project Structure
```
ghost-asset-detector/
├── CLAUDE.md
├── README.md
├── LICENSE
├── requirements.txt
├── .gitignore
├── src/
│   ├── __init__.py
│   ├── inventory_loader.py
│   ├── ghost_detector.py
│   ├── discrepancy_classifier.py
│   ├── contract_impact.py
│   └── report.py
├── data/
│   └── sample_data/
│       ├── equipment_inventory.csv
│       ├── service_contract_coverage.csv
│       ├── work_order_history.csv
│       └── department_census.csv
├── tests/
│   ├── __init__.py
│   ├── test_ghost_detector.py
│   ├── test_contract_impact.py
│   └── test_discrepancy_classifier.py
├── output/
│   └── .gitkeep
└── examples/
    └── run_analysis.py
```

## Commands
- Install: `pip install -r requirements.txt`
- Run full analysis: `python examples/run_analysis.py`
- Run tests: `pytest tests/ -v`
- Run single test: `pytest tests/test_ghost_detector.py -v`

## Code Standards
- Use type hints on ALL function signatures and return types
- Use pathlib for all file paths, never os.path
- Use pandas DataFrames, never raw lists/dicts for tabular data
- Docstrings: Google style, on every public function
- No inline comments unless explaining non-obvious domain logic
- No "TODO" or "FIXME" comments
- Imports: stdlib first, third-party second, local third, separated by blank lines
- Max line length: 88 characters (Black formatter standard)
- Use f-strings, never .format() or % formatting
- Error handling: catch specific exceptions, never bare except
- Use enums for classification categories (ghost types, risk levels)

## Git Rules
- NEVER add "Co-Authored-By", "Generated with Claude", or any AI attribution to commit messages
- NEVER add emoji prefixes to commit messages
- Commit messages: imperative mood, concise, under 72 characters
- Examples: "Add multi-signal ghost asset detection engine", "Calculate contract right-sizing impact by vendor"

## Domain Context
- Ghost assets: equipment items in a hospital's asset management system (CMMS) that no longer physically exist — disposed, transferred, lost, or duplicated
- When hospitals negotiate Clinical Engineering (CE) service contracts ($10M-$20M+), ghost assets inflate the device count and contract scope
- Identifying and removing ghost assets can reduce contract value by 15-30%
- CMMS: Computerized Maintenance Management System (e.g., TMS, MedMizer, Nuvolo)
- Risk categories: Critical (life support — ventilators, defibrillators, infusion pumps), High (diagnostic imaging — CT, MRI, X-ray), Medium (monitoring — patient monitors, ECG), Low (general — scales, exam lights)
- PM: Preventive Maintenance — scheduled inspections required by regulation (Joint Commission, state DOH)
- Equipment useful life: typically 7-15 years depending on device type
- Major biomedical equipment manufacturers: GE Healthcare, Philips, Siemens Healthineers, Medtronic, Baxter, Stryker, Draeger, Mindray, Hill-Rom, BD
- CE service contract vendors: TRIMEDX, Agiliti, Sodexo HTM, Crothall Healthcare, in-house biomed departments