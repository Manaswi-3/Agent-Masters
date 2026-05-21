from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import date

# ── RIS Record ──────────────────────────────────────────────────────────────
class RISRecord(BaseModel):
    project_id: str
    project_name: str
    client: str
    start_date: date
    end_date: date
    status: str          # Only "Active" is processed
    pm_name: str
    pm_email: str
    dm_name: str
    dm_email: str

# ── SO Record ────────────────────────────────────────────────────────────────
class SORecord(BaseModel):
    employee_id: str
    employee_name: str
    role: str
    project_id: str
    allocation_pct: float   # e.g. 100.0 means 100%

# ── Email Dispatch Record ────────────────────────────────────────────────────
class EmailDispatch(BaseModel):
    project_id: str
    project_name: str
    pm_email: str           # Original dataset PM email (always preserved for display)
    dm_email: str           # Original dataset DM email (always preserved for display)
    routed_to: str          # Actual delivery address (TEST_EMAIL in test mode, pm_email otherwise)
    interval_label: str     # "30 Days" | "15 Days" | "7 Days" | "Overdue"
    status: str             # "Sent" | "Failed" | "Pending"
    test_mode: bool = False # Whether this email was sent in test mode
    attempted_at: Optional[str] = None
    error_msg: Optional[str] = None

# ── Extension Pending Row ────────────────────────────────────────────────────
class ExtensionPendingRow(BaseModel):
    project_id: str
    project_name: str
    client: str
    end_date: str
    days_remaining: int       # negative = overdue
    pm_name: str
    dm_name: str
    email_status: str         # "Sent" | "Failed" | "Pending"
    interval_label: str

# ── Bench Forecast Row ───────────────────────────────────────────────────────
class BenchForecastRow(BaseModel):
    employee_id: str
    employee_name: str
    role: str
    project_id: str
    project_name: str
    allocation_pct: float
    projected_bench_date: str   # = project end_date