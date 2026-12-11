"""Colour palette + Qt stylesheet (inspired by the Sierra Leone flag: green, white, blue)."""

GREEN = "#1EB53A"
GREEN_DARK = "#14862B"
BLUE = "#0072C6"
BLUE_DARK = "#005A9E"
NAVY = "#0B2545"
BG = "#F3F6FA"
CARD = "#FFFFFF"
BORDER = "#D6DEE8"
TEXT = "#1F2D3D"
MUTED = "#6B7A8C"
RED = "#D64545"
RED_DARK = "#B03030"

# status -> (background, foreground)
STATUS_COLORS = {
    "Submitted":    ("#E3EFFB", "#0B5CA8"),
    "Pending":      ("#FFF3D6", "#8A5A00"),
    "Under Review": ("#FFF3D6", "#8A5A00"),
    "In Progress":  ("#E8E2FA", "#4B2FA3"),
    "Resolved":     ("#DDF5E3", "#14732A"),
    "Rejected":     ("#FBE1E1", "#A12B2B"),
}

# severity 1..5 -> (background, foreground)
SEVERITY_COLORS = {
    1: ("#DDF5E3", "#14732A"),
    2: ("#EAF6D9", "#4C7A12"),
    3: ("#FFF3D6", "#8A5A00"),
    4: ("#FFE3CC", "#B14A00"),
    5: ("#FBE1E1", "#A12B2B"),
}

STYLESHEET = f"""
QMainWindow, QWidget#central {{ background: {BG}; }}
QWidget {{ color: {TEXT}; font-family: "Segoe UI", "Inter", "Helvetica Neue", Arial; font-size: 13px; }}

/* ---------- Header ---------- */
QFrame#header {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 {GREEN_DARK}, stop:0.5 {BLUE}, stop:1 {NAVY});
    border-radius: 12px;
}}
QLabel#headerTitle {{ color: white; font-size: 20px; font-weight: 700; background: transparent; }}
QLabel#headerSub   {{ color: #DCEBFA; font-size: 12px; background: transparent; }}

/* ---------- Stat cards ---------- */
QFrame#statCard {{ background: {CARD}; border: 1px solid {BORDER}; border-radius: 10px; }}
QLabel#statValue {{ font-size: 24px; font-weight: 700; background: transparent; }}
QLabel#statLabel {{ color: {MUTED}; font-size: 12px; background: transparent; }}

/* ---------- Form panel ---------- */
QGroupBox {{
    background: {CARD}; border: 1px solid {BORDER}; border-radius: 12px;
    margin-top: 14px; padding: 16px 12px 12px 12px; font-weight: 600;
}}
QGroupBox::title {{
    subcontrol-origin: margin; left: 14px; padding: 0 8px;
    color: {BLUE_DARK}; background: {BG}; border-radius: 6px;
}}
QLabel {{ background: transparent; }}
QLabel#trackingBadge {{
    background: #E3EFFB; color: {BLUE_DARK}; border-radius: 6px;
    padding: 4px 10px; font-weight: 600;
}}

QLineEdit, QTextEdit, QSpinBox, QComboBox {{
    background: #FBFCFE; border: 1px solid {BORDER}; border-radius: 8px;
    padding: 6px 8px; selection-background-color: {BLUE};
}}
QLineEdit:focus, QTextEdit:focus, QSpinBox:focus, QComboBox:focus {{ border: 1.5px solid {BLUE}; background: white; }}
QComboBox QAbstractItemView {{
    background: white; color: {TEXT}; border: 1px solid {BORDER};
    selection-background-color: {BLUE}; selection-color: white;
}}

/* ---------- Buttons ---------- */
QPushButton {{
    border: none; border-radius: 8px; padding: 8px 14px; font-weight: 600;
    background: #E8EDF3; color: {TEXT};
}}
QPushButton:hover {{ background: #DCE3EC; }}
QPushButton:disabled {{ background: #EEF1F5; color: #A8B3C0; }}
QPushButton[variant="primary"]   {{ background: {GREEN}; color: white; }}
QPushButton[variant="primary"]:hover {{ background: {GREEN_DARK}; }}
QPushButton[variant="secondary"] {{ background: {BLUE}; color: white; }}
QPushButton[variant="secondary"]:hover {{ background: {BLUE_DARK}; }}
QPushButton[variant="danger"]    {{ background: {RED}; color: white; }}
QPushButton[variant="danger"]:hover {{ background: {RED_DARK}; }}
QPushButton[variant="primary"]:disabled, QPushButton[variant="secondary"]:disabled,
QPushButton[variant="danger"]:disabled {{ background: #EEF1F5; color: #A8B3C0; }}

/* ---------- Table ---------- */
QTableWidget {{
    background: {CARD}; alternate-background-color: #F7FAFD;
    border: 1px solid {BORDER}; border-radius: 10px; gridline-color: transparent;
    selection-background-color: #CFE5F8; selection-color: {TEXT};
}}
QTableWidget::item {{ padding: 6px; border-bottom: 1px solid #EDF1F6; }}
QHeaderView::section {{
    background: {NAVY}; color: white; padding: 9px 8px; border: none;
    font-weight: 600;
}}
QHeaderView::section:first {{ border-top-left-radius: 10px; }}
QHeaderView::section:last  {{ border-top-right-radius: 10px; }}

QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: #BFCAD8; border-radius: 4px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: {BLUE}; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 2px; }}
QScrollBar::handle:horizontal {{ background: #BFCAD8; border-radius: 4px; min-width: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}

QStatusBar {{ background: {NAVY}; color: white; }}
QMessageBox {{ background: white; }}
"""

LOGIN_QSS = f"""
QDialog {{ background: white; }}
QFrame#loginBrand {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {GREEN_DARK}, stop:0.55 {BLUE}, stop:1 {NAVY});
}}
QLabel#brandTitle {{ color: white; font-size: 24px; font-weight: 700; }}
QLabel#brandText  {{ color: #DCEBFA; font-size: 13px; }}
QLabel#loginTitle {{ font-size: 24px; font-weight: 700; color: {NAVY}; }}
QLabel#loginSub   {{ color: {MUTED}; }}
QLabel#errorLabel {{
    background: #FBE1E1; color: #A12B2B; border-radius: 8px; padding: 8px 10px; font-weight: 600;
}}
QCheckBox {{ color: {MUTED}; spacing: 6px; }}
QPushButton#loginBtn {{ padding: 11px; font-size: 14px; }}
QPushButton[variant="ghost"] {{
    background: rgba(255,255,255,0.16); color: white; border: 1px solid rgba(255,255,255,0.35);
    padding: 6px 12px;
}}
QPushButton[variant="ghost"]:hover {{ background: rgba(255,255,255,0.30); }}
QLabel#userChip {{
    color: white; background: rgba(255,255,255,0.16); border-radius: 12px;
    padding: 5px 12px; font-weight: 600;
}}
"""
STYLESHEET = STYLESHEET + LOGIN_QSS
