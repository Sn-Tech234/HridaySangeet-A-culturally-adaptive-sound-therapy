import sys
import cv2
import numpy as np
from PyQt5.QtWidgets import QApplication, QMainWindow, QWidget, QLabel, QHBoxLayout, QVBoxLayout
from PyQt5.QtGui import QImage, QPixmap
from PyQt5.QtCore import QTimer, Qt
import pyqtgraph as pg

from biometrics import BiometricTracker

class HridaySangeetUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("HridaySangeet - Real-time Bio-Adaptive Therapy Monitor")
        self.setGeometry(100, 100, 1100, 600)

        # Biometric Engine Initialization
        self.tracker = BiometricTracker(buffer_size=150, fps=30)
        self.cap = cv2.VideoCapture(0)

        # Layout Setup
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        layout = QHBoxLayout()
        main_widget.setLayout(layout)

        # Left Panel (Camera Feed)
        self.video_label = QLabel("Initializing Camera...")
        self.video_label.setFixedSize(640, 480)
        layout.addWidget(self.video_label)

        # Right Panel (Readout & Plot)
        right_panel = QVBoxLayout()
        self.bpm_label = QLabel("Heart Rate: Calibrating Buffer...")
        self.bpm_label.setStyleSheet("font-size: 22px; font-weight: bold; color: #00FF00; background-color: #111; padding: 10px; border-radius: 5px;")
        right_panel.addWidget(self.bpm_label)

        self.plot_widget = pg.PlotWidget(title="Live Photoplethysmogram (BVP Waveform)")
        self.plot_widget.setBackground('k')
        self.plot_widget.setYRange(-3.0, 3.0)  # Locked visible amplitude range
        self.plot_data_buffer = [0.0] * 120
        self.curve = self.plot_widget.plot(self.plot_data_buffer, pen=pg.mkPen(color=(0, 255, 0), width=2))
        right_panel.addWidget(self.plot_widget)

        layout.addLayout(right_panel)

        # Main Loop Timer (~30 FPS)
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_frame)
        self.timer.start(33)

    def update_frame(self):
        ret, frame = self.cap.read()
        if not ret:
            return

        frame, bbox, bpm, pulse_wave = self.tracker.process_frame(frame)

        if bbox is not None:
            x, y, w, h = bbox
            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)

        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb_frame.shape
        bytes_per_line = ch * w
        q_img = QImage(rgb_frame.data, w, h, bytes_per_line, QImage.Format_RGB888)
        self.video_label.setPixmap(QPixmap.fromImage(q_img))

        if bpm is not None:
            self.bpm_label.setText(f"Heart Rate: {bpm} BPM")
        else:
            pct = int((len(self.tracker.rgb_buffer) / self.tracker.buffer_size) * 100)
            self.bpm_label.setText(f"Calibrating Buffer: {pct}%")

        if pulse_wave is not None:
            self.plot_data_buffer.append(pulse_wave)
            self.plot_data_buffer.pop(0)
            self.curve.setData(self.plot_data_buffer)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Q or event.key() == Qt.Key_Escape:
            self.close()

    def closeEvent(self, event):
        self.cap.release()
        self.tracker.close()
        event.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = HridaySangeetUI()
    window.show()
    sys.exit(app.exec_())