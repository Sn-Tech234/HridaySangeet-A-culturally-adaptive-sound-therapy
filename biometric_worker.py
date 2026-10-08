import time
import cv2
import numpy as np
import mediapipe as mp
from scipy.signal import butter, filtfilt, detrend, find_peaks
from PyQt5.QtCore import QThread, pyqtSignal
from PyQt5.QtGui import QImage
import pygame

from audio_engine import PrecisionAudioEngine

def butter_bandpass_filter(data, lowcut=0.83, highcut=2.17, fs=30.0, order=3):
    nyq = 0.5 * fs
    b, a = butter(order, [lowcut / nyq, highcut / nyq], btype='band')
    return filtfilt(b, a, data)

def pos_rppg_calibrated(rgb_signals, fps=30.0):
    C = np.array(rgb_signals).T
    if C.shape[1] < int(fps * 3):
        return np.zeros(C.shape[1])
    
    mean_C = np.mean(C, axis=1, keepdims=True)
    mean_C[mean_C == 0] = 1.0
    Cn = C / mean_C
    
    S1 = Cn[1] - Cn[2]
    S2 = Cn[1] + Cn[2] - 2 * Cn[0]
    
    std_s2 = np.std(S2)
    alpha = np.std(S1) / std_s2 if std_s2 != 0 else 0
    H = S1 + alpha * S2
    
    return detrend(H)

def compute_calibrated_bpm(filtered_bvp, fps=30.0):
    if len(filtered_bvp) < int(fps * 4):
        return None

    fft_vals = np.abs(np.fft.rfft(filtered_bvp))
    fft_freqs = np.fft.rfftfreq(len(filtered_bvp), 1.0 / fps)
    
    valid_mask = (fft_freqs >= 0.83) & (fft_freqs <= 2.17)
    if not np.any(valid_mask):
        return None

    fft_bpm = fft_freqs[valid_mask][np.argmax(fft_vals[valid_mask])] * 60.0

    min_dist = int(fps * 0.45)
    peaks, _ = find_peaks(filtered_bvp, distance=min_dist, prominence=0.20 * np.std(filtered_bvp))
    
    if len(peaks) > 1:
        intervals = np.diff(peaks) / fps
        time_bpm = 60.0 / np.mean(intervals)
        
        if abs(fft_bpm - time_bpm) < 12.0:
            return 0.7 * fft_bpm + 0.3 * time_bpm

    return fft_bpm

class BiometricWorker(QThread):
    data_updated = pyqtSignal(QImage, float, object, str, str, float, float)

    def __init__(self, region, mental_state, fps=30):
        super().__init__()
        self.fps = fps
        self.buffer_size = fps * 8
        self.is_running = True
        self.audio_engine = PrecisionAudioEngine(region, mental_state)

    def run(self):
        cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        if not cap.isOpened():
            cap = cv2.VideoCapture(0)

        mp_face_mesh = mp.solutions.face_mesh
        face_mesh = mp_face_mesh.FaceMesh(
            max_num_faces=1, refine_landmarks=False,
            min_detection_confidence=0.5, min_tracking_confidence=0.5
        )

        FOREHEAD_LANDMARKS = [10, 67, 297, 338]
        rgb_buffer, bpm_history = [], []

        while self.is_running:
            ret, frame = cap.read()
            if not ret:
                time.sleep(0.03)
                continue

            frame = cv2.flip(frame, 1)
            h, w, _ = frame.shape
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = face_mesh.process(rgb_frame)

            raw_bvp = 0.0
            calculated_bpm = None

            if results.multi_face_landmarks:
                landmarks = results.multi_face_landmarks[0].landmark
                fh_points = np.array([(int(landmarks[i].x * w), int(landmarks[i].y * h)) for i in FOREHEAD_LANDMARKS], np.int32)

                x_min, x_max = max(0, np.min(fh_points[:, 0])), min(w, np.max(fh_points[:, 0]))
                y_min, y_max = max(0, np.min(fh_points[:, 1])), min(h, np.max(fh_points[:, 1]))

                cv2.polylines(frame, [fh_points], True, (0, 255, 0), 1)

                roi = rgb_frame[y_min:y_max, x_min:x_max]
                if roi.size > 0:
                    rgb_buffer.append([np.mean(roi[:, :, 0]), np.mean(roi[:, :, 1]), np.mean(roi[:, :, 2])])
                    if len(rgb_buffer) > self.buffer_size:
                        rgb_buffer.pop(0)

                    if len(rgb_buffer) >= self.fps * 4:
                        pos_signal = pos_rppg_calibrated(rgb_buffer, fps=self.fps)
                        filtered_bvp = butter_bandpass_filter(pos_signal, fs=self.fps)
                        raw_bvp = float(filtered_bvp[-1])

                        instant_bpm = compute_calibrated_bpm(filtered_bvp, fps=self.fps)
                        if instant_bpm is not None:
                            bpm_history.append(instant_bpm)
                            if len(bpm_history) > 8:
                                bpm_history.pop(0)
                            
                            calculated_bpm = float(np.median(bpm_history))

            raga, desc, base_f, beat_f = self.audio_engine.update_biofeedback(calculated_bpm)

            bytes_per_line = 3 * w
            q_img = QImage(frame.data, w, h, bytes_per_line, QImage.Format_RGB888).rgbSwapped()
            self.data_updated.emit(q_img, raw_bvp, calculated_bpm, raga, desc, base_f, beat_f)
            time.sleep(1.0 / self.fps)

        pygame.mixer.quit()
        cap.release()

    def stop(self):
        self.is_running = False
        self.wait()