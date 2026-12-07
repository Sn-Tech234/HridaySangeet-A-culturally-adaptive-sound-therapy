import sys
import cv2
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QLabel, QVBoxLayout, QHBoxLayout,
    QPushButton, QDialog, QGroupBox, QProgressBar
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QImage, QPixmap

from config_dialog import StartupConfigDialog
from biometric_worker import BiometricWorker
from audio_engine import AudioEngine


class HridaySangeetWindow(QMainWindow):
    def __init__(self, user_config):
        super().__init__()
        self.user_config = user_config
        self.setWindowTitle(
            "HridaySangeet: A Culturally Adaptive Sound Therapy Framework Using Contactless rPPG"
        )
        self.setGeometry(80, 80, 1180, 660)

        self.audio_engine = AudioEngine()
        self.biometric_worker = BiometricWorker(self.user_config)
        self.biometric_worker.data_ready.connect(self.update_dashboard)

        self.init_ui()
        self.biometric_worker.start()

    def init_ui(self):
        central_widget = QWidget()
        main_layout = QHBoxLayout(central_widget)

        # ================= LEFT: SENSING PANEL (Fig. 3.7) =================
        sensing_box = QGroupBox("Sensing Panel (Vision & Biometric Layer)")
        sensing_box.setStyleSheet("QGroupBox { font-weight: bold; font-size: 14px; color: #1F618D; }")
        sensing_layout = QVBoxLayout(sensing_box)

        self.video_label = QLabel("Initializing Webcam...")
        self.video_label.setAlignment(Qt.AlignCenter)
        self.video_label.setStyleSheet("background-color: #111; color: #0f0; border-radius: 6px;")
        self.video_label.setFixedSize(640, 480)
        sensing_layout.addWidget(self.video_label)

        self.status_label = QLabel("Webcam / Face Status: Starting...")
        self.status_label.setStyleSheet("font-size: 13px; font-weight: bold; color: #27AE60;")
        sensing_layout.addWidget(self.status_label)

        self.buffer_bar = QProgressBar()
        self.buffer_bar.setRange(0, 100)
        self.buffer_bar.setFormat("rPPG Rolling Window Buffer: %p%")
        sensing_layout.addWidget(self.buffer_bar)

        self.bpm_label = QLabel("Smoothed BPM (5-Frame Avg): -- BPM  |  Raw FFT BPM: -- BPM")
        self.bpm_label.setStyleSheet("font-size: 15px; font-weight: bold; color: #C0392B;")
        sensing_layout.addWidget(self.bpm_label)

        main_layout.addWidget(sensing_box)

        # ================= RIGHT: CONTEXT PANEL (Fig. 3.7) ================
        context_box = QGroupBox("Context & DSP Audio Synthesis Panel")
        context_box.setStyleSheet("QGroupBox { font-weight: bold; font-size: 14px; color: #7D3C98; }")
        context_layout = QVBoxLayout(context_box)
        context_layout.setSpacing(10)

        self.mood_label = QLabel(f"Mood Selection (8-State): {self.user_config['mood']}")
        self.mood_label.setStyleSheet("font-size: 13px; color: #2C3E50;")
        context_layout.addWidget(self.mood_label)

        self.zone_label = QLabel(f"Cultural Zone (6-Zone): {self.user_config['zone']}")
        self.zone_label.setStyleSheet("font-size: 13px; color: #2C3E50;")
        context_layout.addWidget(self.zone_label)

        self.time_label = QLabel(f"Time Context: {self.user_config['time_period']}")
        self.time_label.setStyleSheet("font-size: 13px; color: #2C3E50;")
        context_layout.addWidget(self.time_label)

        self.tradition_label = QLabel("Cultural Mapping: Initializing...")
        self.tradition_label.setWordWrap(True)
        self.tradition_label.setStyleSheet("font-size: 13px; font-weight: bold; color: #117864;")
        context_layout.addWidget(self.tradition_label)

        self.params_label = QLabel("Musical Parameters: Calculating...")
        self.params_label.setWordWrap(True)
        self.params_label.setStyleSheet(
            "font-size: 13px; background-color: #EBF5FB; padding: 10px; border-radius: 5px; color: #1B4F72;"
        )
        context_layout.addWidget(self.params_label)

        self.audio_label = QLabel("Audio Output: Real-Time DSP Stream Active (sounddevice)")
        self.audio_label.setStyleSheet("font-size: 13px; font-weight: bold; color: #1E8449;")
        context_layout.addWidget(self.audio_label)

        disclaimer = QLabel(
            "Note: Research prototype only. Not a clinical diagnostic device."
        )
        disclaimer.setWordWrap(True)
        disclaimer.setStyleSheet("font-size: 11px; color: #7F8C8D; font-style: italic;")
        context_layout.addWidget(disclaimer)

        context_layout.addStretch()

        self.stop_btn = QPushButton("Stop Session & Exit")
        self.stop_btn.setStyleSheet("""
            QPushButton {
                background-color: #C0392B; color: white; font-weight: bold;
                font-size: 14px; padding: 10px; border-radius: 5px;
            }
            QPushButton:hover { background-color: #A93226; }
        """)
        self.stop_btn.clicked.connect(self.stop_and_exit)
        context_layout.addWidget(self.stop_btn)

        main_layout.addWidget(context_box)

        self.setCentralWidget(central_widget)
        self.setStyleSheet("background-color: #F8F9F9;")

    def update_dashboard(self, smoothed_bpm, raw_bpm, decision, frame, status, buf_pct):
        self.buffer_bar.setValue(buf_pct)
        self.status_label.setText(f"Webcam / Face Status: {status}")

        if "Warning" in status:
            self.status_label.setStyleSheet("font-size: 13px; font-weight: bold; color: #C0392B;")
            self.bpm_label.setText("Smoothed BPM (5-Frame Avg): -- BPM  |  Raw FFT BPM: -- BPM")
        else:
            self.status_label.setStyleSheet("font-size: 13px; font-weight: bold; color: #27AE60;")
            if smoothed_bpm > 0:
                self.bpm_label.setText(
                    f"Smoothed BPM (5-Frame Avg): {smoothed_bpm:.1f} BPM  |  Raw FFT BPM: {raw_bpm:.1f} BPM"
                )
            else:
                self.bpm_label.setText("Smoothed BPM: Buffering...  |  Raw FFT BPM: Buffering...")

        # Push updated deterministic parameters to local DSP synthesizer
        self.audio_engine.update_parameters(decision)

        self.tradition_label.setText(f"Cultural Tradition: {decision['tradition']}")
        binaural_txt = (
            f"ON (+{decision['binaural_offset']} Hz R-ch)"
            if decision["binaural_enabled"]
            else "OFF (Mono Carrier)"
        )
        self.params_label.setText(
            f"• Carrier Tone: {decision['carrier_hz']} Hz\n"
            f"• Fifth Harmonic (1.5x): {decision['fifth_hz']} Hz\n"
            f"• Octave Harmonic (2.0x): {decision['octave_hz']} Hz\n"
            f"• Binaural Component: {binaural_txt}\n"
            f"• Rhythmic Pulsing Rate: {decision['pulse_bpm']} BPM"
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