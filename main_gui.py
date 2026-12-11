import sys
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QBrush, QColor
from PyQt6.QtWidgets import (
    QApplication,
    QComboBox,
    QFormLayout,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)
from auth import AuthManager, User
from config import IMMUTABLE_CATEGORIES, IMMUTABLE_STATUSES
from database import DatabaseManager
from login_dialog import AddUserDialog, LoginDialog
from manager import ComplaintManager
from theme import (
    BLUE, GREEN, RED, STATUS_COLORS, SEVERITY_COLORS, STYLESHEET,
)


class NumericItem(QTableWidgetItem):
    """Table cell that sorts as a number (so 10 > 9, not '10' < '9')."""

    def __lt__(self, other: "QTableWidgetItem") -> bool:
        try:
            return int(self.text()) < int(other.text())
        except ValueError:
            return super().__lt__(other)


def _button(text: str, variant: str | None = None) -> QPushButton:
    btn = QPushButton(text)
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    if variant:
        btn.setProperty("variant", variant)
    return btn


class CitizenComplaintWindow(QMainWindow):
    """PyQt6 GUI for the Government Citizen Complaint System (Task 1)."""

    COLUMNS = [
        "Tracking ID", "Citizen Name", "Phone", "District", "Category",
        "Title", "Severity", "Priority", "Status", "Department", "Created At",
    ]
    TITLE_COL, SEVERITY_COL, PRIORITY_COL, STATUS_COL = 5, 6, 7, 8

    def __init__(self, manager: ComplaintManager, auth: AuthManager, user: User) -> None:
        super().__init__()
        self.manager = manager
        self.auth = auth
        self.user = user
        self.logout_requested = False
        self.selected_tracking_id: str | None = None

        self.setWindowTitle("Citizen Complaint System — Digital Public Good (PyQt6 + PostgreSQL)")
        self.resize(1300, 780)
        self.setMinimumSize(1000, 640)
        self._setup_ui()
        self._set_selected(None)
        self._refresh_table()

    # ------------------------------------------------------------------ UI
    def _setup_ui(self) -> None:
        central = QWidget()
        central.setObjectName("central")
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(16, 16, 16, 12)
        root.setSpacing(12)

        root.addWidget(self._build_header())
        root.addLayout(self._build_stats())

        body = QHBoxLayout()
        body.setSpacing(14)
        root.addLayout(body, stretch=1)
        body.addWidget(self._build_form_panel())
        body.addLayout(self._build_table_panel(), stretch=1)

    def _build_header(self) -> QFrame:
        header = QFrame()
        header.setObjectName("header")
        outer = QHBoxLayout(header)
        outer.setContentsMargins(20, 14, 20, 14)

        text_col = QVBoxLayout()
        text_col.setSpacing(2)
        title = QLabel("Government Citizen Complaint & Service Routing Portal")
        title.setObjectName("headerTitle")
        sub = QLabel("Submit, track and route public service complaints to the right department")
        sub.setObjectName("headerSub")
        text_col.addWidget(title)
        text_col.addWidget(sub)
        outer.addLayout(text_col, stretch=1)

        chip = QLabel(f"👤 {self.user.full_name}  ·  {self.user.role.title()}")
        chip.setObjectName("userChip")
        outer.addWidget(chip)

        if self.user.is_admin:
            add_user_btn = _button("＋ Add user", "ghost")
            add_user_btn.clicked.connect(self._on_add_user)
            outer.addWidget(add_user_btn)
        logout_btn = _button("Log out", "ghost")
        logout_btn.clicked.connect(self._on_logout)
        outer.addWidget(logout_btn)
        return header

    def _build_stats(self) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setSpacing(12)
        self.stat_labels: dict[str, QLabel] = {}
        for key, caption, color in (
            ("total", "Total complaints", BLUE),
            ("open", "Open", "#E0A100"),
            ("resolved", "Resolved", GREEN),
            ("critical", "Critical (priority ≥ 70)", RED),
        ):
            card = QFrame()
            card.setObjectName("statCard")
            card.setStyleSheet(f"QFrame#statCard {{ border-left: 5px solid {color}; }}")
            lay = QVBoxLayout(card)
            lay.setContentsMargins(14, 8, 14, 8)
            lay.setSpacing(0)
            value = QLabel("0")
            value.setObjectName("statValue")
            value.setStyleSheet(f"color: {color};")
            cap = QLabel(caption)
            cap.setObjectName("statLabel")
            lay.addWidget(value)
            lay.addWidget(cap)
            self.stat_labels[key] = value
            row.addWidget(card)
        return row

    def _build_form_panel(self) -> QGroupBox:
        form_group = QGroupBox("Submit / Update Complaint")
        form_group.setFixedWidth(370)
        form = QFormLayout(form_group)
        form.setVerticalSpacing(10)

        self.tracking_label = QLabel("Auto-generated on Add")
        self.tracking_label.setObjectName("trackingBadge")

        self.citizen_name_input = QLineEdit()
        self.citizen_name_input.setPlaceholderText("e.g., Aminata Kamara")
        self.phone_input = QLineEdit()
        self.phone_input.setPlaceholderText("e.g., +232-76-000000")
        self.district_input = QLineEdit()
        self.district_input.setPlaceholderText("e.g., Western Area Urban / Ward 412")

        self.category_combo = QComboBox()
        self.category_combo.addItems(IMMUTABLE_CATEGORIES)

        self.title_input = QLineEdit()
        self.title_input.setPlaceholderText("Short summary of issue")

        self.description_input = QTextEdit()
        self.description_input.setPlaceholderText("Provide location details and impact...")
        self.description_input.setFixedHeight(90)

        self.severity_spin = QSpinBox()
        self.severity_spin.setRange(1, 5)
        self.severity_spin.setValue(3)

        self.status_combo = QComboBox()
        self.status_combo.addItems(IMMUTABLE_STATUSES)

        form.addRow("Tracking ID:", self.tracking_label)
        form.addRow("Citizen Name*:", self.citizen_name_input)
        form.addRow("Phone*:", self.phone_input)
        form.addRow("District/Ward*:", self.district_input)
        form.addRow("Category*:", self.category_combo)
        form.addRow("Title*:", self.title_input)
        form.addRow("Description*:", self.description_input)
        form.addRow("Severity (1-5):", self.severity_spin)
        form.addRow("Status:", self.status_combo)

        row1 = QHBoxLayout()
        self.add_btn = _button("＋ Add", "primary")
        self.update_btn = _button("✎ Update", "secondary")
        self.clear_btn = _button("Clear")
        for b in (self.add_btn, self.update_btn, self.clear_btn):
            row1.addWidget(b)
        form.addRow(row1)

        row2 = QHBoxLayout()
        self.delete_btn = _button("🗑 Delete", "danger")
        self.refresh_btn = _button("⟳ Refresh from DB")
        row2.addWidget(self.delete_btn)
        row2.addWidget(self.refresh_btn)
        form.addRow(row2)

        self.add_btn.clicked.connect(self._on_add)
        self.update_btn.clicked.connect(self._on_update)
        self.delete_btn.clicked.connect(self._on_delete)
        self.clear_btn.clicked.connect(self._clear_form)
        self.refresh_btn.clicked.connect(self._on_refresh_db)
        return form_group

    def _build_table_panel(self) -> QVBoxLayout:
        right = QVBoxLayout()
        right.setSpacing(10)

        # FIX: original added the search box and the category combo *after* both
        # labels, so the labels were both on the left ("Search: Category: [box] [combo]").
        bar = QHBoxLayout()
        bar.addWidget(QLabel("Search:"))
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search ID, citizen, district, title, status or department...")
        self.search_input.setClearButtonEnabled(True)
        bar.addWidget(self.search_input, stretch=1)
        bar.addWidget(QLabel("Category:"))
        self.filter_category_combo = QComboBox()
        self.filter_category_combo.addItem("All")
        self.filter_category_combo.addItems(IMMUTABLE_CATEGORIES)
        self.filter_category_combo.setMinimumWidth(150)
        bar.addWidget(self.filter_category_combo)
        right.addLayout(bar)

        # FIX: connect through lambdas – textChanged/currentTextChanged emit a
        # string argument that _refresh_table() does not accept.
        self.search_input.textChanged.connect(lambda _t: self._refresh_table())
        self.filter_category_combo.currentTextChanged.connect(lambda _t: self._refresh_table())

        self.table = QTableWidget(0, len(self.COLUMNS))
        self.table.setHorizontalHeaderLabels(self.COLUMNS)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        self.table.verticalHeader().setVisible(False)
        self.table.setSortingEnabled(True)
        hdr = self.table.horizontalHeader()
        hdr.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(self.TITLE_COL, QHeaderView.ResizeMode.Interactive)
        self.table.setColumnWidth(self.TITLE_COL, 230)
        hdr.setStretchLastSection(False)
        # FIX: cellClicked ignored keyboard navigation; selection signal covers both.
        self.table.itemSelectionChanged.connect(self._on_selection_changed)
        right.addWidget(self.table, stretch=1)
        return right

    # ------------------------------------------------------------ helpers
    def _set_selected(self, tracking_id: str | None) -> None:
        self.selected_tracking_id = tracking_id
        has = tracking_id is not None
        self.update_btn.setEnabled(has)
        self.delete_btn.setEnabled(has and self.user.is_admin)  # officers cannot delete
        self.delete_btn.setToolTip("" if self.user.is_admin else "Only administrators can delete complaints")
        self.add_btn.setEnabled(not has)  # avoid accidentally adding a duplicate of a loaded record

    def _form_values(self) -> dict:
        return dict(
            citizen_name=self.citizen_name_input.text(),
            citizen_phone=self.phone_input.text(),
            district=self.district_input.text(),
            category=self.category_combo.currentText(),
            title=self.title_input.text(),
            description=self.description_input.toPlainText(),
            severity=self.severity_spin.value(),
            status=self.status_combo.currentText(),
        )

    def _refresh_stats(self) -> None:
        for key, value in self.manager.get_stats().items():
            self.stat_labels[key].setText(str(value))

    @staticmethod
    def _badge(item: QTableWidgetItem, colors: tuple[str, str]) -> None:
        bg, fg = colors
        item.setBackground(QBrush(QColor(bg)))
        item.setForeground(QBrush(QColor(fg)))
        item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
        font = item.font()
        font.setBold(True)
        item.setFont(font)

    def _refresh_table(self) -> None:
        rows = self.manager.get_all_dicts(
            search_query=self.search_input.text(),
            category_filter=self.filter_category_combo.currentText(),
        )
        self.table.setSortingEnabled(False)  # sorting while filling scrambles rows
        self.table.blockSignals(True)
        self.table.setRowCount(len(rows))
        for r, item in enumerate(rows):
            values = [
                item["tracking_id"], item["citizen_name"], item["citizen_phone"],
                item["district"], item["category"], item["title"],
                str(item["severity"]), str(item["priority"]), item["status"],
                item["department"], item["created_at"],
            ]
            for c, val in enumerate(values):
                if c in (self.SEVERITY_COL, self.PRIORITY_COL):
                    cell: QTableWidgetItem = NumericItem(val)
                    cell.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                else:
                    cell = QTableWidgetItem(val)
                if c == self.SEVERITY_COL:
                    self._badge(cell, SEVERITY_COLORS[item["severity"]])
                elif c == self.PRIORITY_COL:
                    p = item["priority"]
                    color = SEVERITY_COLORS[5] if p >= 70 else SEVERITY_COLORS[3] if p >= 40 else SEVERITY_COLORS[1]
                    self._badge(cell, color)
                elif c == self.STATUS_COL:
                    self._badge(cell, STATUS_COLORS[item["status"]])
                self.table.setItem(r, c, cell)
        self.table.blockSignals(False)
        self.table.setSortingEnabled(True)

        # keep the selected record highlighted after a refresh
        if self.selected_tracking_id:
            for r in range(self.table.rowCount()):
                if self.table.item(r, 0).text() == self.selected_tracking_id:
                    self.table.blockSignals(True)
                    self.table.selectRow(r)
                    self.table.blockSignals(False)
                    break

        self._refresh_stats()
        self.statusBar().showMessage(f"Showing {len(rows)} complaint record(s)")

    # ------------------------------------------------------------ slots
    def _on_selection_changed(self) -> None:
        selected = self.table.selectionModel().selectedRows()
        if not selected:
            return
        id_item = self.table.item(selected[0].row(), 0)
        if not id_item:
            return
        complaint = self.manager.get_by_id(id_item.text())
        if not complaint:
            return

        self._set_selected(complaint.tracking_id)
        self.tracking_label.setText(complaint.tracking_id)
        self.citizen_name_input.setText(complaint.citizen_name)
        self.phone_input.setText(complaint.citizen_phone)
        self.district_input.setText(complaint.district)
        self.category_combo.setCurrentText(complaint.category)
        self.title_input.setText(complaint.title)
        self.description_input.setPlainText(complaint.description)
        self.severity_spin.setValue(complaint.severity)
        self.status_combo.setCurrentText(complaint.status)

    def _clear_form(self) -> None:
        self._set_selected(None)
        self.tracking_label.setText("Auto-generated on Add")
        self.citizen_name_input.clear()
        self.phone_input.clear()
        self.district_input.clear()
        self.category_combo.setCurrentIndex(0)
        self.title_input.clear()
        self.description_input.clear()
        self.severity_spin.setValue(3)
        self.status_combo.setCurrentIndex(0)
        self.table.clearSelection()

    def _on_add(self) -> None:
        try:
            created = self.manager.add_complaint(**self._form_values())
        except Exception as exc:
            QMessageBox.warning(self, "Validation / Database Error", str(exc))
            return
        self._refresh_table()
        self._clear_form()
        QMessageBox.information(
            self, "Complaint Submitted",
            f"Created {created.tracking_id}\nRouted to: {created.department_routing()}",
        )

    def _on_update(self) -> None:
        if not self.selected_tracking_id:
            QMessageBox.information(self, "Select Record", "Click a row in the table first to update it.")
            return
        try:
            updated = self.manager.update_complaint(
                tracking_id=self.selected_tracking_id, **self._form_values()
            )
        except Exception as exc:
            QMessageBox.warning(self, "Update Error", str(exc))
            return
        self._refresh_table()
        QMessageBox.information(self, "Updated", f"Updated {updated.tracking_id} successfully.")

    def _on_delete(self) -> None:
        if not self.user.is_admin:
            QMessageBox.warning(self, "Not allowed", "Only administrators can delete complaints.")
            return
        if not self.selected_tracking_id:
            QMessageBox.information(self, "Select Record", "Click a row in the table first to delete it.")
            return
        confirm = QMessageBox.question(
            self, "Confirm Delete",
            f"Delete complaint {self.selected_tracking_id} permanently?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,  # safer default
        )
        if confirm != QMessageBox.StandardButton.Yes:
            return
        tid = self.selected_tracking_id
        try:
            self.manager.delete_complaint(tid)
        except Exception as exc:
            QMessageBox.warning(self, "Delete Error", str(exc))
            return
        self._clear_form()
        self._refresh_table()
        QMessageBox.information(self, "Deleted", f"Deleted {tid}.")

    def _on_add_user(self) -> None:
        dlg = AddUserDialog(self.auth, self)
        if dlg.exec():
            QMessageBox.information(
                self, "User created",
                f"Account '{dlg.created.username}' ({dlg.created.role}) can now sign in.",
            )

    def _on_logout(self) -> None:
        confirm = QMessageBox.question(
            self, "Log out", "Log out of the complaint system?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if confirm == QMessageBox.StandardButton.Yes:
            self.logout_requested = True
            self.close()

    def _on_refresh_db(self) -> None:
        try:
            self.manager.load_from_db()
        except Exception as exc:
            QMessageBox.critical(self, "Database Error", str(exc))
            return
        if self.selected_tracking_id and not self.manager.get_by_id(self.selected_tracking_id):
            self._clear_form()  # record was removed elsewhere
        self._refresh_table()
        QMessageBox.information(self, "Synced", "Reloaded latest records from PostgreSQL.")


def main() -> None:
    app = QApplication(sys.argv)
    app.setStyle("Fusion")  # consistent look on every OS so the stylesheet renders the same
    app.setStyleSheet(STYLESHEET)

    db = DatabaseManager()
    try:
        db.initialize_schema()
        manager = ComplaintManager(db)
        auth = AuthManager(db)
        auth.has_users()  # fail early if the database is unreachable
    except Exception as exc:
        QMessageBox.critical(
            None,
            "PostgreSQL Connection Failed",
            f"Could not connect to PostgreSQL.\nCheck PGHOST, PGPORT, PGDATABASE, PGUSER, PGPASSWORD.\n\nDetails: {exc}",
        )
        sys.exit(1)

    exit_code = 0
    while True:  # login -> app -> (logout) -> login ...
        login = LoginDialog(auth)
        if login.exec() != LoginDialog.DialogCode.Accepted or login.user is None:
            break  # window closed without signing in
        try:
            manager.load_from_db()
        except Exception as exc:
            QMessageBox.critical(None, "Database Error", str(exc))
            exit_code = 1
            break
        window = CitizenComplaintWindow(manager, auth, login.user)
        window.statusBar().showMessage(f"Signed in as {login.user.username} ({login.user.role})", 4000)
        window.show()
        exit_code = app.exec()
        if not window.logout_requested:
            break

    db.close()
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
