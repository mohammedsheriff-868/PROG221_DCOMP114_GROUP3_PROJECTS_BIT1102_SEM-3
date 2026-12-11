import uuid
from dataclasses import asdict, fields, is_dataclass
from datetime import datetime

from database import DatabaseManager
from models import Complaint, compute_priority, route_department

COMPLAINT_FIELDS = {f.name for f in fields(Complaint)}
RESOLVED_STATUSES = {"resolved", "closed"}


def _as_dict(row):
    if isinstance(row, dict):
        return dict(row)
    if is_dataclass(row):
        return asdict(row)
    return None


class ComplaintManager:
    def __init__(self, db=None):
        self.db = db if db is not None else DatabaseManager()
        self.complaints: list[dict] = []

    # ------------------------------------------------------------ loading
    def load_from_db(self):
        rows = self.db.fetch_all_complaints()
        self.complaints = [d for d in (_as_dict(r) for r in rows) if d]

    def get_complaints(self):
        return self.db.fetch_all_complaints()

    # ------------------------------------------------------------ queries
    def get_all_dicts(self, search_query=None, category_filter=None, status_filter=None):
        query = (search_query or "").strip().lower()
        result = []
        for d in self.complaints:
            if query:
                text = " ".join(
                    str(d.get(k, "")) for k in (
                        "tracking_id", "citizen_name", "district",
                        "title", "description", "status", "department",
                    )
                ).lower()
                if query not in text:
                    continue
            if category_filter and category_filter not in ("All", "All Categories", ""):
                if str(d.get("category", "")) != category_filter:
                    continue
            if status_filter and status_filter not in ("All", ""):
                if str(d.get("status", "")) != status_filter:
                    continue

            row = dict(d)
            row["severity"] = int(row.get("severity") or 3)
            row["priority"] = int(row.get("priority") or 0)
            row["department"] = row.get("department") or route_department(row.get("category", ""))
            row["created_at"] = str(row.get("created_at") or "")
            for key in ("tracking_id", "citizen_name", "citizen_phone", "district",
                        "category", "title", "status"):
                row[key] = str(row.get(key) or "")
            result.append(row)
        return result

    def get_by_id(self, tracking_id):
        for d in self.complaints:
            if str(d.get("tracking_id")) == str(tracking_id):
                return Complaint(**{k: v for k, v in d.items() if k in COMPLAINT_FIELDS})
        return None

    def get_stats(self) -> dict:
        total = len(self.complaints)
        resolved = sum(
            1 for d in self.complaints
            if str(d.get("status", "")).strip().lower() in RESOLVED_STATUSES
        )
        critical = sum(1 for d in self.complaints if int(d.get("priority") or 0) >= 70)
        return {
            "total": total,
            "open": total - resolved,
            "resolved": resolved,
            "critical": critical,
        }

    # ------------------------------------------------------------ validation
    @staticmethod
    def _validate(citizen_name, citizen_phone, district, title, description, severity):
        if not str(citizen_name).strip():
            raise ValueError("Citizen name is required.")
        if len(str(citizen_phone).strip()) < 7:
            raise ValueError("Enter a valid phone number.")
        if not str(district).strip():
            raise ValueError("District/Ward is required.")
        if not str(title).strip():
            raise ValueError("Title is required.")
        if not str(description).strip():
            raise ValueError("Description is required.")
        if not 1 <= int(severity) <= 5:
            raise ValueError("Severity must be between 1 and 5.")

    # ------------------------------------------------------------ changes
    def add_complaint(self, citizen_name, citizen_phone, district, category,
                      title, description, severity=3, status="Pending", **_ignored):
        self._validate(citizen_name, citizen_phone, district, title, description, severity)
        severity = int(severity)
        complaint = Complaint(
            tracking_id=f"CMP-{datetime.now():%Y%m%d}-{uuid.uuid4().hex[:6].upper()}",
            citizen_name=citizen_name.strip(),
            citizen_phone=citizen_phone.strip(),
            district=district.strip(),
            category=category,
            title=title.strip(),
            description=description.strip(),
            severity=severity,
            status=status,
            priority=compute_priority(severity, category),
            department=route_department(category),
        )
        self.db.insert_complaint(complaint)
        self.load_from_db()
        return complaint

    def update_complaint(self, tracking_id, citizen_name, citizen_phone, district,
                         category, title, description, severity=3, status="Pending",
                         **_ignored):
        existing = self.get_by_id(tracking_id)
        if existing is None:
            raise ValueError(f"Complaint {tracking_id} was not found.")
        self._validate(citizen_name, citizen_phone, district, title, description, severity)
        severity = int(severity)
        complaint = Complaint(
            id=existing.id,
            tracking_id=tracking_id,
            citizen_name=citizen_name.strip(),
            citizen_phone=citizen_phone.strip(),
            district=district.strip(),
            category=category,
            title=title.strip(),
            description=description.strip(),
            severity=severity,
            status=status,
            priority=compute_priority(severity, category),
            department=route_department(category),
            created_at=existing.created_at,
        )
        self.db.update_complaint(complaint)
        self.load_from_db()
        return complaint

    def update_status(self, tracking_id, status):
        existing = self.get_by_id(tracking_id)
        if existing is None:
            return None
        existing.status = status
        result = self.db.update_complaint(existing)
        self.load_from_db()
        return result

    def delete_complaint(self, tracking_id):
        result = self.db.delete_complaint(tracking_id)
        self.load_from_db()
        return result