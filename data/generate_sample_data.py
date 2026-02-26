"""Generate realistic sample data for ghost asset detection.

Creates 4 CSV files with deliberately embedded ghost asset patterns
to demonstrate the detection engine capabilities.
"""
from __future__ import annotations

import random
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd

random.seed(42)

DATA_DIR = Path(__file__).parent / "sample_data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

DEPARTMENTS = [
    "Emergency",
    "ICU",
    "NICU",
    "OR",
    "PACU",
    "Med/Surg",
    "Radiology",
    "Lab",
    "Cardiology",
    "L&D",
    "Respiratory Therapy",
    "Endoscopy",
    "Sterile Processing",
    "Outpatient Clinic",
    "Biomedical Engineering",
]

BUILDINGS = ["Main Hospital", "North Pavilion", "South Wing"]
FLOORS_BY_BUILDING = {
    "Main Hospital": ["1", "2", "3", "4", "5", "6"],
    "North Pavilion": ["1", "2", "3"],
    "South Wing": ["1", "2", "3", "4"],
}

MANUFACTURERS = [
    "GE Healthcare",
    "Philips Healthcare",
    "Siemens Healthineers",
    "Medtronic",
    "Baxter",
    "Stryker",
    "Draeger Medical",
    "Mindray",
    "Hill-Rom",
    "BD",
    "Welch Allyn",
    "Masimo",
    "Getinge",
    "STERIS",
    "Olympus",
]

EQUIPMENT_CONFIG = {
    "Infusion Pump": {
        "manufacturers": ["Baxter", "BD", "Medtronic", "Mindray"],
        "models": ["Sigma Spectrum", "Alaris 8015", "Plum 360", "BeneFusion SP5"],
        "cost_range": (3000, 8000),
        "useful_life": (7, 10),
        "risk": "Critical",
        "departments": [
            "Emergency", "ICU", "NICU", "OR", "PACU",
            "Med/Surg", "L&D", "Outpatient Clinic",
        ],
    },
    "Patient Monitor": {
        "manufacturers": [
            "Philips Healthcare", "GE Healthcare", "Mindray",
            "Draeger Medical",
        ],
        "models": [
            "IntelliVue MX800", "CARESCAPE B650", "BeneVision N22",
            "Infinity Delta",
        ],
        "cost_range": (5000, 20000),
        "useful_life": (7, 10),
        "risk": "Medium",
        "departments": [
            "Emergency", "ICU", "NICU", "OR", "PACU",
            "Med/Surg", "L&D", "Cardiology",
        ],
    },
    "Ventilator": {
        "manufacturers": [
            "Draeger Medical", "GE Healthcare",
            "Medtronic", "Mindray",
        ],
        "models": ["Evita V800", "CARESTATION 650", "PB980", "SV800"],
        "cost_range": (25000, 50000),
        "useful_life": (7, 10),
        "risk": "Critical",
        "departments": [
            "Emergency", "ICU", "NICU", "OR",
            "Respiratory Therapy",
        ],
    },
    "Defibrillator (AED)": {
        "manufacturers": [
            "Philips Healthcare", "Stryker", "Medtronic",
        ],
        "models": ["HeartStart FRx", "LIFEPAK CR2", "LIFEPAK 1000"],
        "cost_range": (1500, 3000),
        "useful_life": (7, 10),
        "risk": "Critical",
        "departments": [
            "Emergency", "ICU", "Med/Surg", "OR",
            "Outpatient Clinic", "PACU",
        ],
    },
    "Defibrillator (Manual)": {
        "manufacturers": [
            "Philips Healthcare", "Stryker", "GE Healthcare",
        ],
        "models": ["HeartStart MRx", "LIFEPAK 20e", "Responder 3000"],
        "cost_range": (10000, 25000),
        "useful_life": (7, 10),
        "risk": "Critical",
        "departments": ["Emergency", "ICU", "OR", "Cardiology"],
    },
    "Ultrasound (Diagnostic)": {
        "manufacturers": [
            "GE Healthcare", "Philips Healthcare",
            "Siemens Healthineers",
        ],
        "models": ["LOGIQ E10", "EPIQ Elite", "ACUSON Sequoia"],
        "cost_range": (80000, 200000),
        "useful_life": (7, 10),
        "risk": "High",
        "departments": [
            "Radiology", "Cardiology", "L&D",
            "Emergency", "Outpatient Clinic",
        ],
    },
    "Ultrasound (Point-of-Care)": {
        "manufacturers": [
            "GE Healthcare", "Philips Healthcare", "Mindray",
        ],
        "models": ["Venue Go", "Lumify", "TE7 Max"],
        "cost_range": (30000, 60000),
        "useful_life": (7, 10),
        "risk": "High",
        "departments": [
            "Emergency", "ICU", "L&D",
            "Outpatient Clinic", "NICU",
        ],
    },
    "CT Scanner": {
        "manufacturers": [
            "GE Healthcare", "Siemens Healthineers",
            "Philips Healthcare",
        ],
        "models": ["Revolution Apex", "SOMATOM Force", "Spectral CT 7500"],
        "cost_range": (500000, 2000000),
        "useful_life": (10, 15),
        "risk": "High",
        "departments": ["Radiology", "Emergency"],
    },
    "MRI": {
        "manufacturers": [
            "GE Healthcare", "Siemens Healthineers",
            "Philips Healthcare",
        ],
        "models": ["SIGNA Premier", "MAGNETOM Vida", "Ingenia Ambition"],
        "cost_range": (1000000, 3000000),
        "useful_life": (10, 15),
        "risk": "High",
        "departments": ["Radiology"],
    },
    "X-Ray (Fixed)": {
        "manufacturers": [
            "GE Healthcare", "Siemens Healthineers",
            "Philips Healthcare",
        ],
        "models": [
            "Definium 656", "Multix Fusion", "DigitalDiagnost C90",
        ],
        "cost_range": (100000, 300000),
        "useful_life": (10, 15),
        "risk": "High",
        "departments": ["Radiology", "Emergency", "Outpatient Clinic"],
    },
    "X-Ray (Portable)": {
        "manufacturers": [
            "GE Healthcare", "Siemens Healthineers", "Mindray",
        ],
        "models": ["Optima XR240amx", "Mobilett Elara Max", "DigiEye 280"],
        "cost_range": (80000, 150000),
        "useful_life": (10, 15),
        "risk": "High",
        "departments": [
            "Emergency", "ICU", "Med/Surg", "OR", "NICU",
        ],
    },
    "C-Arm (Fluoroscopy)": {
        "manufacturers": [
            "GE Healthcare", "Siemens Healthineers",
            "Philips Healthcare",
        ],
        "models": ["OEC 3D", "Cios Alpha", "Zenition 50"],
        "cost_range": (150000, 400000),
        "useful_life": (10, 15),
        "risk": "High",
        "departments": ["OR", "Radiology"],
    },
    "Surgical Table": {
        "manufacturers": ["Stryker", "Getinge", "Hill-Rom"],
        "models": ["ProNeuro", "Maquet Magnus", "TruSystem 7500"],
        "cost_range": (30000, 80000),
        "useful_life": (10, 15),
        "risk": "Medium",
        "departments": ["OR"],
    },
    "Anesthesia Machine": {
        "manufacturers": [
            "GE Healthcare", "Draeger Medical", "Mindray",
        ],
        "models": ["Aisys CS2", "Perseus A500", "A7 Workstation"],
        "cost_range": (40000, 100000),
        "useful_life": (10, 15),
        "risk": "Critical",
        "departments": ["OR", "PACU"],
    },
    "ECG/EKG": {
        "manufacturers": [
            "GE Healthcare", "Philips Healthcare",
            "Welch Allyn", "Mindray",
        ],
        "models": ["MAC 5500 HD", "PageWriter TC70", "CP 150", "BeneHeart R12"],
        "cost_range": (5000, 15000),
        "useful_life": (7, 10),
        "risk": "Medium",
        "departments": [
            "Emergency", "ICU", "Cardiology",
            "Med/Surg", "Outpatient Clinic",
        ],
    },
    "Lab Analyzer (Chemistry)": {
        "manufacturers": ["Siemens Healthineers", "BD"],
        "models": ["Atellica CH 930", "BD MAX System"],
        "cost_range": (80000, 250000),
        "useful_life": (7, 10),
        "risk": "Medium",
        "departments": ["Lab"],
    },
    "Lab Analyzer (Hematology)": {
        "manufacturers": ["Siemens Healthineers", "BD"],
        "models": ["ADVIA 2120i", "BD FACS Lyric"],
        "cost_range": (60000, 200000),
        "useful_life": (7, 10),
        "risk": "Medium",
        "departments": ["Lab"],
    },
    "Lab Analyzer (Blood Gas)": {
        "manufacturers": ["Siemens Healthineers", "GE Healthcare"],
        "models": ["RAPIDPoint 500e", "RAPIDLab 1200"],
        "cost_range": (20000, 50000),
        "useful_life": (7, 10),
        "risk": "Medium",
        "departments": ["Lab", "Respiratory Therapy"],
    },
    "Sterilizer (Steam)": {
        "manufacturers": ["STERIS", "Getinge"],
        "models": ["AMSCO 400", "GSS 67H"],
        "cost_range": (50000, 150000),
        "useful_life": (10, 15),
        "risk": "Medium",
        "departments": ["Sterile Processing"],
    },
    "Sterilizer (ETO)": {
        "manufacturers": ["STERIS", "Getinge"],
        "models": ["AMSCO Eagle 3017", "GE 610H"],
        "cost_range": (80000, 200000),
        "useful_life": (10, 15),
        "risk": "Medium",
        "departments": ["Sterile Processing"],
    },
    "CPAP/BiPAP": {
        "manufacturers": ["Philips Healthcare", "Draeger Medical"],
        "models": ["DreamStation 2", "Savina 300 Select"],
        "cost_range": (2000, 8000),
        "useful_life": (5, 8),
        "risk": "Critical",
        "departments": [
            "ICU", "Respiratory Therapy", "Med/Surg", "NICU",
        ],
    },
    "Fetal Monitor": {
        "manufacturers": [
            "GE Healthcare", "Philips Healthcare",
        ],
        "models": ["Corometrics 259cx", "Avalon FM50"],
        "cost_range": (10000, 25000),
        "useful_life": (7, 10),
        "risk": "High",
        "departments": ["L&D"],
    },
    "Pulse Oximeter": {
        "manufacturers": ["Masimo", "Philips Healthcare", "Mindray"],
        "models": ["Radical-7", "SureSigns VM1", "iPM 10"],
        "cost_range": (1500, 5000),
        "useful_life": (5, 8),
        "risk": "Medium",
        "departments": [
            "Emergency", "ICU", "NICU", "Med/Surg",
            "PACU", "Outpatient Clinic",
        ],
    },
    "Sequential Compression Device": {
        "manufacturers": ["Stryker", "Medtronic", "Hill-Rom"],
        "models": ["SCD 700", "Kendall SCD", "VenaFlow Elite"],
        "cost_range": (2000, 5000),
        "useful_life": (5, 8),
        "risk": "Low",
        "departments": [
            "Med/Surg", "ICU", "OR", "PACU",
        ],
    },
    "Warming Cabinet": {
        "manufacturers": ["STERIS", "Stryker"],
        "models": ["Amsco Warming", "Sage Warming"],
        "cost_range": (3000, 8000),
        "useful_life": (10, 15),
        "risk": "Low",
        "departments": [
            "OR", "PACU", "Emergency", "L&D",
        ],
    },
    "Blanket Warmer": {
        "manufacturers": ["STERIS", "Stryker"],
        "models": ["Amsco Blanket", "Enthermics EC750"],
        "cost_range": (2000, 6000),
        "useful_life": (10, 15),
        "risk": "Low",
        "departments": [
            "Med/Surg", "OR", "PACU", "Emergency",
        ],
    },
    "Vital Signs Monitor": {
        "manufacturers": [
            "Welch Allyn", "GE Healthcare", "Mindray",
        ],
        "models": ["Connex VSM 6000", "CARESCAPE VC150", "VS-900"],
        "cost_range": (3000, 8000),
        "useful_life": (7, 10),
        "risk": "Medium",
        "departments": [
            "Med/Surg", "Emergency", "Outpatient Clinic",
            "PACU", "L&D",
        ],
    },
    "Telemetry System": {
        "manufacturers": [
            "GE Healthcare", "Philips Healthcare", "Mindray",
        ],
        "models": ["CARESCAPE Telemetry", "IntelliVue MX40", "BeneVision TM80"],
        "cost_range": (3000, 10000),
        "useful_life": (7, 10),
        "risk": "Medium",
        "departments": ["Med/Surg", "ICU", "Cardiology"],
    },
    "Endoscope": {
        "manufacturers": ["Olympus", "Stryker"],
        "models": ["EVIS X1", "1688 AIM Platform"],
        "cost_range": (20000, 60000),
        "useful_life": (7, 10),
        "risk": "High",
        "departments": ["Endoscopy", "OR"],
    },
    "Electrosurgical Unit": {
        "manufacturers": ["Medtronic", "Stryker"],
        "models": ["Valleylab FT10", "SERFAS Energy Platform"],
        "cost_range": (8000, 25000),
        "useful_life": (7, 10),
        "risk": "High",
        "departments": ["OR", "Endoscopy"],
    },
    "Exam Light": {
        "manufacturers": ["Welch Allyn", "Hill-Rom", "Stryker"],
        "models": ["Green Series 600", "PrimaCare", "Visum LED"],
        "cost_range": (500, 3000),
        "useful_life": (5, 8),
        "risk": "Low",
        "departments": [
            "Emergency", "Outpatient Clinic", "Med/Surg",
            "L&D", "OR",
        ],
    },
}

CONTRACT_VENDORS = [
    "TRIMEDX",
    "Agiliti",
    "Sodexo Healthcare Technology Management",
    "Crothall Healthcare Technology Solutions",
    "OEM Service (GE)",
    "OEM Service (Philips)",
    "OEM Service (Siemens)",
]

COVERAGE_TYPES = ["Full Service", "PM Only", "Parts Only", "Time & Materials"]
SLA_OPTIONS = ["2hr", "4hr", "8hr", "Next Business Day"]
WO_TYPES = [
    "Preventive Maintenance",
    "Corrective Maintenance",
    "Safety Inspection",
    "Incoming Inspection",
    "Recall",
]
FAILURE_CODES = [
    "Battery Failure",
    "Display Malfunction",
    "Sensor Error",
    "Calibration Drift",
    "Power Supply Issue",
    "Software Error",
    "Mechanical Wear",
    "User Damage",
    "Fluid Intrusion",
    "Communication Error",
    "Alarm Failure",
    "Pump Occlusion",
    "Scheduled PM",
    "No Fault Found",
    "Accessory Replacement",
]
RESOLUTIONS = [
    "Replaced component",
    "Calibrated to specification",
    "Software update applied",
    "Cleaned and tested",
    "Replaced battery",
    "Repaired wiring",
    "Replaced sensor",
    "PM completed per OEM specs",
    "Passed all safety tests",
    "Replaced display module",
    "Adjusted settings",
    "Replaced power supply",
    "Full functional test passed",
    "Returned to service",
    "Removed from service - beyond repair",
]

TECHNICIAN_IDS = [f"TECH-{i:03d}" for i in range(1, 21)]

MISMATCHED_EQUIPMENT_DEPARTMENTS = {
    "Fetal Monitor": [
        "Sterile Processing", "Lab", "Biomedical Engineering",
        "Radiology",
    ],
    "Anesthesia Machine": [
        "Lab", "Outpatient Clinic", "Med/Surg",
        "Biomedical Engineering",
    ],
    "CT Scanner": [
        "Med/Surg", "L&D", "Sterile Processing",
    ],
    "MRI": [
        "Med/Surg", "L&D", "Sterile Processing", "OR",
    ],
    "Endoscope": [
        "Radiology", "Lab", "NICU",
    ],
    "Sterilizer (Steam)": [
        "Emergency", "ICU", "Cardiology",
    ],
    "Sterilizer (ETO)": [
        "Emergency", "ICU", "Cardiology",
    ],
    "Lab Analyzer (Chemistry)": [
        "Emergency", "OR", "Med/Surg",
    ],
    "Lab Analyzer (Hematology)": [
        "Emergency", "OR", "Med/Surg",
    ],
}


def random_date(
    start: datetime, end: datetime
) -> datetime:
    """Generate a random date between start and end."""
    delta = end - start
    random_days = random.randint(0, delta.days)
    return start + timedelta(days=random_days)


def generate_serial() -> str:
    """Generate a realistic serial number."""
    prefix = random.choice(["SN", "SER", ""])
    digits = "".join([str(random.randint(0, 9)) for _ in range(8)])
    letters = "".join(
        [chr(random.randint(65, 90)) for _ in range(2)]
    )
    return f"{prefix}{letters}{digits}"


def generate_equipment_inventory() -> pd.DataFrame:
    """Generate 2,500 equipment inventory records with ~500 ghost assets."""
    records = []
    equipment_types = list(EQUIPMENT_CONFIG.keys())
    type_weights = []
    for eq_type in equipment_types:
        if eq_type in ("Infusion Pump", "Patient Monitor", "Pulse Oximeter"):
            type_weights.append(8)
        elif eq_type in (
            "Vital Signs Monitor", "Telemetry System", "ECG/EKG",
            "Sequential Compression Device",
        ):
            type_weights.append(5)
        elif eq_type in ("CT Scanner", "MRI"):
            type_weights.append(1)
        elif eq_type in (
            "Ventilator", "Defibrillator (AED)", "CPAP/BiPAP",
            "Blanket Warmer", "Warming Cabinet", "Exam Light",
        ):
            type_weights.append(4)
        else:
            type_weights.append(3)

    now = datetime(2024, 12, 15)

    for i in range(2500):
        asset_id = f"EQ-{10001 + i}"
        asset_tag = f"AT-{random.randint(100000, 999999)}"
        eq_type = random.choices(
            equipment_types, weights=type_weights, k=1
        )[0]
        config = EQUIPMENT_CONFIG[eq_type]
        manufacturer = random.choice(config["manufacturers"])
        model = random.choice(config["models"])
        serial = generate_serial()
        department = random.choice(config["departments"])
        building = random.choice(BUILDINGS)
        floor = random.choice(FLOORS_BY_BUILDING[building])
        room = f"{floor}{random.randint(1, 30):02d}"

        cost_min, cost_max = config["cost_range"]
        acquisition_cost = round(random.uniform(cost_min, cost_max), 2)
        useful_min, useful_max = config["useful_life"]
        useful_life = random.randint(useful_min, useful_max)

        acquisition_date = random_date(
            datetime(2005, 1, 1), datetime(2024, 6, 30)
        )

        age_years = (now - acquisition_date).days / 365.25
        if age_years > useful_life:
            depreciation_status = "Fully Depreciated"
        else:
            depreciation_status = "Active"

        equipment_status = "Active"
        risk_category = config["risk"]

        last_pm_date = random_date(
            now - timedelta(days=365), now - timedelta(days=30)
        )
        next_pm_due = last_pm_date + timedelta(
            days=random.choice([180, 365])
        )

        ownership_type = random.choices(
            ["Owned", "Leased", "Rental", "Donated"],
            weights=[70, 15, 10, 5],
            k=1,
        )[0]

        records.append({
            "asset_id": asset_id,
            "asset_tag": asset_tag,
            "equipment_type": eq_type,
            "manufacturer": manufacturer,
            "model": model,
            "serial_number": serial,
            "department": department,
            "building": building,
            "floor": floor,
            "room": room,
            "acquisition_date": acquisition_date.strftime("%Y-%m-%d"),
            "acquisition_cost": acquisition_cost,
            "useful_life_years": useful_life,
            "depreciation_status": depreciation_status,
            "equipment_status": equipment_status,
            "risk_category": risk_category,
            "last_pm_date": last_pm_date.strftime("%Y-%m-%d"),
            "next_pm_due": next_pm_due.strftime("%Y-%m-%d"),
            "ownership_type": ownership_type,
        })

    all_indices = list(range(2500))
    random.shuffle(all_indices)
    assigned = set()

    ghost_disposed_indices = set()
    ghost_old_no_pm_indices = set()
    ghost_dept_mismatch_indices = set()
    ghost_no_wo_indices = set()
    ghost_duplicate_indices = set()
    ghost_missing_transferred_indices = set()

    closed_depts = ["Outpatient Clinic", "Respiratory Therapy"]

    def _make_old(idx: int) -> None:
        """Make asset old with expired PM for past_useful_life."""
        records[idx]["acquisition_date"] = random_date(
            datetime(2005, 1, 1), datetime(2006, 6, 30)
        ).strftime("%Y-%m-%d")
        records[idx]["last_pm_date"] = random_date(
            now - timedelta(days=1000), now - timedelta(days=750)
        ).strftime("%Y-%m-%d")
        lpm = datetime.strptime(
            records[idx]["last_pm_date"], "%Y-%m-%d"
        )
        records[idx]["next_pm_due"] = (
            lpm + timedelta(days=180)
        ).strftime("%Y-%m-%d")
        records[idx]["depreciation_status"] = "Fully Depreciated"

    ptr = 0

    for _ in range(150):
        while ptr < len(all_indices) and all_indices[ptr] in assigned:
            ptr += 1
        if ptr >= len(all_indices):
            break
        idx = all_indices[ptr]
        assigned.add(idx)
        records[idx]["equipment_status"] = random.choice(
            ["Disposed", "Decommissioned"]
        )
        _make_old(idx)
        ghost_disposed_indices.add(idx)
        ptr += 1

    for _ in range(100):
        while ptr < len(all_indices) and all_indices[ptr] in assigned:
            ptr += 1
        if ptr >= len(all_indices):
            break
        idx = all_indices[ptr]
        assigned.add(idx)
        _make_old(idx)
        records[idx]["department"] = random.choice(closed_depts)
        ghost_old_no_pm_indices.add(idx)
        ptr += 1

    mismatch_pool = [
        i for i in all_indices
        if i not in assigned
        and records[i]["equipment_type"]
        in MISMATCHED_EQUIPMENT_DEPARTMENTS
    ]
    for idx in mismatch_pool[:80]:
        records[idx]["department"] = random.choice(closed_depts)
        _make_old(idx)
        ghost_dept_mismatch_indices.add(idx)
        assigned.add(idx)

    remaining = [i for i in all_indices if i not in assigned]
    for idx in remaining[:70]:
        _make_old(idx)
        records[idx]["department"] = random.choice(closed_depts)
        ghost_no_wo_indices.add(idx)
        assigned.add(idx)

    remaining = [i for i in all_indices if i not in assigned]
    for idx in remaining[:50]:
        records[idx]["equipment_status"] = random.choice(
            ["Missing", "Transferred"]
        )
        _make_old(idx)
        ghost_missing_transferred_indices.add(idx)
        assigned.add(idx)

    remaining = [i for i in all_indices if i not in assigned]
    dup_sources = remaining[:50]
    dup_targets = remaining[50:100]
    for src, tgt in zip(dup_sources, dup_targets):
        records[tgt]["serial_number"] = records[src]["serial_number"]
        _make_old(tgt)
        ghost_duplicate_indices.add(tgt)
        assigned.add(tgt)

    df = pd.DataFrame(records)

    all_ghost_indices = (
        ghost_disposed_indices
        | ghost_old_no_pm_indices
        | ghost_dept_mismatch_indices
        | ghost_no_wo_indices
        | ghost_duplicate_indices
        | ghost_missing_transferred_indices
    )
    print(f"Total ghost assets embedded: {len(all_ghost_indices)}")
    print(f"  Disposed/Decommissioned: {len(ghost_disposed_indices)}")
    print(f"  Old + No PM: {len(ghost_old_no_pm_indices)}")
    print(f"  Department mismatch: {len(ghost_dept_mismatch_indices)}")
    print(f"  No work orders: {len(ghost_no_wo_indices)}")
    print(f"  Duplicates: {len(ghost_duplicate_indices)}")
    print(f"  Missing/Transferred: {len(ghost_missing_transferred_indices)}")

    return df, all_ghost_indices


def generate_department_census() -> pd.DataFrame:
    """Generate department census with 2-3 closed/relocated departments."""
    records = [
        {
            "department": "Emergency",
            "department_status": "Active",
            "active_beds": 45,
            "equipment_count_benchmark_per_bed": 8,
            "high_risk_equipment_count": 85,
            "notes": "Level 1 Trauma Center",
        },
        {
            "department": "ICU",
            "department_status": "Active",
            "active_beds": 32,
            "equipment_count_benchmark_per_bed": 12,
            "high_risk_equipment_count": 120,
            "notes": "Medical and Surgical ICU combined",
        },
        {
            "department": "NICU",
            "department_status": "Active",
            "active_beds": 24,
            "equipment_count_benchmark_per_bed": 10,
            "high_risk_equipment_count": 65,
            "notes": "Level III NICU",
        },
        {
            "department": "OR",
            "department_status": "Active",
            "active_beds": 16,
            "equipment_count_benchmark_per_bed": 15,
            "high_risk_equipment_count": 95,
            "notes": "16 surgical suites",
        },
        {
            "department": "PACU",
            "department_status": "Active",
            "active_beds": 20,
            "equipment_count_benchmark_per_bed": 6,
            "high_risk_equipment_count": 35,
            "notes": "Post-Anesthesia Care Unit",
        },
        {
            "department": "Med/Surg",
            "department_status": "Active",
            "active_beds": 96,
            "equipment_count_benchmark_per_bed": 4,
            "high_risk_equipment_count": 45,
            "notes": "3 Med/Surg units combined",
        },
        {
            "department": "Radiology",
            "department_status": "Active",
            "active_beds": 0,
            "equipment_count_benchmark_per_bed": 0,
            "high_risk_equipment_count": 40,
            "notes": "Diagnostic imaging department",
        },
        {
            "department": "Lab",
            "department_status": "Active",
            "active_beds": 0,
            "equipment_count_benchmark_per_bed": 0,
            "high_risk_equipment_count": 25,
            "notes": "Clinical laboratory",
        },
        {
            "department": "Cardiology",
            "department_status": "Active",
            "active_beds": 28,
            "equipment_count_benchmark_per_bed": 8,
            "high_risk_equipment_count": 55,
            "notes": "Cardiac care and cath lab",
        },
        {
            "department": "L&D",
            "department_status": "Active",
            "active_beds": 18,
            "equipment_count_benchmark_per_bed": 8,
            "high_risk_equipment_count": 40,
            "notes": "Labor and Delivery",
        },
        {
            "department": "Respiratory Therapy",
            "department_status": "Relocated",
            "active_beds": 0,
            "equipment_count_benchmark_per_bed": 0,
            "high_risk_equipment_count": 0,
            "notes": "Relocated to North Pavilion 2nd floor - Jan 2023",
        },
        {
            "department": "Endoscopy",
            "department_status": "Active",
            "active_beds": 8,
            "equipment_count_benchmark_per_bed": 6,
            "high_risk_equipment_count": 20,
            "notes": "GI and bronchoscopy suites",
        },
        {
            "department": "Sterile Processing",
            "department_status": "Active",
            "active_beds": 0,
            "equipment_count_benchmark_per_bed": 0,
            "high_risk_equipment_count": 8,
            "notes": "Central sterile processing department",
        },
        {
            "department": "Outpatient Clinic",
            "department_status": "Closed",
            "active_beds": 0,
            "equipment_count_benchmark_per_bed": 0,
            "high_risk_equipment_count": 0,
            "notes": "Closed March 2023 - services moved to South Wing",
        },
        {
            "department": "Biomedical Engineering",
            "department_status": "Active",
            "active_beds": 0,
            "equipment_count_benchmark_per_bed": 0,
            "high_risk_equipment_count": 5,
            "notes": "Equipment repair and maintenance shop",
        },
    ]
    return pd.DataFrame(records)


def generate_service_contracts(
    inventory_df: pd.DataFrame,
    ghost_indices: set[int],
) -> pd.DataFrame:
    """Generate ~1,200 service contract coverage records."""
    records = []
    contract_counter = 1

    active_or_ghost_mask = inventory_df["equipment_status"].isin(
        ["Active", "Disposed", "Decommissioned", "Missing", "Transferred"]
    )
    eligible_assets = inventory_df[active_or_ghost_mask].copy()

    contract_rate_by_risk = {
        "Critical": 0.95,
        "High": 0.90,
        "Medium": 0.75,
        "Low": 0.50,
    }

    annual_cost_ranges = {
        "CT Scanner": {"Full Service": (40000, 100000), "PM Only": (12000, 30000), "Parts Only": (8000, 20000), "Time & Materials": (5000, 15000)},
        "MRI": {"Full Service": (60000, 150000), "PM Only": (20000, 45000), "Parts Only": (12000, 30000), "Time & Materials": (10000, 25000)},
        "Ventilator": {"Full Service": (4000, 8000), "PM Only": (1200, 3000), "Parts Only": (800, 2000), "Time & Materials": (500, 1500)},
        "Anesthesia Machine": {"Full Service": (6000, 15000), "PM Only": (2000, 5000), "Parts Only": (1500, 4000), "Time & Materials": (1000, 3000)},
        "Infusion Pump": {"Full Service": (800, 1800), "PM Only": (300, 800), "Parts Only": (200, 600), "Time & Materials": (150, 400)},
        "Patient Monitor": {"Full Service": (2000, 5000), "PM Only": (800, 2000), "Parts Only": (500, 1200), "Time & Materials": (400, 1000)},
        "Ultrasound (Diagnostic)": {"Full Service": (8000, 20000), "PM Only": (2000, 6000), "Parts Only": (1500, 4000), "Time & Materials": (1000, 3000)},
        "Ultrasound (Point-of-Care)": {"Full Service": (3000, 8000), "PM Only": (1000, 3000), "Parts Only": (800, 2000), "Time & Materials": (500, 1500)},
        "X-Ray (Fixed)": {"Full Service": (12000, 30000), "PM Only": (4000, 10000), "Parts Only": (2500, 7000), "Time & Materials": (2000, 5000)},
        "X-Ray (Portable)": {"Full Service": (6000, 18000), "PM Only": (2000, 5000), "Parts Only": (1200, 3500), "Time & Materials": (1000, 2500)},
        "C-Arm (Fluoroscopy)": {"Full Service": (15000, 35000), "PM Only": (5000, 12000), "Parts Only": (3500, 9000), "Time & Materials": (2500, 6000)},
        "Defibrillator (Manual)": {"Full Service": (1500, 3500), "PM Only": (500, 1200), "Parts Only": (300, 800), "Time & Materials": (200, 600)},
        "Defibrillator (AED)": {"Full Service": (300, 800), "PM Only": (100, 300), "Parts Only": (80, 200), "Time & Materials": (50, 150)},
        "ECG/EKG": {"Full Service": (1200, 3000), "PM Only": (500, 1200), "Parts Only": (300, 800), "Time & Materials": (200, 600)},
        "Endoscope": {"Full Service": (4000, 10000), "PM Only": (1500, 4000), "Parts Only": (1000, 3000), "Time & Materials": (800, 2000)},
        "Electrosurgical Unit": {"Full Service": (1800, 4500), "PM Only": (600, 1500), "Parts Only": (400, 1000), "Time & Materials": (300, 800)},
        "Surgical Table": {"Full Service": (3000, 7000), "PM Only": (1000, 3000), "Parts Only": (800, 2000), "Time & Materials": (500, 1500)},
        "Fetal Monitor": {"Full Service": (2000, 5000), "PM Only": (800, 2000), "Parts Only": (500, 1200), "Time & Materials": (300, 800)},
        "Lab Analyzer (Chemistry)": {"Full Service": (15000, 35000), "PM Only": (5000, 12000), "Parts Only": (3000, 8000), "Time & Materials": (2000, 5000)},
        "Lab Analyzer (Hematology)": {"Full Service": (12000, 28000), "PM Only": (4000, 10000), "Parts Only": (2500, 6000), "Time & Materials": (1500, 4000)},
        "Lab Analyzer (Blood Gas)": {"Full Service": (5000, 12000), "PM Only": (1500, 4000), "Parts Only": (1000, 3000), "Time & Materials": (800, 2000)},
        "Sterilizer (Steam)": {"Full Service": (8000, 18000), "PM Only": (2500, 6000), "Parts Only": (1500, 4000), "Time & Materials": (1000, 3000)},
        "Sterilizer (ETO)": {"Full Service": (10000, 22000), "PM Only": (3500, 8000), "Parts Only": (2000, 5000), "Time & Materials": (1500, 4000)},
        "CPAP/BiPAP": {"Full Service": (600, 1500), "PM Only": (250, 600), "Parts Only": (150, 400), "Time & Materials": (100, 300)},
        "Telemetry System": {"Full Service": (1200, 3000), "PM Only": (500, 1200), "Parts Only": (300, 800), "Time & Materials": (200, 500)},
        "Vital Signs Monitor": {"Full Service": (900, 2200), "PM Only": (350, 900), "Parts Only": (200, 600), "Time & Materials": (150, 400)},
        "Pulse Oximeter": {"Full Service": (400, 1000), "PM Only": (150, 400), "Parts Only": (100, 300), "Time & Materials": (80, 200)},
        "Sequential Compression Device": {"Full Service": (500, 1200), "PM Only": (200, 500), "Parts Only": (150, 400), "Time & Materials": (100, 300)},
        "Warming Cabinet": {"Full Service": (800, 1800), "PM Only": (300, 800), "Parts Only": (200, 600), "Time & Materials": (150, 400)},
        "Blanket Warmer": {"Full Service": (600, 1500), "PM Only": (200, 600), "Parts Only": (150, 400), "Time & Materials": (100, 300)},
        "Exam Light": {"Full Service": (200, 500), "PM Only": (80, 200), "Parts Only": (50, 150), "Time & Materials": (30, 100)},
    }

    default_cost = {
        "Full Service": (500, 2000),
        "PM Only": (200, 800),
        "Parts Only": (150, 500),
        "Time & Materials": (100, 400),
    }

    vendor_equipment_map = {
        "OEM Service (GE)": ["GE Healthcare"],
        "OEM Service (Philips)": ["Philips Healthcare"],
        "OEM Service (Siemens)": ["Siemens Healthineers"],
    }

    for _, row in eligible_assets.iterrows():
        risk = row["risk_category"]
        if random.random() > contract_rate_by_risk.get(risk, 0.3):
            continue

        eq_type = row["equipment_type"]
        manufacturer = row["manufacturer"]

        if manufacturer == "GE Healthcare" and random.random() < 0.3:
            vendor = "OEM Service (GE)"
        elif manufacturer == "Philips Healthcare" and random.random() < 0.3:
            vendor = "OEM Service (Philips)"
        elif (
            manufacturer == "Siemens Healthineers"
            and random.random() < 0.3
        ):
            vendor = "OEM Service (Siemens)"
        else:
            vendor = random.choice(
                ["TRIMEDX", "Agiliti",
                 "Sodexo Healthcare Technology Management",
                 "Crothall Healthcare Technology Solutions"]
            )

        if risk == "Critical":
            coverage_weights = [50, 30, 10, 10]
        elif risk == "High":
            coverage_weights = [40, 30, 15, 15]
        elif risk == "Medium":
            coverage_weights = [25, 35, 20, 20]
        else:
            coverage_weights = [10, 40, 25, 25]

        coverage = random.choices(
            COVERAGE_TYPES, weights=coverage_weights, k=1
        )[0]

        cost_lookup = annual_cost_ranges.get(eq_type, default_cost)
        cost_range = cost_lookup.get(coverage, default_cost[coverage])
        annual_cost = round(random.uniform(*cost_range), 2)
        monthly_cost = round(annual_cost / 12, 2)

        contract_start = random_date(
            datetime(2023, 1, 1), datetime(2024, 6, 1)
        )
        contract_end = contract_start + timedelta(
            days=random.choice([365, 730, 1095])
        )

        if risk == "Critical":
            sla = random.choice(["2hr", "4hr"])
        elif risk == "High":
            sla = random.choice(["4hr", "8hr"])
        else:
            sla = random.choice(["8hr", "Next Business Day"])

        includes_parts = coverage in ("Full Service", "Parts Only")

        vendor_short = vendor.split("(")[0].strip() if "OEM" in vendor else vendor
        contract_name = (
            f"{vendor_short} - {eq_type} Service Agreement"
        )

        records.append({
            "contract_id": f"CTR-{contract_counter:04d}",
            "contract_name": contract_name,
            "vendor_name": vendor,
            "asset_id": row["asset_id"],
            "equipment_type": eq_type,
            "coverage_type": coverage,
            "monthly_cost": monthly_cost,
            "annual_cost": annual_cost,
            "contract_start_date": contract_start.strftime("%Y-%m-%d"),
            "contract_end_date": contract_end.strftime("%Y-%m-%d"),
            "response_time_sla": sla,
            "includes_parts": includes_parts,
        })
        contract_counter += 1

    df = pd.DataFrame(records)
    total_annual = df["annual_cost"].sum()
    print(f"Total contracts generated: {len(df)}")
    print(f"Total annual contract value: ${total_annual:,.2f}")
    return df


def generate_work_orders(
    inventory_df: pd.DataFrame,
    ghost_indices: set[int],
) -> pd.DataFrame:
    """Generate ~8,000 work order records."""
    records = []
    wo_counter = 1
    now = datetime(2024, 12, 15)

    ghost_asset_ids = set(
        inventory_df.iloc[list(ghost_indices)]["asset_id"].values
    )

    no_recent_wo_ids = set()
    for idx in ghost_indices:
        row = inventory_df.iloc[idx]
        if row["equipment_status"] in ("Active",) or idx in ghost_indices:
            no_recent_wo_ids.add(row["asset_id"])

    active_assets = inventory_df[
        ~inventory_df["asset_id"].isin(ghost_asset_ids)
    ]

    for _, row in active_assets.iterrows():
        asset_id = row["asset_id"]
        eq_type = row["equipment_type"]
        risk = row["risk_category"]

        if risk in ("Critical", "High"):
            pm_interval_days = 180
        else:
            pm_interval_days = 365

        num_pms = random.randint(2, 5)
        for j in range(num_pms):
            wo_date = random_date(
                datetime(2020, 1, 1),
                now - timedelta(days=30),
            )
            labor = round(random.uniform(0.5, 4.0), 1)
            parts = round(random.uniform(0, 200), 2)
            records.append({
                "wo_number": f"WO-{wo_counter:06d}",
                "asset_id": asset_id,
                "wo_date": wo_date.strftime("%Y-%m-%d"),
                "wo_type": "Preventive Maintenance",
                "technician_id": random.choice(TECHNICIAN_IDS),
                "labor_hours": labor,
                "parts_cost": parts,
                "total_cost": round(labor * 75 + parts, 2),
                "wo_status": "Complete",
                "failure_code": "Scheduled PM",
                "resolution": "PM completed per OEM specs",
            })
            wo_counter += 1

        if random.random() < 0.3:
            num_cm = random.randint(1, 3)
            for _ in range(num_cm):
                wo_date = random_date(
                    datetime(2020, 1, 1),
                    now - timedelta(days=14),
                )
                labor = round(random.uniform(1.0, 8.0), 1)
                parts = round(random.uniform(50, 2000), 2)
                fc = random.choice([
                    c for c in FAILURE_CODES
                    if c not in ("Scheduled PM", "No Fault Found")
                ])
                res = random.choice([
                    r for r in RESOLUTIONS
                    if r != "PM completed per OEM specs"
                ])
                status = random.choices(
                    ["Complete", "Open", "Parts on Order"],
                    weights=[80, 10, 10],
                    k=1,
                )[0]
                records.append({
                    "wo_number": f"WO-{wo_counter:06d}",
                    "asset_id": asset_id,
                    "wo_date": wo_date.strftime("%Y-%m-%d"),
                    "wo_type": "Corrective Maintenance",
                    "technician_id": random.choice(TECHNICIAN_IDS),
                    "labor_hours": labor,
                    "parts_cost": parts,
                    "total_cost": round(labor * 75 + parts, 2),
                    "wo_status": status,
                    "failure_code": fc,
                    "resolution": res,
                })
                wo_counter += 1

        if random.random() < 0.15:
            wo_date = random_date(
                datetime(2021, 1, 1),
                now - timedelta(days=60),
            )
            records.append({
                "wo_number": f"WO-{wo_counter:06d}",
                "asset_id": asset_id,
                "wo_date": wo_date.strftime("%Y-%m-%d"),
                "wo_type": "Safety Inspection",
                "technician_id": random.choice(TECHNICIAN_IDS),
                "labor_hours": round(random.uniform(0.5, 2.0), 1),
                "parts_cost": 0.0,
                "total_cost": round(random.uniform(37.5, 150), 2),
                "wo_status": "Complete",
                "failure_code": "No Fault Found",
                "resolution": "Passed all safety tests",
            })
            wo_counter += 1

    for asset_id in ghost_asset_ids:
        if random.random() < 0.4:
            num_old = random.randint(1, 2)
            for _ in range(num_old):
                wo_date = random_date(
                    datetime(2020, 1, 1),
                    datetime(2022, 12, 31),
                )
                labor = round(random.uniform(0.5, 3.0), 1)
                parts = round(random.uniform(0, 150), 2)
                records.append({
                    "wo_number": f"WO-{wo_counter:06d}",
                    "asset_id": asset_id,
                    "wo_date": wo_date.strftime("%Y-%m-%d"),
                    "wo_type": random.choice(
                        ["Preventive Maintenance", "Corrective Maintenance"]
                    ),
                    "technician_id": random.choice(TECHNICIAN_IDS),
                    "labor_hours": labor,
                    "parts_cost": parts,
                    "total_cost": round(labor * 75 + parts, 2),
                    "wo_status": "Complete",
                    "failure_code": random.choice(FAILURE_CODES),
                    "resolution": random.choice(RESOLUTIONS),
                })
                wo_counter += 1

    random.shuffle(records)
    df = pd.DataFrame(records)
    print(f"Total work orders generated: {len(df)}")
    return df


def main() -> None:
    """Generate all sample data files."""
    print("Generating equipment inventory...")
    inventory_df, ghost_indices = generate_equipment_inventory()
    inventory_df.to_csv(
        DATA_DIR / "equipment_inventory.csv", index=False
    )
    print(f"Saved {len(inventory_df)} records to equipment_inventory.csv\n")

    print("Generating department census...")
    census_df = generate_department_census()
    census_df.to_csv(
        DATA_DIR / "department_census.csv", index=False
    )
    print(f"Saved {len(census_df)} records to department_census.csv\n")

    print("Generating service contracts...")
    contracts_df = generate_service_contracts(inventory_df, ghost_indices)
    contracts_df.to_csv(
        DATA_DIR / "service_contract_coverage.csv", index=False
    )
    print(f"Saved {len(contracts_df)} records\n")

    print("Generating work orders...")
    wo_df = generate_work_orders(inventory_df, ghost_indices)
    wo_df.to_csv(
        DATA_DIR / "work_order_history.csv", index=False
    )
    print(f"Saved {len(wo_df)} records\n")

    print("Sample data generation complete!")


if __name__ == "__main__":
    main()
