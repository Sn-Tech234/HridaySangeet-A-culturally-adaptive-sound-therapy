import sys
import pyqtgraph as pg
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QHBoxLayout, 
                             QVBoxLayout, QLabel, QComboBox, QDialog, QPushButton, QFormLayout)
from PyQt5.QtCore import Qt, QEvent
from PyQt5.QtGui import QPixmap

from audio_engine import THERAPY_MATRIX
from biometric_worker import BiometricWorker

class TherapyConfigDialog(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("HridaySangeet - Therapeutic Setup")
        self.setFixedSize(580, 280)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.region_cb = QComboBox()
        self.region_cb.addItems(list(THERAPY_MATRIX.keys()))

        self.state_cb = QComboBox()
        sample_region = list(THERAPY_MATRIX.keys())[0]
        self.state_cb.addItems(list(THERAPY_MATRIX[sample_region].keys()))

        form.addRow("Cultural Tradition / Region:", self.region_cb)
        form.addRow("Target Mental / Emotional State:", self.state_cb)

        layout.addLayout(form)

        self.start_btn = QPushButton("Initialize Sound Therapy Session")
        self.start_btn.setStyleSheet("background-color: #004d40; color: #ffffff; font-weight: bold; padding: 12px; font-size: 13px;")
        self.start_btn.clicked.connect(self.accept)
        layout.addWidget(self.start_btn)

    def get_selections(self):
        return self.region_cb.currentText(), self.state_cb.currentText()


class BioAdaptiveApp(QMainWindow):
    def __init__(self, region, mental_state):
        super().__init__()
        self.setWindowTitle(f"HridaySangeet - Sound Therapy [{region} | {mental_state}] (Press 'Q' to Exit)")
        self.resize(1050, 580)

        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        layout = QHBoxLayout(main_widget)

        left_layout = QVBoxLayout()
        self.status_banner = QLabel("Initializing Camera & Biofeedback Pipeline... (Press 'Q' to Exit)")
        self.status_banner.setStyleSheet("background-color: #1a237e; color: #ffffff; font-size: 13px; font-weight: bold; padding: 10px;")
        self.status_banner.setAlignment(Qt.AlignCenter)
        left_layout.addWidget(self.status_banner)

        self.video_label = QLabel()
        self.video_label.setFixedSize(480, 360)
        self.video_label.setStyleSheet("background-color: #000;")
        left_layout.addWidget(self.video_label)
        layout.addLayout(left_layout)

        right_layout = QVBoxLayout()
        self.bpm_label = QLabel("Heart Rate: Calibrating (Hold Still)...")
        self.bpm_label.setStyleSheet("background-color: #37474f; color: #fff59d; font-size: 18px; font-weight: bold; padding: 10px;")
        self.bpm_label.setAlignment(Qt.AlignCenter)
        right_layout.addWidget(self.bpm_label)

        self.freq_label = QLabel("Carrier: -- Hz | Entrainment: -- Hz")
        self.freq_label.setStyleSheet("background-color: #212121; color: #ffab40; font-size: 14px; font-weight: bold; padding: 8px;")
        self.freq_label.setAlignment(Qt.AlignCenter)
        right_layout.addWidget(self.freq_label)

        self.plot_widget = pg.PlotWidget(title="Live BVP Pulse Waveform")
        self.plot_widget.setBackground('k')
        self.plot_curve = self.plot_widget.plot(pen=pg.mkPen(color='#00ff00', width=2))
        self.bvp_data = [0.0] * 150
        right_layout.addWidget(self.plot_widget)
        layout.addLayout(right_layout)

        self.worker = BiometricWorker(region, mental_state)
        self.worker.data_updated.connect(self.update_ui)
        
        QApplication.instance().installEventFilter(self)

    def eventFilter(self, obj, event):
        if event.type() == QEvent.KeyPress:
            if event.key() == Qt.Key_Q:
                self.close()
                return True
        return super().eventFilter(obj, event)

    def showEvent(self, event):
        super().showEvent(event)
        if not self.worker.isRunning():
            self.worker.start()

    def update_ui(self, q_img, bvp_val, bpm, raga, desc, base_f, beat_f):
        self.video_label.setPixmap(QPixmap.fromImage(q_img).scaled(480, 360, Qt.KeepAspectRatio))
        
        self.bvp_data.append(bvp_val)
        if len(self.bvp_data) > 150:
            self.bvp_data.pop(0)
        self.plot_curve.setData(self.bvp_data)
        
        if bpm is None:
            self.bpm_label.setText("Heart Rate: Calibrating (Hold Still)...")
            self.bpm_label.setStyleSheet("background-color: #37474f; color: #fff59d; font-size: 18px; font-weight: bold; padding: 10px;")
        else:
            self.bpm_label.setText(f"Heart Rate: {bpm:.1f} BPM")
            self.bpm_label.setStyleSheet("background-color: #004d40; color: #00ffe6; font-size: 18px; font-weight: bold; padding: 10px;")
            
        self.status_banner.setText(f"Raga: {raga} ({desc})")
        self.freq_label.setText(f"Sa Carrier: {base_f:.1f} Hz | Binaural Entrainment: {beat_f:.1f} Hz")

    def closeEvent(self, event):
        self.worker.stop()
        event.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    dialog = TherapyConfigDialog()
    if dialog.exec_() == QDialog.Accepted:
        region, mental_state = dialog.get_selections()
        window = BioAdaptiveApp(region, mental_state)
        window.show()
        sys.exit(app.exec_())
    else:
        sys.exit(0)