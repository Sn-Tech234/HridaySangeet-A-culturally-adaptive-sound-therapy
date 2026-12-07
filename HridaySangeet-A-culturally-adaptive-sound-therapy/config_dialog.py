import datetime
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QLabel, QComboBox, QPushButton, QFormLayout, QCheckBox
)

class StartupConfigDialog(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("HridaySangeet — Cultural & Prahar Configuration")
        self.setFixedSize(540, 410)
        self.setStyleSheet("""
            QDialog { background-color: #121417; color: #E0E6ED; font-family: 'Segoe UI', Arial; }
            QLabel { color: #E0E6ED; font-size: 13px; }
            QComboBox {
                background-color: #1E2229; color: #39FF14; border: 1px solid #343A46;
                padding: 6px; border-radius: 4px; font-weight: bold;
            }
            QCheckBox { color: #E0E6ED; font-size: 13px; }
        """)
        self.user_config = {}
        self.init_ui()

    def get_default_time_period(self):
        hour = datetime.datetime.now().hour
        if 5 <= hour < 12:
            return "Morning (Pratah Prahar)"
        elif 12 <= hour < 17:
            return "Afternoon (Madhyahna Prahar)"
        elif 17 <= hour < 21:
            return "Evening (Sandhya Prahar)"
        else:
            return "Night (Ratri Prahar)"

    def init_ui(self):
        layout = QVBoxLayout()
        layout.setSpacing(14)

        title = QLabel("HRIDAYSANGEET")
        title.setStyleSheet("font-size: 22px; font-weight: bold; color: #39FF14; letter-spacing: 2px;")
        layout.addWidget(title)

        subtitle = QLabel("Closed-Loop rPPG Biometric & Pan-Indian Raga Sound Therapy System")
        subtitle.setStyleSheet("font-size: 12px; color: #8B949E; margin-bottom: 6px;")
        layout.addWidget(subtitle)

        form = QFormLayout()
        form.setSpacing(12)

        self.zone_combo = QComboBox()
        self.zone_combo.addItems([
            "Maharashtra (Warkari Abhang & Natya Sangeet)",
            "Uttar Pradesh (Hindustani Classical & Banaras Gharana)",
            "Tamil Nadu & Kerala (Carnatic Classical & Temple Melodies)",
            "Punjab (Sufi Kalaam & Folk Dhols)",
            "West Bengal (Baul Drone & Rabindra Sangeet)",
            "Rajasthan (Manganiyar Folk & Desert Sarangi)",
            "Assam (Bihu Folk & Bamboo Flute Harmony)",
            "Karnataka & Andhra (Carnatic Veena & Classical Ragas)",
            "Gujarat (Garba Dandiya & Sugam Sangeet)"
        ])
        form.addRow(QLabel("Regional Tradition:"), self.zone_combo)

        self.time_combo = QComboBox()
        self.time_combo.addItems([
            "Morning (Pratah Prahar)",
            "Afternoon (Madhyahna Prahar)",
            "Evening (Sandhya Prahar)",
            "Night (Ratri Prahar)"
        ])
        self.time_combo.setCurrentText(self.get_default_time_period())
        form.addRow(QLabel("Time-of-Day (Prahar):"), self.time_combo)

        self.mood_combo = QComboBox()
        self.mood_combo.addItems([
            "Calm / Relaxed (Shanta)",
            "Happy / Joyful (Utsaha)",
            "Focused / Meditative (Dhyana)",
            "Anxious / Stressed (Chinta)",
            "Sad / Melancholic (Karuna)",
            "Energetic / Active (Tejas)"
        ])
        form.addRow(QLabel("Initial Mental State:"), self.mood_combo)

        self.binaural_check = QCheckBox("Enable Stereo Binaural Entrainment (Headphones Recommended)")
        self.binaural_check.setChecked(True)
        form.addRow(QLabel("Spatial Audio DSP:"), self.binaural_check)

        layout.addLayout(form)

        start_btn = QPushButton("INITIALIZE LIVE BIOMETRIC & RAGA ENGINE")
        start_btn.setStyleSheet("""
            QPushButton {
                background-color: #39FF14; color: #0D1117; font-weight: bold;
                font-size: 13px; padding: 12px; border-radius: 6px; margin-top: 10px;
            }
            QPushButton:hover { background-color: #32E010; }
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