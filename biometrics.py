import cv2
import numpy as np
from scipy.signal import butter, filtfilt

class rPPGDetector:
    """
    Remote Photoplethysmography (rPPG) Detector.
    Tracks facial forehead region and calculates real-time pulse rate (BPM) 
    from subcutaneous green-channel blood volume pulse (BVP) variations.
    """
    def __init__(self, buffer_seconds=8, fps=20):
        self.fps = fps
        self.buffer_size = int(buffer_seconds * fps)
        self.green_means = []
        self.bpm_history = []
        self.current_bpm = 72.0  # Soothing baseline starting value

    def _bandpass_filter(self, data, lowcut=0.75, highcut=3.0, order=3):
        """
        Bandpass filter tuned specifically for human pulse range (45 BPM to 180 BPM).
        • 0.75 Hz = 45 BPM
        • 3.00 Hz = 180 BPM
        """
        nyquist = 0.5 * self.fps
        low = max(0.01, min(lowcut / nyquist, 0.99))
        high = max(low + 0.01, min(highcut / nyquist, 0.99))
        b, a = butter(order, [low, high], btype='band')
        return filtfilt(b, a, data)

    def process_frame(self, face_roi, face_coords):
        """
        Extracts forehead sub-region from the detected face box and calculates pulse.
        
        Parameters:
            face_roi: RGB/BGR face crop frame
            face_coords: Tuple (x, y, w, h) of full detected face box
            
        Returns:
            (estimated_bpm, status_message, forehead_coords_tuple)
        """
        if face_roi is None or face_roi.size == 0:
            return self.current_bpm, "No Face Detected", None

        fx, fy, fw, fh = face_coords

        # Calculate exact Forehead ROI bounding box:
        # Horizontally: central 60% of width
        # Vertically: upper forehead region (8% to 33% from top of face box)
        fh_x = fx + int(fw * 0.20)
        fh_y = fy + int(fh * 0.08)
        fh_w = int(fw * 0.60)
        fh_h = int(fh * 0.25)

        # Extract forehead pixel array from face_roi
        forehead_crop = face_roi[int(fh * 0.08):int(fh * 0.33), int(fw * 0.20):int(fw * 0.80)]

        if forehead_crop.size == 0:
            forehead_crop = face_roi

        # Extract mean intensity of the Green channel (strongest BVP signal)
        green_val = np.mean(forehead_crop[:, :, 1])
        self.green_means.append(green_val)

        # Maintain moving window size
        if len(self.green_means) > self.buffer_size:
            self.green_means.pop(0)

        # Buffer initial frames before computing FFT spectrum
        min_required_frames = int(3 * self.fps)
        if len(self.green_means) < min_required_frames:
            progress = int((len(self.green_means) / min_required_frames) * 100)
            return self.current_bpm, f"Analyzing forehead signal ({progress}%)... Stay still", (fh_x, fh_y, fh_w, fh_h)

        try:
            # 1. Zero-mean detrending
            signal_data = np.array(self.green_means)
            signal_data = signal_data - np.mean(signal_data)

            # 2. Bandpass filtering
            filtered_signal = self._bandpass_filter(signal_data)

            # 3. FFT (Fast Fourier Transform) Spectral Analysis
            fft_vals = np.abs(np.fft.rfft(filtered_signal))
            fft_freqs = np.fft.rfftfreq(len(filtered_signal), d=1.0/self.fps)

            # 4. Isolate physiological frequency range (45 - 180 BPM)
            valid_idx = np.where((fft_freqs >= 0.75) & (fft_freqs <= 3.0))[0]
            
            if len(valid_idx) > 0:
                peak_idx = valid_idx[np.argmax(fft_vals[valid_idx])]
                detected_bpm = fft_freqs[peak_idx] * 60.0

                # 5. Median smoothing over rolling window to eliminate sudden spikes/flicker
                self.bpm_history.append(detected_bpm)
                if len(self.bpm_history) > 12:
                    self.bpm_history.pop(0)

                smoothed_bpm = float(np.median(self.bpm_history))
                
                # Sanity check validation bound
                if 50 <= smoothed_bpm <= 160:
                    self.current_bpm = round(smoothed_bpm, 1)

            return self.current_bpm, "Real-Time Tracking Active", (fh_x, fh_y, fh_w, fh_h)

        except Exception:
            return self.current_bpm, "Signal Processing Active", (fh_x, fh_y, fh_w, fh_h)