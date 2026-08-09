import cv2
import numpy as np
from scipy.signal import butter, filtfilt


class BiometricTracker:

    def __init__(self, buffer_size=300, fps=30):

        self.buffer_size = buffer_size
        self.fps = fps

        # Store green-channel values
        self.green_buffer = []

        # Haar cascade face detector
        self.face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades +
            "haarcascade_frontalface_default.xml"
        )

    def process_frame(self, frame):

        if frame is None:
            return 0.0, frame

        # Convert to grayscale
        gray = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2GRAY
        )

        # Detect face
        faces = self.face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(100, 100)
        )

        annotated_frame = frame.copy()

        green_val = 0.0

        # Process first detected face
        for (x, y, w, h) in faces:

            # -------------------------------
            # Face rectangle
            # -------------------------------

            cv2.rectangle(
                annotated_frame,
                (x, y),
                (x + w, y + h),
                (255, 0, 0),
                2
            )

            # -------------------------------
            # Forehead ROI
            # -------------------------------

            fx = x + int(w * 0.35)
            fy = y + int(h * 0.05)

            fw = int(w * 0.30)
            fh = int(h * 0.17)

            # Keep ROI inside image
            fx = max(0, fx)
            fy = max(0, fy)

            fw = min(
                fw,
                frame.shape[1] - fx
            )

            fh = min(
                fh,
                frame.shape[0] - fy
            )

            # Draw forehead ROI
            cv2.rectangle(
                annotated_frame,
                (fx, fy),
                (fx + fw, fy + fh),
                (0, 255, 0),
                2
            )

            # -------------------------------
            # Extract forehead
            # -------------------------------

            forehead_roi = frame[
                fy:fy + fh,
                fx:fx + fw
            ]

            if forehead_roi.size > 0:

                # Green channel
                green_channel = forehead_roi[:, :, 1]

                # Mean green intensity
                green_val = float(
                    np.mean(green_channel)
                )

                # Add to buffer
                self.green_buffer.append(
                    green_val
                )

                # Keep latest 300 samples
                if len(self.green_buffer) > self.buffer_size:

                    self.green_buffer.pop(0)

            # Only process first face
            break

        return green_val, annotated_frame

    def calculate_bpm(self):

        # Need at least 100 frames
        if len(self.green_buffer) < 100:
            return 0.0

        # Convert to numpy
        signal = np.array(
            self.green_buffer,
            dtype=np.float64
        )

        # Remove DC component
        signal = signal - np.mean(signal)

        # -------------------------------
        # Bandpass filter
        # 0.75 Hz = 45 BPM
        # 3.0 Hz  = 180 BPM
        # -------------------------------

        nyquist = 0.5 * self.fps

        low = 0.75 / nyquist
        high = 3.0 / nyquist

        b, a = butter(
            2,
            [low, high],
            btype="band"
        )

        try:

            # Filter signal
            filtered_signal = filtfilt(
                b,
                a,
                signal
            )

            # -------------------------------
            # FFT
            # -------------------------------

            fft_vals = np.abs(
                np.fft.rfft(
                    filtered_signal
                )
            )

            fft_freqs = np.fft.rfftfreq(
                len(filtered_signal),
                d=1.0 / self.fps
            )

            # Only heart-rate frequencies
            valid_idx = np.where(
                (fft_freqs >= 0.75) &
                (fft_freqs <= 3.0)
            )

            valid_freqs = fft_freqs[
                valid_idx
            ]

            valid_fft = fft_vals[
                valid_idx
            ]

            if len(valid_fft) == 0:
                return 0.0

            # Strongest frequency
            peak_index = np.argmax(
                valid_fft
            )

            peak_freq = valid_freqs[
                peak_index
            ]

            # Hz → BPM
            bpm = peak_freq * 60.0

            return round(
                float(bpm),
                1
            )

        except Exception as e:

            print(
                "BPM calculation error:",
                e
            )

            return 0.0

    def reset(self):

        """
        Clear biometric signal buffer.
        """

        self.green_buffer.clear()