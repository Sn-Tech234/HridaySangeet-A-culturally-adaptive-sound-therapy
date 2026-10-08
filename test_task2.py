import cv2
import numpy as np
import mediapipe as mp
from scipy.signal import butter, filtfilt, periodogram

class BiometricTracker:
    def __init__(self, buffer_size=150, fps=30):
        self.buffer_size = buffer_size
        self.fps = fps
        self.rgb_buffer = []
        self.bpm_history = []  # History buffer for moving median smoothing
        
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

        mean_bgr = cv2.mean(roi)[:3]
        mean_rgb = [mean_bgr[2], mean_bgr[1], mean_bgr[0]]
        return roi, (x, y, bw, bh), mean_rgb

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

    def butter_bandpass_filter(self, signal, lowcut=0.75, highcut=3.0, fs=30, order=2):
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
                
                # 1. POS signal extraction
                raw_bvp = self.pos_algorithm(C)
                
                # 2. Bandpass filtering
                filtered_bvp = self.butter_bandpass_filter(raw_bvp, fs=self.fps)
                pulse_wave = filtered_bvp[-1]

                # 3. High-resolution PSD via Zero-Padding (nfft = 2048)
                nfft = 2048
                freqs, psd = periodogram(filtered_bvp, fs=self.fps, nfft=nfft)
                
                # Filter valid cardiac frequency range (0.75 - 3.0 Hz)
                valid_idx = np.where((freqs >= 0.75) & (freqs <= 3.0))[0]
                
                if len(valid_idx) > 0:
                    peak_idx = valid_idx[np.argmax(psd[valid_idx])]
                    raw_bpm = freqs[peak_idx] * 60.0

                    # 4. Moving Median Filtering over 10 iterations to stabilize jumps
                    self.bpm_history.append(raw_bpm)
                    if len(self.bpm_history) > 10:
                        self.bpm_history.pop(0)

                    smoothed_bpm = float(np.median(self.bpm_history))
                    bpm = round(smoothed_bpm, 1)

        return frame, bbox, bpm, pulse_wave

    def close(self):
        self.face_mesh.close()