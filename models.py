from dataclasses import dataclass
from datetime import datetime
from typing import Optional

# (keyword found in category name, department). First match wins.
# Adjust the right-hand side to match the categories in config.py.
DEPARTMENT_KEYWORDS = [
    ("water", "Water & Sanitation Department"),
    ("sanit", "Water & Sanitation Department"),
    ("waste", "Water & Sanitation Department"),
    ("electric", "Energy & Power Department"),
    ("power", "Energy & Power Department"),
    ("road", "Roads & Transport Department"),
    ("transport", "Roads & Transport Department"),
    ("health", "Ministry of Health"),
    ("educat", "Ministry of Education"),
    ("school", "Ministry of Education"),
    ("security", "Police & Public Safety"),
    ("police", "Police & Public Safety"),
    ("corrupt", "Anti-Corruption Commission"),
]
DEFAULT_DEPARTMENT = "General Public Services"

URGENT_KEYWORDS = ("water", "health", "security", "police", "electric", "power")


def route_department(category: str) -> str:
    cat = (category or "").lower()
    for keyword, department in DEPARTMENT_KEYWORDS:
        if keyword in cat:
            return department
    return DEFAULT_DEPARTMENT


def compute_priority(severity: int, category: str) -> int:
    """0-100 score: severity (1-5) * 12, plus a bonus for urgent service areas."""
    cat = (category or "").lower()
    bonus = 20 if any(k in cat for k in URGENT_KEYWORDS) else 10
    return min(100, int(severity) * 12 + bonus)


@dataclass
class Complaint:
    tracking_id: str = ""
    citizen_name: str = ""
    citizen_phone: str = ""
    district: str = ""
    category: str = ""
    title: str = ""
    description: str = ""
    severity: int = 3
    status: str = "Pending"
    priority: int = 0
    department: str = ""
    created_at: Optional[datetime] = None
    id: Optional[int] = None

    def department_routing(self) -> str:
        return self.department or route_department(self.category)


    def to_dict(self):
        return {
        "tracking_id": self.tracking_id, "citizen_name": self.citizen_name,
        "citizen_phone": self.citizen_phone, "district": self.district,
        "category": self.category, "title": self.title,
        "description": self.description, "severity": self.severity,
        "status": self.status, "priority": self.priority,
        "department": self.department,
        "created_at": self.created_at or datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }