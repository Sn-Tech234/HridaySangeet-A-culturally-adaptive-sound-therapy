import datetime
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QLabel, QComboBox, QPushButton, QFormLayout, QCheckBox
)


class StartupConfigDialog(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("HridaySangeet — Context & Cultural Configuration")
        self.setFixedSize(480, 340)
        self.setStyleSheet("background-color: #F8F9F9; font-family: Arial;")
        self.user_config = {}
        self.init_ui()

    def get_default_time_period(self):
        hour = datetime.datetime.now().hour
        if 5 <= hour < 12:
            return "Morning (Pratah — 05:00 to 12:00)"
        elif 12 <= hour < 17:
            return "Afternoon (Madhyahna — 12:00 to 17:00)"
        elif 17 <= hour < 21:
            return "Evening (Sandhya — 17:00 to 21:00)"
        else:
            return "Night (Ratri — 21:00 to 05:00)"

    def init_ui(self):
        layout = QVBoxLayout()

        title = QLabel("HridaySangeet: Context & Cultural Layer")
        title.setStyleSheet("font-size: 15px; font-weight: bold; color: #2C3E50;")
        layout.addWidget(title)

        subtitle = QLabel("8-State Mood • 6-Zone Pan-Indian Hierarchy • Time Context")
        subtitle.setStyleSheet("font-size: 11px; color: #7F8C8D; margin-bottom: 8px;")
        layout.addWidget(subtitle)

        form = QFormLayout()

        # 8-State Mood Taxonomy (Table 3.3)
        self.mood_combo = QComboBox()
        self.mood_combo.addItems([
            "Happy / Joyful",
            "Sad / Low",
            "Angry / Irritated",
            "Anxious / Worried",
            "Excited / Enthusiastic",
            "Calm / Relaxed",
            "Bored / Dull",
            "Confused"
        ])
        form.addRow(QLabel("Mood State (8):"), self.mood_combo)

        # 6-Zone Pan-Indian Cultural Hierarchy (Table 3.3)
        self.zone_combo = QComboBox()
        self.zone_combo.addItems([
            "North",
            "West",
            "South",
            "East",
            "NorthEast",
            "Central"
        ])
        form.addRow(QLabel("Cultural Zone (6):"), self.zone_combo)

        # Time Context (Section 3.3.1 & 3.6)
        self.time_combo = QComboBox()
        periods = [
            "Morning (Pratah — 05:00 to 12:00)",
            "Afternoon (Madhyahna — 12:00 to 17:00)",
            "Evening (Sandhya — 17:00 to 21:00)",
            "Night (Ratri — 21:00 to 05:00)"
        ]
        self.time_combo.addItems(periods)
        self.time_combo.setCurrentText(self.get_default_time_period())
        form.addRow(QLabel("Time Context:"), self.time_combo)

        # Optional Binaural Component (Table 3.4)
        self.binaural_check = QCheckBox("Enable Binaural Beat Modulation (Stereo Headphones)")
        self.binaural_check.setChecked(True)
        form.addRow(QLabel("Audio Option:"), self.binaural_check)

        layout.addLayout(form)

        start_btn = QPushButton("Launch Real-Time Pipeline")
        start_btn.setStyleSheet("""
            QPushButton {
                background-color: #27AE60; color: white; font-weight: bold;
                font-size: 13px; padding: 10px; border-radius: 5px; margin-top: 10px;
            }
            QPushButton:hover { background-color: #219653; }
        """)
        start_btn.clicked.connect(self.accept_config)
        layout.addWidget(start_btn)

        self.setLayout(layout)

    def accept_config(self):
        self.user_config = {
            "mood": self.mood_combo.currentText(),
            "zone": self.zone_combo.currentText(),
            "time_period": self.time_combo.currentText(),
            "binaural": self.binaural_check.isChecked()
        }
        self.accept()