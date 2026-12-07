import time
from collections import deque
import cv2
import numpy as np
from scipy.signal import butter, filtfilt, detrend
from PyQt5.QtCore import QThread, pyqtSignal


class BiometricWorker(QThread):
    # Emits: smoothed_bpm, raw_bpm, decision_dict, annotated_frame, status_text, buffer_progress
    data_ready = pyqtSignal(float, float, dict, np.ndarray, str, int)

    def __init__(self, user_config):
        super().__init__()
        self.is_running = True
        self.user_config = user_config

        # Haar cascade face detector (Section 2.3.1 & 3.4.1)
        self.face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        )

        # Rolling RGB trace buffers (5 seconds @ ~30 FPS = 150 samples; updates continuously once >= 90 frames)
        self.fs = 30.0
        self.max_window = 150
        self.min_window = 90
        self.r_buffer = deque(maxlen=self.max_window)
        self.g_buffer = deque(maxlen=self.max_window)
        self.b_buffer = deque(maxlen=self.max_window)
        self.timestamps = deque(maxlen=self.max_window)

        # Five-frame moving-average BPM buffer (Section 2.3.5 & 3.4.2)
        self.bpm_history = deque(maxlen=5)

    def bandpass_filter(self, signal_data, fs):
        # 2nd-order Butterworth band-pass over 0.75 - 2.5 Hz (Table 3.2)
        nyq = 0.5 * fs
        low = 0.75 / nyq
        high = min(2.5 / nyq, 0.99)
        b, a = butter(2, [low, high], btype="band")
        return filtfilt(b, a, signal_data)

    def compute_chrom_bpm(self):
        n = len(self.g_buffer)
        if n < self.min_window:
            return 0.0

        # Estimate actual camera sampling rate from timestamps
        elapsed = self.timestamps[-1] - self.timestamps[0]
        actual_fs = (n - 1) / elapsed if elapsed > 0.5 else self.fs

        r = np.array(self.r_buffer, dtype=np.float64)
        g = np.array(self.g_buffer, dtype=np.float64)
        b = np.array(self.b_buffer, dtype=np.float64)

        # Normalize RGB traces (Step 4 in Section 3.6)
        rn = r / (np.mean(r) + 1e-8)
        gn = g / (np.mean(g) + 1e-8)
        bn = b / (np.mean(b) + 1e-8)

        # Chrominance combinations (Equation 3.1)
        xs = 3.0 * rn - 2.0 * gn
        ys = 1.5 * rn + gn - 1.5 * bn

        # Combine Xs and Ys via standard CHROM projection
        xs_f = self.bandpass_filter(detrend(xs), actual_fs)
        ys_f = self.bandpass_filter(detrend(ys), actual_fs)
        alpha = np.std(xs_f) / (np.std(ys_f) + 1e-8)
        pulse_signal = xs_f - alpha * ys_f

        # Apply Hann window to reduce FFT spectral leakage (Section 2.3.4)
        windowed = pulse_signal * np.hanning(len(pulse_signal))
        fft_mag = np.abs(np.fft.rfft(windowed))
        freqs = np.fft.rfftfreq(len(windowed), d=1.0 / actual_fs)

        # Restrict peak search to cardiac passband (0.75 - 2.5 Hz -> 45 - 150 BPM)
        valid_mask = (freqs >= 0.75) & (freqs <= 2.5)
        if not np.any(valid_mask):
            return 0.0

        valid_freqs = freqs[valid_mask]
        valid_mags = fft_mag[valid_mask]
        f_peak = valid_freqs[np.argmax(valid_mags)]

        # Equation 3.2: BPM = 60 * f_peak
        return float(60.0 * f_peak)

    def build_musical_parameters(self, smoothed_bpm):
        # Deterministic Rule Engine (Section 3.4.3 & 3.4.4, Fig. 3.5)
        zone_profiles = {
            "North": {"tradition": "Hindustani Classical (Yaman / Bhairav)", "base_hz": 130.81, "binaural_hz": 6.0},
            "West": {"tradition": "Warkari Abhang & Rajasthani Folk", "base_hz": 146.83, "binaural_hz": 7.0},
            "South": {"tradition": "Carnatic Classical (Mohanam / Kalyani)", "base_hz": 164.81, "binaural_hz": 6.5},
            "East": {"tradition": "Baul Drone & Rabindra Sangeet", "base_hz": 123.47, "binaural_hz": 5.0},
            "NorthEast": {"tradition": "Bihu & Pentatonic Folk", "base_hz": 174.61, "binaural_hz": 7.5},
            "Central": {"tradition": "Gond & Bundelkhandi Folk", "base_hz": 138.59, "binaural_hz": 6.0},
        }

        mood_modifiers = {
            "Happy / Joyful": {"harm_5th": 0.45, "harm_oct": 0.30, "freq_mult": 1.05},
            "Sad / Low": {"harm_5th": 0.35, "harm_oct": 0.20, "freq_mult": 0.95},
            "Angry / Irritated": {"harm_5th": 0.25, "harm_oct": 0.15, "freq_mult": 0.90},
            "Anxious / Worried": {"harm_5th": 0.30, "harm_oct": 0.15, "freq_mult": 0.92},
            "Excited / Enthusiastic": {"harm_5th": 0.50, "harm_oct": 0.35, "freq_mult": 1.08},
            "Calm / Relaxed": {"harm_5th": 0.40, "harm_oct": 0.25, "freq_mult": 1.00},
            "Bored / Dull": {"harm_5th": 0.45, "harm_oct": 0.30, "freq_mult": 1.04},
            "Confused": {"harm_5th": 0.30, "harm_oct": 0.20, "freq_mult": 0.96},
        }

        time_str = self.user_config["time_period"]
        if "Morning" in time_str:
            time_shift = 1.00
        elif "Afternoon" in time_str:
            time_shift = 1.03
        elif "Evening" in time_str:
            time_shift = 0.98
        else:
            time_shift = 0.94

        z_cfg = zone_profiles[self.user_config["zone"]]
        m_cfg = mood_modifiers[self.user_config["mood"]]

        carrier_hz = round(z_cfg["base_hz"] * m_cfg["freq_mult"] * time_shift, 2)
        pulse_bpm = smoothed_bpm if smoothed_bpm > 0 else 72.0

        return {
            "zone": self.user_config["zone"],
            "tradition": z_cfg["tradition"],
            "mood": self.user_config["mood"],
            "time_period": time_str,
            "carrier_hz": carrier_hz,
            "fifth_hz": round(carrier_hz * 1.5, 2),
            "octave_hz": round(carrier_hz * 2.0, 2),
            "harm_5th": m_cfg["harm_5th"],
            "harm_oct": m_cfg["harm_oct"],
            "binaural_enabled": self.user_config["binaural"],
            "binaural_offset": z_cfg["binaural_hz"],
            "pulse_bpm": round(pulse_bpm, 1),
        }

    def run(self):
        cap = cv2.VideoCapture(0)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        cap.set(cv2.CAP_PROP_FPS, 30)

        frame_counter = 0
        last_raw_bpm = 0.0

        while self.is_running:
            ret, frame = cap.read()
            if not ret:
                continue

            frame = cv2.resize(frame, (640, 480))
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = self.face_cascade.detectMultiScale(
                gray, scaleFactor=1.1, minNeighbors=5, minSize=(90, 90)
            )

            if len(faces) > 0:
                (x, y, fw, fh) = max(faces, key=lambda f: f[2] * f[3])

                # Forehead ROI relative to face geometry (Section 3.4.1)
                rx1 = int(x + fw * 0.28)
                rx2 = int(x + fw * 0.72)
                ry1 = int(y + fh * 0.12)
                ry2 = int(y + fh * 0.28)

                roi = frame[ry1:ry2, rx1:rx2]
                if roi.size > 0:
                    # OpenCV uses BGR ordering -> extract mean R, G, B
                    mean_b = float(np.mean(roi[:, :, 0]))
                    mean_g = float(np.mean(roi[:, :, 1]))
                    mean_r = float(np.mean(roi[:, :, 2]))

                    self.r_buffer.append(mean_r)
                    self.g_buffer.append(mean_g)
                    self.b_buffer.append(mean_b)
                    self.timestamps.append(time.time())

                cv2.rectangle(frame, (x, y), (x + fw, y + fh), (255, 180, 0), 1)
                cv2.rectangle(frame, (rx1, ry1), (rx2, ry2), (0, 255, 0), 2)
                cv2.putText(
                    frame, "Forehead ROI", (rx1, max(15, ry1 - 6)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1
                )

                buf_pct = min(100, int((len(self.g_buffer) / self.min_window) * 100))

                if len(self.g_buffer) >= self.min_window:
                    status = "Tracking Active (CHROM + 5-Frame Smoothing)"
                    # Run FFT every 5 frames (~6 times/sec) so UI stays fast & responsive
                    if frame_counter % 5 == 0:
                        raw_bpm = self.compute_chrom_bpm()
                        if 45.0 <= raw_bpm <= 150.0:
                            last_raw_bpm = raw_bpm
                            self.bpm_history.append(raw_bpm)
                else:
                    status = f"Filling Signal Buffer ({buf_pct}%) — Hold Still"
            else:
                # Section 3.4.1: When no face is found, frame adds no new sample; clear stale buffers on occlusion
                self.r_buffer.clear()
                self.g_buffer.clear()
                self.b_buffer.clear()
                self.timestamps.clear()
                self.bpm_history.clear()
                last_raw_bpm = 0.0
                buf_pct = 0
                status = "Warning: No Face Detected (Occlusion / Out of Frame)"

            smoothed_bpm = float(np.mean(self.bpm_history)) if len(self.bpm_history) > 0 else 0.0
            decision = self.build_musical_parameters(smoothed_bpm)

            self.data_ready.emit(smoothed_bpm, last_raw_bpm, decision, frame, status, buf_pct)
            frame_counter += 1

        cap.release()

    def stop(self):
        self.is_running = False
        self.wait()