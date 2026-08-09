
import cv2
import numpy as np
from scipy.signal import butter, filtfilt

class BiometricTracker:
    def __init__(self, buffer_size=300, fps=30):
        self.buffer_size = buffer_size  # Needs ~300 frames (~10 seconds at 30 FPS) for reliable FFT
        self.fps = fps
        self.green_buffer = []
        self.face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')

    def process_frame(self, frame):
        if frame is None:
            return 0, frame

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = self.face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(100, 100))

        annotated_frame = frame.copy()
        green_val = 0

        for (x, y, w, h) in faces:
            # Draw Face Box (Blue)
            cv2.rectangle(annotated_frame, (x, y), (x + w, y + h), (255, 0, 0), 2)

            # Define Forehead ROI (Green)
            fx = x + int(w * 0.35)
            fy = y + int(h * 0.05)
            fw = int(w * 0.30)
            fh = int(h * 0.17)

            cv2.rectangle(annotated_frame, (fx, fy), (fx + fw, fy + fh), (0, 255, 0), 2)

            # Crop Forehead and extract mean Green channel intensity
            forehead_roi = frame[fy:fy+fh, fx:fx+fw]
            if forehead_roi.size > 0:
                green_val = np.mean(forehead_roi[:, :, 1]) # Green Channel
                self.green_buffer.append(green_val)
                if len(self.green_buffer) > self.buffer_size:
                    self.green_buffer.pop(0)

        return green_val, annotated_frame

    def calculate_bpm(self):
        # We need at least 100-150 frames buffered before FFT can calculate a valid pulse rate
        if len(self.green_buffer) < 100:
            return 0.0

        # 1. Detrend signal (remove lighting shifts)
        signal = np.array(self.green_buffer)
        signal = signal - np.mean(signal)

        # 2. 2nd-Order Butterworth Bandpass Filter (0.75 Hz to 3.0 Hz -> 45 to 180 BPM)
        nyquist = 0.5 * self.fps
        low = 0.75 / nyquist
        high = 3.0 / nyquist
        b, a = butter(2, [low, high], btype='band')
        
        try:
            filtered_signal = filtfilt(b, a, signal)
            
            # 3. Fast Fourier Transform (FFT)
            fft_vals = np.abs(np.fft.rfft(filtered_signal))
            fft_freqs = np.fft.rfftfreq(len(filtered_signal), 1.0 / self.fps)

            # Restrict FFT lookup strictly between 0.75 Hz and 3.0 Hz
            valid_idx = np.where((fft_freqs >= 0.75) & (fft_freqs <= 3.0))
            valid_freqs = fft_freqs[valid_idx]
            valid_fft = fft_vals[valid_idx]

            if len(valid_fft) > 0:
                peak_freq = valid_freqs[np.argmax(valid_fft)]
                bpm = peak_freq * 60.0
                return round(bpm, 1)
        except Exception as e:
            return 0.0

        return 0.0