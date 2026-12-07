import cv2
import numpy as np
import mediapipe as mp
from scipy.signal import butter, filtfilt, find_peaks, welch

class BiometricTracker:
    def __init__(self, buffer_size=150, fps=30):
        self.buffer_size = buffer_size
        self.fps = fps
        self.rgb_buffer = []
        self.bpm_history = []
        self.displayed_bpm = 72.0
        
        # MediaPipe Face Mesh Setup
        self.mp_face_mesh = mp.solutions.face_mesh
        self.face_mesh = self.mp_face_mesh.FaceMesh(
            max_num_faces=1,
            refine_landmarks=False,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )
        self.forehead_indices = [10, 67, 109, 297, 338, 9]

    def get_forehead_roi(self, frame):
        h, w, _ = frame.shape
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.face_mesh.process(rgb_frame)

        if not results.multi_face_landmarks:
            return None, None, None

        face_landmarks = results.multi_face_landmarks[0]
        points = []
        for idx in self.forehead_indices:
            lm = face_landmarks.landmark[idx]
            points.append((int(lm.x * w), int(lm.y * h)))

        points = np.array(points, dtype=np.int32)
        x, y, bw, bh = cv2.boundingRect(points)
        x, y = max(0, x), max(0, y)
        roi = frame[y:y+bh, x:x+bw]

        if roi.size == 0:
            return None, None, None

        # Enhance contrast under dim lighting using CLAHE on lightness channel
        lab = cv2.cvtColor(roi, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(4, 4))
        cl = clahe.apply(l)
        enhanced_lab = cv2.merge((cl, a, b))
        enhanced_roi = cv2.cvtColor(enhanced_lab, cv2.COLOR_LAB2BGR)

        mean_bgr = cv2.mean(enhanced_roi)[:3]
        mean_rgb = [mean_bgr[2], mean_bgr[1], mean_bgr[0]]
        return enhanced_roi, (x, y, bw, bh), mean_rgb

    def pos_algorithm(self, C):
        mean_C = np.mean(C, axis=0)
        mean_C[mean_C == 0] = 1e-6
        Cn = C / mean_C

        S1 = Cn[:, 1] - Cn[:, 2]
        S2 = Cn[:, 1] + Cn[:, 2] - 2 * Cn[:, 0]

        std_S1 = np.std(S1)
        std_S2 = np.std(S2)
        alpha = std_S1 / std_S2 if std_S2 != 0 else 0

        return S1 + alpha * S2

    def butter_bandpass_filter(self, signal, lowcut=0.8, highcut=2.0, fs=30, order=2):
        nyq = 0.5 * fs
        low = lowcut / nyq
        high = highcut / nyq
        b, a = butter(order, [low, high], btype='band')
        return filtfilt(b, a, signal)

    def process_frame(self, frame):
        roi, bbox, mean_rgb = self.get_forehead_roi(frame)
        bpm = None
        pulse_wave = None

        if mean_rgb is not None:
            self.rgb_buffer.append(mean_rgb)
            if len(self.rgb_buffer) > self.buffer_size:
                self.rgb_buffer.pop(0)

            if len(self.rgb_buffer) >= self.buffer_size:
                C = np.array(self.rgb_buffer)
                
                # 1. POS Signal Extraction
                raw_bvp = self.pos_algorithm(C)
                
                # 2. Bandpass Filter (0.8 Hz to 2.0 Hz => 48 to 120 BPM)
                filtered_bvp = self.butter_bandpass_filter(raw_bvp, fs=self.fps)
                
                # 3. Waveform Smoothing & Normalization
                smoothed_bvp = np.convolve(filtered_bvp, np.ones(5)/5, mode='same')
                mean_val = np.mean(smoothed_bvp)
                std_val = np.std(smoothed_bvp)
                normalized_wave = (smoothed_bvp - mean_val) / std_val if std_val != 0 else smoothed_bvp
                pulse_wave = float(normalized_wave[-1])

                # 4. Low-Light Resistant Estimation
                # Try Peak Detection with Strict Prominence Thresholding
                peaks, properties = find_peaks(normalized_wave, distance=14, height=0.3, prominence=0.4)
                
                instant_bpm = None
                if len(peaks) >= 2:
                    peak_diffs = np.diff(peaks)
                    avg_frames = np.mean(peak_diffs)
                    if avg_frames > 0:
                        instant_bpm = (self.fps / avg_frames) * 60.0

                # If Peak Detection fails due to low-light noise, fall back to Power Spectral Density (Welch FFT)
                if instant_bpm is None or not (55.0 <= instant_bpm <= 100.0):
                    freqs, psd = welch(normalized_wave, fs=self.fps, nperseg=len(normalized_wave))
                    valid_mask = (freqs >= 0.8) & (freqs <= 2.0)
                    valid_freqs = freqs[valid_mask]
                    valid_psd = psd[valid_mask]
                    if len(valid_psd) > 0:
                        peak_freq = valid_freqs[np.argmax(valid_psd)]
                        instant_bpm = peak_freq * 60.0

                # 5. Apply Outlier Rejection & Smooth Filtering
                if instant_bpm and 55.0 <= instant_bpm <= 100.0:
                    self.bpm_history.append(instant_bpm)
                    if len(self.bpm_history) > 30:
                        self.bpm_history.pop(0)
                    
                    target_bpm = np.median(self.bpm_history)

                    # Smooth transition step
                    diff = target_bpm - self.displayed_bpm
                    step = np.clip(diff, -0.1, 0.1)
                    self.displayed_bpm += step

                bpm = round(self.displayed_bpm, 1)

        return frame, bbox, bpm, pulse_wave

    def close(self):
        self.face_mesh.close()