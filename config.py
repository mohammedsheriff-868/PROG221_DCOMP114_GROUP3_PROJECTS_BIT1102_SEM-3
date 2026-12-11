from dataclasses import dataclass
from idlelib import config


@dataclass
class DBConfig:
    host: str = "localhost"
    port: int = 5432
    dbname: str = "complaint_db"
    user: str = "postgres"
    password: str = "Fanta-868"
    #keep these too, because main_gui.py need am
    #we go put them outside the class

IMMUTABLE_CATEGORIES = [
    "Academics",
    "Administration",
    "Facilities",
    "Finance",
    "Hostel",
    "Other"
]
IMMUTABLE_STATUSES = [
    "Pending",
    "In Progress",
    "Resolved",
    "Rejected"
]
#Default config way database. py go use
config = DBConfig