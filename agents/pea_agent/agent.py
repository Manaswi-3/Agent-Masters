"""
PEA Agent — Core Rule Engine
Pure rule-based, no LLM, no external AI API.

TEST_MODE behaviour (controlled via .env):
  TEST_MODE=true   → ALL emails route to TEST_EMAIL only.
                     Original PM/DM data is preserved in logs for display.
                     CC is disabled.
                     Max MAX_TEST_EMAILS emails sent per run.
  TEST_MODE=false  → Actual dataset PM/DM emails are used normally.
"""

import pandas as pd
import smtplib
import logging
import os
from datetime import date, datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import List, Tuple, Dict

from .schema import (
    RISRecord, SORecord, EmailDispatch,
    ExtensionPendingRow, BenchForecastRow
)
from .prompts import get_email_subject, get_email_body

logger = logging.getLogger("pea_agent")

# ── Trigger Windows (days before end-date) ───────────────────────────────────
TRIGGER_WINDOWS: List[Tuple[int, str]] = [
    (7,  "7 Days"),
    (15, "15 Days"),
    (30, "30 Days"),
]


def _norm_project_id(raw) -> str:
    """
    Normalize a raw project ID value to a clean integer string.
    Handles int64 (13566), float64 (13566.0), and string variants.
    Returns '' if the value cannot be parsed or is null/empty.
    """
    try:
        s = str(raw).strip()
        if s in ('', 'nan', 'None', 'NaN'):
            return ''
        # Convert via float to handle '13566.0' → '13566'
        return str(int(float(s)))
    except (ValueError, TypeError):
        return ''


class PEAAgent:
    def __init__(
        self,
        ris_csv_path: str,
        so_csv_path: str,
        smtp_host: str,
        smtp_port: int,
        smtp_user: str,
        smtp_password: str,
        smtp_use_tls: bool = True,
        sender_email: str = None,
        # ── TEST MODE ──────────────────────────────────────────────
        # When test_mode=True, ALL emails are routed to test_email only.
        # The original dataset PM/DM emails are still preserved in logs.
        test_mode: bool = False,
        test_email: str = "",
        max_test_emails: int = 3,
    ):
        self.ris_csv_path  = ris_csv_path
        self.so_csv_path   = so_csv_path
        self.smtp_host     = smtp_host
        self.smtp_port     = smtp_port
        self.smtp_user     = smtp_user
        self.smtp_password = smtp_password
        self.smtp_use_tls  = smtp_use_tls
        self.sender_email  = sender_email or smtp_user

        # TEST MODE config
        self.test_mode       = test_mode
        self.test_email      = test_email
        self.max_test_emails = max_test_emails
        self._test_emails_sent = 0   # throttle counter; reset each run

        if self.test_mode:
            logger.warning(
                "[TEST MODE ACTIVE] All emails will be routed to: %s | Max per run: %d",
                self.test_email, self.max_test_emails,
            )

        # In-memory state (reset on each run)
        self._ris_records: List[RISRecord]           = []
        self._so_records:  List[SORecord]            = []
        self._email_log:   List[EmailDispatch]       = []
        self._ext_pending: List[ExtensionPendingRow] = []
        self._bench_forecast: List[BenchForecastRow] = []
        self._run_metadata: Dict                     = {}
        # Raw RIS dataframe retained for bench forecast employee lookups
        self._ris_df: pd.DataFrame = pd.DataFrame()

    # ─────────────────────────────────────────────────────────────────────────
    # PUBLIC: Main entry point
    # ─────────────────────────────────────────────────────────────────────────
    def run(self) -> Dict:
        """
        Full agent pipeline:
        1. Load data
        2. Apply rules
        3. Send emails
        4. Build dashboards
        5. Return results
        """
        run_start = datetime.now()
        logger.info("=== PEA Agent Run Started: %s ===", run_start.isoformat())

        # Reset state
        self._test_emails_sent = 0   # reset throttle counter each run
        self._ris_df           = pd.DataFrame()  # cleared, will be repopulated by _load_ris
        self._email_log        = []
        self._ext_pending      = []
        self._bench_forecast   = []

        # Step 1 — Load
        self._ris_records = self._load_ris()
        self._so_records  = self._load_so()
        logger.info("Loaded %d RIS records, %d SO records",
                    len(self._ris_records), len(self._so_records))

        # Step 2 — Rule engine: filter active + classify intervals
        flagged = self._apply_rules()
        logger.info("Flagged %d projects for action", len(flagged))

        # Step 3 — Reminder engine: send emails
        self._run_reminder_engine(flagged)

        # Step 4 — Dashboard engine
        self._build_extension_pending_dashboard(flagged)
        self._build_bench_forecast_dashboard(flagged)

        # Metadata
        run_end = datetime.now()
        self._run_metadata = {
            "run_at":           run_start.isoformat(),
            "completed_at":     run_end.isoformat(),
            "duration_seconds": (run_end - run_start).total_seconds(),
            "ris_records_loaded": len(self._ris_records),
            "so_records_loaded":  len(self._so_records),
            "projects_flagged":   len(flagged),
            "emails_sent":        sum(1 for e in self._email_log if e.status == "Sent"),
            "emails_failed":      sum(1 for e in self._email_log if e.status == "Failed"),
        }

        logger.info("=== PEA Agent Run Completed in %.2fs ===",
                    self._run_metadata["duration_seconds"])

        return {
            "metadata":         self._run_metadata,
            "extension_pending": [r.model_dump() for r in self._ext_pending],
            "bench_forecast":    [r.model_dump() for r in self._bench_forecast],
            "email_log":         [e.model_dump() for e in self._email_log],
        }

    # ─────────────────────────────────────────────────────────────────────────
    # STEP 1 — Data Loaders
    # ─────────────────────────────────────────────────────────────────────────
    def _load_ris(self) -> List[RISRecord]:
        """
        Load the RIS Excel sheet.
        RIS is the primary data source — it contains BOTH project metadata
        AND per-employee allocation rows (Employee Name, bench aging, % Allocation, etc.).

        Project IDs are normalized to integer strings to ensure consistent
        matching with SO data during bench forecast join.
        """
        records = []
        try:
            df = pd.read_excel(self.ris_csv_path)

            # Normalize Project Id to clean integer strings before any processing
            df['_project_id_norm'] = df['Project Id'].apply(_norm_project_id)

            # Retain raw df for bench forecast employee lookups
            self._ris_df = df.copy()

            df = df.fillna("")
            for _, row in df.iterrows():
                pid = str(row.get('_project_id_norm', '')).strip()
                if not pid:
                    continue
                try:
                    start_val = row.get("Project Start Date", "")
                    end_val   = row.get("Project end date",   "")
                    try:
                        start_d = pd.to_datetime(start_val).date() if start_val else date.today()
                    except Exception:
                        start_d = date.today()
                    try:
                        end_d = pd.to_datetime(end_val).date() if end_val else date.today()
                    except Exception:
                        end_d = date.today()

                    records.append(RISRecord(
                        project_id   = pid,
                        project_name = str(row.get("Project Name",    "")).strip(),
                        client       = str(row.get("Customer Name",   "")).strip(),
                        start_date   = start_d,
                        end_date     = end_d,
                        status       = str(row.get("Project Status",  "A")).strip(),
                        pm_name      = str(row.get("Project Mgr Name","")).strip(),
                        pm_email     = str(row.get("Supervisor Email ID", "")).strip(),
                        dm_name      = str(row.get("Supervisor Name", "")).strip(),
                        dm_email     = str(row.get("Supervisor Email ID", "")).strip(),
                    ))
                except Exception as e:
                    logger.warning("Skipping RIS row: %s | project_id=%s", e, pid)
        except Exception as e:
            logger.error("Failed to read RIS file %s: %s", self.ris_csv_path, e)
            raise
        return records

    def _load_so(self) -> List[SORecord]:
        """
        Load the SO (Staffing Orders) Excel sheet.
        SO Project IDs are also normalized to integer strings for consistent joins.
        Note: SO is a demand/open-position file; actual bench employee data
        lives in the RIS sheet.
        """
        records = []
        try:
            df = pd.read_excel(self.so_csv_path)
            df['_project_id_norm'] = df['Project ID'].apply(_norm_project_id)

            # Safely parse allocation %
            df['% Allocation'] = pd.to_numeric(df['% Allocation'], errors='coerce').fillna(0)

            df = df.fillna("")
            for _, row in df.iterrows():
                pid = str(row.get('_project_id_norm', '')).strip()
                if not pid:
                    continue
                try:
                    emp_id   = str(row.get("Replacement Emplid", "") or row.get("SO ID", "")).strip()
                    emp_name = str(row.get("Replacement Name",  "") or row.get("Entered By Name", "Unknown")).strip()
                    alloc    = float(row.get("% Allocation", 0) or 0)

                    records.append(SORecord(
                        employee_id    = emp_id or str(row.get("SO ID", "")).strip(),
                        employee_name  = emp_name,
                        role           = str(row.get("Project Role", "")).strip(),
                        project_id     = pid,
                        allocation_pct = alloc,
                    ))
                except Exception as e:
                    logger.warning("Skipping SO row: %s | SO ID=%s", e, row.get("SO ID"))
        except Exception as e:
            logger.error("Failed to read SO file %s: %s", self.so_csv_path, e)
            raise
        return records

    # ─────────────────────────────────────────────────────────────────────────
    # STEP 2 — Rule Engine
    # ─────────────────────────────────────────────────────────────────────────
    def _apply_rules(self) -> List[Tuple[RISRecord, str, int]]:
        """
        Returns list of (RISRecord, interval_label, days_remaining).
        Rules:
          - Only Status == "Active" or "A"
          - days_remaining < 0  → Overdue
          - days_remaining <= 7  → 7 Days
          - days_remaining <= 15 → 15 Days
          - days_remaining <= 30 → 30 Days
          - else → not flagged
        """
        today   = date.today()
        flagged = []

        for rec in self._ris_records:
            if rec.status.lower() not in ["active", "a"]:
                continue

            days_remaining = (rec.end_date - today).days

            if days_remaining < 0:
                label = "Overdue"
            elif days_remaining <= 7:
                label = "7 Days"
            elif days_remaining <= 15:
                label = "15 Days"
            elif days_remaining <= 30:
                label = "30 Days"
            else:
                continue   # Not in any trigger window

            flagged.append((rec, label, days_remaining))

        return flagged

    # ─────────────────────────────────────────────────────────────────────────
    # STEP 3 — Reminder / Email Engine
    # ─────────────────────────────────────────────────────────────────────────
    def _run_reminder_engine(self, flagged: List[Tuple[RISRecord, str, int]]):
        """
        Send reminder emails for all flagged projects.
        In TEST_MODE, enforces email throttle via self.max_test_emails.
        """
        if self.test_mode:
            logger.warning(
                "[TEST MODE] Reminder engine will send max %d email(s) to: %s",
                self.max_test_emails, self.test_email,
            )
        for (rec, label, days_remaining) in flagged:
            self._send_reminder(rec, label, days_remaining)

    def _send_reminder(self, rec: RISRecord, label: str, days_remaining: int):
        """
        Build and dispatch a single reminder email.

        TEST_MODE routing:
          - recipient is overridden to self.test_email (no CC)
          - original PM/DM emails are stored in dispatch record for UI display
          - throttled to self.max_test_emails per run
        """
        subject = get_email_subject(label, rec.project_name, rec.client)
        body    = get_email_body(
            interval_label = label,
            project_name   = rec.project_name,
            project_id     = rec.project_id,
            client         = rec.client,
            end_date       = rec.end_date.isoformat(),
            days_remaining = days_remaining,
            pm_name        = rec.pm_name,
            dm_name        = rec.dm_name,
        )

        # ── Determine actual routing ─────────────────────────────────────────────
        if self.test_mode:
            # In TEST_MODE, check throttle limit first
            if self._test_emails_sent >= self.max_test_emails:
                logger.info(
                    "[TEST MODE] Throttle limit (%d) reached. Skipping email for project %s.",
                    self.max_test_emails, rec.project_id,
                )
                # Still log as "Pending" so it shows in dashboard without delivery
                self._email_log.append(EmailDispatch(
                    project_id    = rec.project_id,
                    project_name  = rec.project_name,
                    pm_email      = rec.pm_email,   # original — for display
                    dm_email      = rec.dm_email,   # original — for display
                    routed_to     = "(throttled)",
                    interval_label= label,
                    status        = "Pending",
                    test_mode     = True,
                    attempted_at  = datetime.now().isoformat(),
                    error_msg     = f"Skipped: TEST_MODE throttle limit ({self.max_test_emails}) reached.",
                ))
                return

            actual_to  = self.test_email  # redirect to test inbox
            actual_cc  = []               # CC disabled in test mode
            routed_to  = actual_to
        else:
            # Production mode: use real dataset emails
            actual_to  = rec.pm_email
            actual_cc  = [rec.dm_email] if rec.dm_email else []
            routed_to  = actual_to

        # ── Build dispatch record (always show original PM/DM for UI) ─────────
        dispatch = EmailDispatch(
            project_id    = rec.project_id,
            project_name  = rec.project_name,
            pm_email      = rec.pm_email,   # original from dataset — always preserved
            dm_email      = rec.dm_email,   # original from dataset — always preserved
            routed_to     = routed_to,
            interval_label= label,
            status        = "Pending",
            test_mode     = self.test_mode,
            attempted_at  = datetime.now().isoformat(),
        )

        # ── Validate production emails before attempting send ──────────────
        if not self.test_mode and (not rec.pm_email or not rec.dm_email):
            dispatch.status    = "Failed"
            dispatch.error_msg = "Missing PM or DM email address in RIS."
            self._email_log.append(dispatch)
            logger.warning("Email FAILED for %s — missing address", rec.project_id)
            return

        if self.test_mode:
            logger.info(
                "[TEST MODE] Routing project=%s | original_pm=%s | original_dm=%s | routed_to=%s",
                rec.project_id, rec.pm_email, rec.dm_email, actual_to,
            )
        else:
            logger.info(
                "Dispatching email for project=%s to pm=%s dm=%s",
                rec.project_id, actual_to, actual_cc,
            )

        # ── Send ──────────────────────────────────────────────────────────
        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"]    = self.sender_email
            msg["To"]      = actual_to
            if actual_cc:
                msg["Cc"] = ", ".join(actual_cc)
            msg.attach(MIMEText(body, "plain"))

            all_recipients = [actual_to] + actual_cc

            if self.smtp_use_tls:
                server = smtplib.SMTP(self.smtp_host, self.smtp_port)
                server.ehlo()
                server.starttls()
            else:
                server = smtplib.SMTP_SSL(self.smtp_host, self.smtp_port)

            server.login(self.smtp_user, self.smtp_password)
            server.sendmail(self.sender_email, all_recipients, msg.as_string())
            server.quit()

            dispatch.status = "Sent"
            if self.test_mode:
                self._test_emails_sent += 1
                logger.info(
                    "[TEST MODE] Email SENT (%d/%d) [%s] → %s  (original: %s)",
                    self._test_emails_sent, self.max_test_emails,
                    label, actual_to, rec.pm_email,
                )
            else:
                logger.info("Email SENT [%s] → %s / %s", label, actual_to, actual_cc)

        except smtplib.SMTPAuthenticationError as e:
            dispatch.status    = "Failed"
            dispatch.error_msg = f"SMTP Auth Error: {str(e)}"
            logger.error("SMTP Auth Error for %s: %s", rec.project_id, e)

        except smtplib.SMTPRecipientsRefused as e:
            dispatch.status    = "Failed"
            dispatch.error_msg = f"Recipients refused: {str(e)}"
            logger.error("Recipients refused for %s: %s", rec.project_id, e)

        except Exception as e:
            dispatch.status    = "Failed"
            dispatch.error_msg = str(e)
            logger.error("Email ERROR for %s: %s", rec.project_id, e)

        self._email_log.append(dispatch)

    # ─────────────────────────────────────────────────────────────────────────
    # STEP 4 — Dashboard Engine
    # ─────────────────────────────────────────────────────────────────────────
    def _build_extension_pending_dashboard(
        self, flagged: List[Tuple[RISRecord, str, int]]
    ):
        """
        Build Extension Pending rows.
        Email status is pulled from the email_log for matching project.
        """
        # Build a quick lookup: project_id → email status
        email_status_lookup: Dict[str, str] = {}
        for dispatch in self._email_log:
            email_status_lookup[dispatch.project_id] = dispatch.status

        for (rec, label, days_remaining) in flagged:
            email_status = email_status_lookup.get(rec.project_id, "Pending")
            self._ext_pending.append(ExtensionPendingRow(
                project_id     = rec.project_id,
                project_name   = rec.project_name,
                client         = rec.client,
                end_date       = rec.end_date.isoformat(),
                days_remaining = days_remaining,
                pm_name        = rec.pm_name,
                dm_name        = rec.dm_name,
                email_status   = email_status,
                interval_label = label,
            ))


    def _build_bench_forecast_dashboard(
        self, flagged: List[Tuple[RISRecord, str, int]]
    ):
        """
        Build Bench Forecast rows from RIS employee data.

        Key insight: RIS is a resource-in-staffing sheet with one row per
        (employee, project) pair. Each row already contains:
          - 'bench aging'     → Employee ID (numeric)
          - 'Employee Name'   → Full employee name
          - 'Project Role'    → Role/designation
          - '% Allocation'    → Allocation percentage

        We filter the raw RIS DataFrame to rows whose normalized Project Id
        matches a flagged project, extracting real employee data directly.
        No SO join is required for this purpose.
        """
        if self._ris_df.empty:
            logger.warning("Raw RIS dataframe not available for bench forecast. Skipping.")
            return

        # Build lookup: normalized project_id → RISRecord
        flagged_map: Dict[str, RISRecord] = {rec.project_id: rec for (rec, _, _) in flagged}
        if not flagged_map:
            logger.info("No flagged projects — bench forecast will be empty.")
            return

        # Filter raw RIS rows to only those in flagged projects
        df = self._ris_df.copy()
        bench_rows = df[df['_project_id_norm'].isin(flagged_map.keys())].copy()

        # Diagnostic logging
        matched_pids   = set(bench_rows['_project_id_norm'].unique())
        unmatched_pids = set(flagged_map.keys()) - matched_pids
        logger.info(
            "Bench forecast: flagged_projects=%d | RIS employee rows found=%d "
            "(across %d projects) | projects_with_no_data=%d",
            len(flagged_map), len(bench_rows), len(matched_pids), len(unmatched_pids),
        )
        if unmatched_pids:
            logger.info("Projects with no RIS employee rows: %s", sorted(unmatched_pids))

        # Safely parse allocation %
        bench_rows['% Allocation'] = pd.to_numeric(
            bench_rows['% Allocation'], errors='coerce'
        ).fillna(0)

        def _safe_str(val) -> str:
            """Return clean string or '' for None/NaN/'nan' values."""
            if val is None:
                return ''
            s = str(val).strip()
            return '' if s.lower() in ('nan', 'none', '') else s

        added = 0
        for _, row in bench_rows.iterrows():
            pid     = _safe_str(row.get('_project_id_norm', ''))
            ris_rec = flagged_map.get(pid)
            if not ris_rec:
                continue

            emp_id   = _safe_str(row.get('bench aging',   ''))
            emp_name = _safe_str(row.get('Employee Name', ''))
            role     = _safe_str(row.get('Project Role',  ''))

            raw_alloc = row.get('% Allocation', 0)
            try:
                alloc = float(raw_alloc) if not pd.isna(raw_alloc) else 0.0
            except (TypeError, ValueError):
                alloc = 0.0

            if not emp_name:   # skip truly empty rows
                continue

            self._bench_forecast.append(BenchForecastRow(
                employee_id          = emp_id    or '—',
                employee_name        = emp_name,
                role                 = role      or '—',
                project_id           = pid,
                project_name         = ris_rec.project_name,
                allocation_pct       = alloc,
                projected_bench_date = ris_rec.end_date.isoformat(),
            ))
            added += 1

        # Log a few sample rows for diagnostics
        if added > 0:
            samples = self._bench_forecast[:3]
            for s in samples:
                logger.info(
                    "Bench sample: emp_id=%s | name=%s | role=%s | alloc=%s%% | project=%s",
                    s.employee_id, s.employee_name, s.role, s.allocation_pct, s.project_name
                )
        logger.info("Bench forecast: %d employee rows added.", added)

    # ─────────────────────────────────────────────────────────────────────────
    # Getters (used by API)
    # ─────────────────────────────────────────────────────────────────────────
    def get_extension_pending(self): return [r.model_dump() for r in self._ext_pending]
    def get_bench_forecast(self):    return [r.model_dump() for r in self._bench_forecast]
    def get_email_log(self):         return [e.model_dump() for e in self._email_log]
    def get_run_metadata(self):      return self._run_metadata