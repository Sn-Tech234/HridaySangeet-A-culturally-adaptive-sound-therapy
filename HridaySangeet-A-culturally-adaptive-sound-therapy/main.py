import sys
from collections import deque
import cv2
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QLabel, QVBoxLayout, QHBoxLayout,
    QPushButton, QDialog, QGroupBox, QProgressBar, QComboBox
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QImage, QPixmap, QPainter, QPen, QColor

from config_dialog import StartupConfigDialog
from biometric_worker import BiometricWorker
from audio_engine import AudioEngine


class PulseWaveformWidget(QWidget):
    """Real-time oscilloscope rendering the extracted rPPG blood volume pulse."""
    def __init__(self):
        super().__init__()
        self.setMinimumHeight(90)
        self.samples = deque([0.0] * 120, maxlen=120)
        self.setStyleSheet("background-color: #0D1117; border: 1px solid #30363D; border-radius: 6px;")

    def add_sample(self, val):
        self.samples.append(val)
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        w = self.width()
        h = self.height()
        mid_y = h / 2.0

        # Grid line
        painter.setPen(QPen(QColor("#21262D"), 1, Qt.DashLine))
        painter.drawLine(0, int(mid_y), w, int(mid_y))

        # Pulse waveform in neon green
        painter.setPen(QPen(QColor("#39FF14"), 2))
        pts = list(self.samples)
        step_x = w / max(1, len(pts) - 1)
        for i in range(len(pts) - 1):
            x1 = i * step_x
            y1 = mid_y - (pts[i] * (h * 0.40))
            x2 = (i + 1) * step_x
            y2 = mid_y - (pts[i + 1] * (h * 0.40))
            painter.drawLine(int(x1), int(y1), int(x2), int(y2))


class HridaySangeetWindow(QMainWindow):
    def __init__(self, user_config):
        super().__init__()
        self.user_config = user_config
        self.setWindowTitle("HridaySangeet — Biometric & Pan-Indian Raga Therapy Command Center")
        self.setGeometry(40, 40, 1280, 740)

        self.audio_engine = AudioEngine()
        self.biometric_worker = BiometricWorker(self.user_config)
        self.biometric_worker.data_ready.connect(self.update_dashboard)

        self.init_ui()
        self.biometric_worker.start()

    def init_ui(self):
        central_widget = QWidget()
        main_layout = QHBoxLayout(central_widget)
        main_layout.setSpacing(16)

        # ================= LEFT PANEL: VISION & BIOMETRICS =================
        sensing_box = QGroupBox("LIVE rPPG OPTICAL SENSING & PULSE WAVEFORM")
        sensing_layout = QVBoxLayout(sensing_box)

        self.video_label = QLabel("Initializing Camera...")
        self.video_label.setAlignment(Qt.AlignCenter)
        self.video_label.setStyleSheet("background-color: #0D1117; color: #39FF14; border-radius: 6px;")
        self.video_label.setFixedSize(640, 460)
        sensing_layout.addWidget(self.video_label)

        self.waveform_widget = PulseWaveformWidget()
        sensing_layout.addWidget(self.waveform_widget)

        self.status_label = QLabel("Status: Initializing...")
        self.status_label.setStyleSheet("font-size: 13px; font-weight: bold; color: #39FF14;")
        sensing_layout.addWidget(self.status_label)

        self.buffer_bar = QProgressBar()
        self.buffer_bar.setRange(0, 100)
        self.buffer_bar.setFormat("CHROM Signal Window Buffer: %p%")
        sensing_layout.addWidget(self.buffer_bar)

        main_layout.addWidget(sensing_box)

        # ================= RIGHT PANEL: RAGA THERAPY & CLINICAL METRICS =================
        context_box = QGroupBox("CULTURAL RAGA ENGINE & CLINICAL MONITORING")
        context_layout = QVBoxLayout(context_box)
        context_layout.setSpacing(12)

        # Big BPM Readout Card
        self.bpm_label = QLabel("72.0 BPM")
        self.bpm_label.setAlignment(Qt.AlignCenter)
        self.bpm_label.setStyleSheet(
            "font-size: 32px; font-weight: bold; color: #39FF14; background-color: #161B22; "
            "border: 1px solid #30363D; border-radius: 8px; padding: 12px;"
        )
        context_layout.addWidget(self.bpm_label)

        # Clinical Threshold Status Banner
        self.threshold_alert_label = QLabel("CLINICAL STATUS: Normal Resting Range (60–100 BPM)")
        self.threshold_alert_label.setAlignment(Qt.AlignCenter)
        self.threshold_alert_label.setStyleSheet(
            "font-size: 12px; font-weight: bold; background-color: #132A1C; color: #39FF14; "
            "padding: 8px; border-radius: 5px; border: 1px solid #238636;"
        )
        context_layout.addWidget(self.threshold_alert_label)

        # Interactive Regional Switcher
        zone_row = QHBoxLayout()
        zone_row.addWidget(QLabel("Regional Tradition:"))
        self.live_zone_combo = QComboBox()
        self.live_zone_combo.addItems([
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
        self.live_zone_combo.setCurrentText(self.user_config["zone"])
        self.live_zone_combo.currentTextChanged.connect(self.biometric_worker.set_live_zone)
        zone_row.addWidget(self.live_zone_combo)
        context_layout.addLayout(zone_row)

        # Interactive Mood Switcher
        mood_row = QHBoxLayout()
        mood_row.addWidget(QLabel("Mental State Override:"))
        self.live_mood_combo = QComboBox()
        self.live_mood_combo.addItems([
            "Calm / Relaxed (Shanta)",
            "Happy / Joyful (Utsaha)",
            "Focused / Meditative (Dhyana)",
            "Anxious / Stressed (Chinta)",
            "Sad / Melancholic (Karuna)",
            "Energetic / Active (Tejas)"
        ])
        self.live_mood_combo.setCurrentText(self.user_config["mood"])
        self.live_mood_combo.currentTextChanged.connect(self.biometric_worker.set_live_mood)
        mood_row.addWidget(self.live_mood_combo)
        context_layout.addLayout(mood_row)

        self.expr_label = QLabel("Detected Facial Expression: Neutral / Balanced")
        self.expr_label.setStyleSheet("font-size: 13px; color: #58A6FF; font-weight: bold;")
        context_layout.addWidget(self.expr_label)

        self.time_label = QLabel(f"Active Prahar: {self.user_config['time_period']}")
        self.time_label.setStyleSheet("font-size: 12px; color: #8B949E;")
        context_layout.addWidget(self.time_label)

        # DSP & Raga Mapping Output Box
        self.params_label = QLabel("Loading Raga Synthesis Parameters...")
        self.params_label.setWordWrap(True)
        self.params_label.setStyleSheet(
            "font-size: 13px; background-color: #161B22; padding: 14px; border-radius: 6px; "
            "color: #E0E6ED; border: 1px solid #30363D; line-height: 1.4;"
        )
        context_layout.addWidget(self.params_label)

        safety_note = QLabel(
            "Clinical Guardrails: Rest <60 BPM (Bradycardia) | 60–100 BPM (Normal) | >100 BPM (Tachycardia) | >120–140 BPM requires medical evaluation."
        )
        safety_note.setWordWrap(True)
        safety_note.setStyleSheet("font-size: 11px; color: #8B949E;")
        context_layout.addWidget(safety_note)

        context_layout.addStretch()

        self.stop_btn = QPushButton("STOP SESSION & EXIT")
        self.stop_btn.setStyleSheet("""
            QPushButton {
                background-color: #DA3633; color: white; font-weight: bold;
                font-size: 13px; padding: 12px; border-radius: 6px;
            }
            QPushButton:hover { background-color: #B62324; }
        """)
        self.stop_btn.clicked.connect(self.stop_and_exit)
        context_layout.addWidget(self.stop_btn)

        main_layout.addWidget(context_box)

        self.setCentralWidget(central_widget)
        self.setStyleSheet("""
            QMainWindow, QWidget { background-color: #0D1117; color: #E0E6ED; font-family: 'Segoe UI', Arial; }
            QGroupBox {
                font-weight: bold; font-size: 13px; color: #58A6FF;
                border: 1px solid #30363D; border-radius: 8px; margin-top: 10px; padding-top: 12px;
            }
            QGroupBox::title { subcontrol-origin: margin; left: 12px; padding: 0 5px; }
            QComboBox {
                background-color: #161B22; color: #39FF14; border: 1px solid #30363D;
                padding: 5px; border-radius: 4px; font-weight: bold;
            }
            QProgressBar {
                background-color: #161B22; border: 1px solid #30363D; border-radius: 4px;
                text-align: center; color: #E0E6ED; font-weight: bold;
            }
            QProgressBar::chunk { background-color: #39FF14; }
        """)

    def update_dashboard(self, live_bpm, detected_expr, decision, frame, status, buf_pct, wave_val):
        self.buffer_bar.setValue(buf_pct)
        self.status_label.setText(f"System Status: {status}")
        self.waveform_widget.add_sample(wave_val)

        if live_bpm > 0:
            self.bpm_label.setText(f"{live_bpm:.1f} BPM")
            if live_bpm > 120 or live_bpm < 50:
                self.threshold_alert_label.setText("CRITICAL ALERT: Outside Safe Bounds (>120 or <50 BPM) — Medical Attention Advised")
                self.threshold_alert_label.setStyleSheet("font-size: 12px; font-weight: bold; background-color: #3D1418; color: #FF7B72; padding: 8px; border-radius: 5px; border: 1px solid #F85149;")
            elif live_bpm > 100:
                self.threshold_alert_label.setText("ELEVATED: Resting Heart Rate >100 BPM (Tachycardia Range)")
                self.threshold_alert_label.setStyleSheet("font-size: 12px; font-weight: bold; background-color: #34270B; color: #D29922; padding: 8px; border-radius: 5px; border: 1px solid #BB8009;")
            elif live_bpm < 60:
                self.threshold_alert_label.setText("LOW: Resting Heart Rate <60 BPM (Bradycardia Range)")
                self.threshold_alert_label.setStyleSheet("font-size: 12px; font-weight: bold; background-color: #34270B; color: #D29922; padding: 8px; border-radius: 5px; border: 1px solid #BB8009;")
            else:
                self.threshold_alert_label.setText("CLINICAL STATUS: Normal Resting Range (60–100 BPM)")
                self.threshold_alert_label.setStyleSheet("font-size: 12px; font-weight: bold; background-color: #132A1C; color: #39FF14; padding: 8px; border-radius: 5px; border: 1px solid #238636;")

        self.expr_label.setText(f"Detected Facial Expression: {detected_expr}")
        self.audio_engine.update_parameters(decision)

        self.params_label.setText(
            f"• Prescribed Raga: {decision['raga']}\n"
            f"• Therapeutic Intent: {decision['intent']}\n"
            f"• Drone Root (Sa): {decision['carrier_hz']} Hz | Fifth (Pa): {decision['fifth_hz']} Hz\n"
            f"• Binaural Entrainment: +{decision['binaural_offset']} Hz Stereo Offset\n"
            f"• Adaptive Laya Pulse: {decision['pulse_bpm']} BPM"
        )

        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb_frame.shape
        qt_img = QImage(rgb_frame.data, w, h, ch * w, QImage.Format_RGB888)
        self.video_label.setPixmap(QPixmap.fromImage(qt_img))

    def stop_and_exit(self):
        self.biometric_worker.stop()
        self.audio_engine.stop()
        self.close()

    def closeEvent(self, event):
        self.biometric_worker.stop()
        self.audio_engine.stop()
        event.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    dialog = StartupConfigDialog()
    if dialog.exec_() == QDialog.Accepted:
        win = HridaySangeetWindow(dialog.user_config)
        win.show()
        sys.exit(app.exec_())
    else:
        sys.exit(0)