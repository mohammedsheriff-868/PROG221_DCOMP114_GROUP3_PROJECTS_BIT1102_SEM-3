from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QFrame, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QVBoxLayout, QWidget,
)
from auth import ROLES, AuthManager, User


def _password_field(placeholder: str) -> QLineEdit:
    field = QLineEdit()
    field.setEchoMode(QLineEdit.EchoMode.Password)
    field.setPlaceholderText(placeholder)
    return field


def _button(text: str, variant: str) -> QPushButton:
    btn = QPushButton(text)
    btn.setProperty("variant", variant)
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    return btn


class LoginDialog(QDialog):
    """Sign-in window. On the very first run (no users yet) it becomes 'Create administrator'."""

    def __init__(self, auth: AuthManager) -> None:
        super().__init__()
        self.auth = auth
        self.user: User | None = None
        self.first_run = not auth.has_users()

        self.setObjectName("loginDialog")
        self.setWindowTitle("Sign in — Citizen Complaint System")
        self.setFixedSize(800, 520 if self.first_run else 470)
        self._build()

    def _build(self) -> None:
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ---- left brand panel
        brand = QFrame()
        brand.setObjectName("loginBrand")
        brand.setFixedWidth(300)
        bl = QVBoxLayout(brand)
        bl.setContentsMargins(30, 40, 30, 40)
        icon = QLabel("🏛")
        icon.setStyleSheet("font-size: 54px; background: transparent;")
        title = QLabel("Citizen Complaint\n& Service Portal")
        title.setObjectName("brandTitle")
        text = QLabel("Report, track and route public service complaints to the right department.")
        text.setObjectName("brandText")
        text.setWordWrap(True)
        bl.addWidget(icon)
        bl.addSpacing(10)
        bl.addWidget(title)
        bl.addSpacing(8)
        bl.addWidget(text)
        bl.addStretch(1)
        foot = QLabel("Digital Public Good · Do No Harm")
        foot.setObjectName("brandText")
        bl.addWidget(foot)
        root.addWidget(brand)

        # ---- right form panel
        right = QWidget()
        rl = QVBoxLayout(right)
        rl.setContentsMargins(44, 36, 44, 30)
        rl.setSpacing(10)

        heading = QLabel("Create administrator account" if self.first_run else "Welcome back")
        heading.setObjectName("loginTitle")
        sub = QLabel(
            "No accounts exist yet. Set up the first administrator."
            if self.first_run else "Sign in to manage citizen complaints."
        )
        sub.setObjectName("loginSub")
        sub.setWordWrap(True)
        rl.addWidget(heading)
        rl.addWidget(sub)
        rl.addSpacing(6)

        self.error_label = QLabel("")
        self.error_label.setObjectName("errorLabel")
        self.error_label.setWordWrap(True)
        self.error_label.hide()
        rl.addWidget(self.error_label)

        self.fullname_input = QLineEdit()
        self.fullname_input.setPlaceholderText("Full name")
        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("Username")
        self.password_input = _password_field("Password")
        self.confirm_input = _password_field("Confirm password")

        if self.first_run:
            rl.addWidget(self.fullname_input)
        rl.addWidget(self.username_input)
        rl.addWidget(self.password_input)
        if self.first_run:
            rl.addWidget(self.confirm_input)

        self.show_pw = QCheckBox("Show password")
        self.show_pw.toggled.connect(self._toggle_password)
        rl.addWidget(self.show_pw)

        self.submit_btn = _button("Create account & sign in" if self.first_run else "Sign in", "primary")
        self.submit_btn.setObjectName("loginBtn")
        self.submit_btn.setDefault(True)  # Enter key submits
        self.submit_btn.clicked.connect(self._submit)
        rl.addSpacing(4)
        rl.addWidget(self.submit_btn)
        rl.addStretch(1)
        hint = QLabel("Passwords are stored as salted hashes — never in plain text.")
        hint.setObjectName("loginSub")
        hint.setWordWrap(True)
        rl.addWidget(hint)
        root.addWidget(right, stretch=1)

        self.username_input.setFocus()

    def _toggle_password(self, visible: bool) -> None:
        mode = QLineEdit.EchoMode.Normal if visible else QLineEdit.EchoMode.Password
        self.password_input.setEchoMode(mode)
        self.confirm_input.setEchoMode(mode)

    def _show_error(self, message: str) -> None:
        self.error_label.setText(message)
        self.error_label.show()

    def _submit(self) -> None:
        username = self.username_input.text()
        password = self.password_input.text()
        try:
            if self.first_run:
                if password != self.confirm_input.text():
                    raise ValueError("Passwords do not match.")
                self.auth.register(username, self.fullname_input.text(), password, role="admin")
            if not username.strip() or not password:
                raise ValueError("Enter your username and password.")
            user = self.auth.authenticate(username, password)
        except (ValueError, PermissionError) as exc:
            self._show_error(str(exc))
            return
        except Exception as exc:  # database problems
            self._show_error(f"Database error: {exc}")
            return

        if user is None:
            self.password_input.clear()
            self.password_input.setFocus()
            self._show_error("Incorrect username or password.")
            return
        self.user = user
        self.accept()


class AddUserDialog(QDialog):
    """Admin-only: create another account (officer or admin)."""

    def __init__(self, auth: AuthManager, parent=None) -> None:
        super().__init__(parent)
        self.auth = auth
        self.setWindowTitle("Add user")
        self.setFixedWidth(380)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(26, 22, 26, 22)
        lay.setSpacing(10)
        head = QLabel("Add a new user")
        head.setObjectName("loginTitle")
        head.setStyleSheet("font-size: 20px;")
        lay.addWidget(head)

        self.error_label = QLabel("")
        self.error_label.setObjectName("errorLabel")
        self.error_label.setWordWrap(True)
        self.error_label.hide()
        lay.addWidget(self.error_label)

        self.fullname = QLineEdit(); self.fullname.setPlaceholderText("Full name")
        self.username = QLineEdit(); self.username.setPlaceholderText("Username")
        self.role = QComboBox(); self.role.addItems(ROLES)
        self.password = _password_field("Password (8+ chars, letters & numbers)")
        self.confirm = _password_field("Confirm password")
        for w in (self.fullname, self.username, self.role, self.password, self.confirm):
            lay.addWidget(w)

        row = QHBoxLayout()
        cancel = _button("Cancel", "")
        cancel.clicked.connect(self.reject)
        self.create_btn = _button("Create user", "primary")
        self.create_btn.setDefault(True)
        self.create_btn.clicked.connect(self._create)
        row.addWidget(cancel)
        row.addWidget(self.create_btn)
        lay.addLayout(row)

    def _create(self) -> None:
        try:
            if self.password.text() != self.confirm.text():
                raise ValueError("Passwords do not match.")
            self.created = self.auth.register(
                self.username.text(), self.fullname.text(), self.password.text(), self.role.currentText()
            )
        except Exception as exc:
            self.error_label.setText(str(exc))
            self.error_label.show()
            return
        self.accept()
