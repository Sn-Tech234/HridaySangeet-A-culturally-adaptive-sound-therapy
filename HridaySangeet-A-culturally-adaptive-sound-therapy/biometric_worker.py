import time
from collections import deque
import cv2
import numpy as np
from scipy.signal import butter, filtfilt, detrend
from PyQt5.QtCore import QThread, pyqtSignal


REGIONAL_RAGA_MATRIX = {
    "Maharashtra": {
        "Morning": ("Raga Bhupali / Jog", 164.81, "Grounding & Devotional Calm"),
        "Afternoon": ("Raga Brindavani Sarang", 174.61, "Focus & Mental Clarity"),
        "Evening": ("Raga Yaman", 164.81, "Evening Relaxation & Peace"),
        "Night": ("Raga Darbari Kanada", 146.83, "Deep Sleep & Sedation")
    },
    "Uttar Pradesh": {
        "Morning": ("Raga Todi", 130.81, "Respiratory Soothing & Awakening"),
        "Afternoon": ("Raga Bhimpalasi", 138.59, "Emotional Balance"),
        "Evening": ("Raga Puriya Dhanashree", 130.81, "Anxiety Reduction"),
        "Night": ("Raga Malkauns", 123.47, "Deep Meditative State")
    },
    "Tamil Nadu": {
        "Morning": ("Mayamalavagowla", 146.83, "Core Thermodynamic Balance"),
        "Afternoon": ("Mohanam", 155.56, "Joyful Stability"),
        "Evening": ("Kalyani", 146.83, "Heart Coherence"),
        "Night": ("Shanmukhapriya", 130.81, "Parasympathetic Downshift")
    },
    "Punjab": {
        "Morning": ("Raga Asavari", 174.61, "Reflective Calm"),
        "Afternoon": ("Raga Desh", 185.00, "Uplifting Vigor"),
        "Evening": ("Raga Tilang", 174.61, "Soulful Warmth"),
        "Night": ("Sufi Jogia", 164.81, "Deep Spiritual Release")
    },
    "West Bengal": {
        "Morning": ("Raga Bhairavi", 123.47, "Morning Awakening"),
        "Afternoon": ("Raga Purabi", 130.81, "Contemplative Focus"),
        "Evening": ("Raga Iman Kalyan", 123.47, "Serenity"),
        "Night": ("Raga Chandrakuns", 110.00, "Nighttime Stillness")
    },
    "Rajasthan": {
        "Morning": ("Raga Bilawal", 196.00, "Desert Dawn Clarity"),
        "Afternoon": ("Raga Sarang", 207.65, "Vitality & Warmth"),
        "Evening": ("Raga Maand", 196.00, "Cultural Resonance & Peace"),
        "Night": ("Raga Bageshree", 174.61, "Soothing Rest")
    },
    "Assam": {
        "Morning": ("Raga Ahir Bhairav", 185.00, "Brahmaputra Dawn Calm"),
        "Afternoon": ("Raga Pahadi", 196.00, "Nature Harmony"),
        "Evening": ("Raga Khamaj", 185.00, "Gentle Uplift"),
        "Night": ("Raga Bihag", 164.81, "Tranquil Night")
    },
    "Karnataka": {
        "Morning": ("Hamsadhwani", 146.83, "Auspicious Focus"),
        "Afternoon": ("Hindolam", 155.56, "Stress Relief"),
        "Evening": ("Charukesi", 146.83, "Emotional Compassion"),
        "Night": ("Nilambari", 130.81, "Lullaby & Deep Rest")
    },
    "Gujarat": {
        "Morning": ("Raga Vibhas", 138.59, "Morning Devotion"),
        "Afternoon": ("Raga Pilu", 146.83, "Lightness & Joy"),
        "Evening": ("Raga Kedar", 138.59, "Evening Calm"),
        "Night": ("Raga Jaijaivanti", 130.81, "Restorative Peace")
    }
}


class BiometricWorker(QThread):
    # Emits: live_bpm, detected_expression, decision_dict, annotated_frame, status_text, buffer_progress, latest_wave_val
    data_ready = pyqtSignal(float, str, dict, np.ndarray, str, int, float)

    def __init__(self, user_config):
        super().__init__()
        self.is_running = True
        self.user_config = user_config
        self.current_live_mood = user_config["mood"]
        self.current_live_zone = user_config["zone"]

        self.face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        )
        self.smile_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_smile.xml"
        )

        self.fs = 30.0
        self.max_window = 150
        self.min_window = 60
        self.r_buffer = deque(maxlen=self.max_window)
        self.g_buffer = deque(maxlen=self.max_window)
        self.b_buffer = deque(maxlen=self.max_window)
        self.timestamps = deque(maxlen=self.max_window)

        self.current_bpm = 72.0
        self.latest_pulse_sample = 0.0

    def set_live_mood(self, new_mood):
        self.current_live_mood = new_mood

    def set_live_zone(self, new_zone):
        self.current_live_zone = new_zone

    def bandpass_filter(self, signal_data, fs):
        nyq = 0.5 * fs
        low = 0.75 / nyq
        high = min(2.5 / nyq, 0.99)
        b, a = butter(2, [low, high], btype="band")
        return filtfilt(b, a, signal_data)

    def compute_chrom_bpm(self):
        n = len(self.g_buffer)
        if n < self.min_window:
            return 0.0

        elapsed = self.timestamps[-1] - self.timestamps[0]
        actual_fs = (n - 1) / elapsed if elapsed > 0.5 else self.fs

        r = np.array(self.r_buffer, dtype=np.float64)
        g = np.array(self.g_buffer, dtype=np.float64)
        b = np.array(self.b_buffer, dtype=np.float64)

        rn = r / (np.mean(r) + 1e-8)
        gn = g / (np.mean(g) + 1e-8)
        bn = b / (np.mean(b) + 1e-8)

        xs = 3.0 * rn - 2.0 * gn
        ys = 1.5 * rn + gn - 1.5 * bn

        xs_f = self.bandpass_filter(detrend(xs), actual_fs)
        ys_f = self.bandpass_filter(detrend(ys), actual_fs)
        alpha = np.std(xs_f) / (np.std(ys_f) + 1e-8)
        pulse_signal = xs_f - alpha * ys_f

        # Store normalized latest pulse point for the live UI oscilloscope
        std_val = np.std(pulse_signal)
        if std_val > 1e-6:
            self.latest_pulse_sample = float(np.clip(pulse_signal[-1] / (2.5 * std_val), -1.0, 1.0))

        windowed = pulse_signal * np.hanning(len(pulse_signal))
        fft_mag = np.abs(np.fft.rfft(windowed))
        freqs = np.fft.rfftfreq(len(windowed), d=1.0 / actual_fs)

        valid_mask = (freqs >= 0.75) & (freqs <= 2.2)
        if not np.any(valid_mask):
            return 0.0

        f_peak = freqs[valid_mask][np.argmax(fft_mag[valid_mask])]
        raw_bpm = float(60.0 * f_peak)

        if 50.0 <= raw_bpm <= 125.0:
            return raw_bpm
        return 0.0

    def lookup_raga_and_params(self, gray_face, face_rect, live_bpm):
        (x, y, fw, fh) = face_rect
        lower_face = gray_face[int(fh * 0.5):fh, 0:fw]
        smiles = self.smile_cascade.detectMultiScale(
            lower_face, scaleFactor=1.7, minNeighbors=20, minSize=(25, 25)
        )

        detected_expr = "Neutral / Balanced"
        mood_multiplier = 1.0
        harm_5th = 0.40
        harm_oct = 0.25

        if len(smiles) > 0:
            detected_expr = "Smiling / Joyful (Utsaha)"
            mood_multiplier = 1.06
            harm_5th = 0.48
            harm_oct = 0.32
        elif live_bpm > 100:
            detected_expr = "Elevated Arousal (>100 BPM)"
            mood_multiplier = 0.94  # Downshift pitch to calm elevated heart rate
            harm_5th = 0.35
            harm_oct = 0.20
        elif live_bpm > 0 and live_bpm < 60:
            detected_expr = "Low Arousal (<60 BPM)"
            mood_multiplier = 1.04
            harm_5th = 0.42
            harm_oct = 0.28

        if "Happy" in self.current_live_mood:
            mood_multiplier = 1.05
        elif "Calm" in self.current_live_mood:
            mood_multiplier = 0.98
        elif "Anxious" in self.current_live_mood:
            mood_multiplier = 0.92
        elif "Energetic" in self.current_live_mood:
            mood_multiplier = 1.08

        # Match Region & Prahar
        region_key = "Maharashtra"
        for key in REGIONAL_RAGA_MATRIX.keys():
            if key in self.current_live_zone:
                region_key = key
                break

        prahar_key = "Evening"
        for p in ["Morning", "Afternoon", "Evening", "Night"]:
            if p in self.user_config["time_period"]:
                prahar_key = p
                break

        raga_name, base_hz, therapeutic_intent = REGIONAL_RAGA_MATRIX[region_key][prahar_key]
        carrier_hz = round(base_hz * mood_multiplier, 2)
        target_bpm = live_bpm if live_bpm > 0 else 72.0

        decision = {
            "zone": self.current_live_zone,
            "raga": raga_name,
            "intent": therapeutic_intent,
            "mood": self.current_live_mood,
            "expression": detected_expr,
            "carrier_hz": carrier_hz,
            "fifth_hz": round(carrier_hz * 1.5, 2),
            "octave_hz": round(carrier_hz * 2.0, 2),
            "harm_5th": harm_5th,
            "harm_oct": harm_oct,
            "binaural_enabled": self.user_config["binaural"],
            "binaural_offset": 6.0 if live_bpm <= 90 else 4.0,  # Alpha (6Hz) vs Theta (4Hz) calming shift
            "pulse_bpm": round(target_bpm, 1)
        }
        return detected_expr, decision

    def run(self):
        cap = cv2.VideoCapture(0)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        cap.set(cv2.CAP_PROP_FPS, 30)

        frame_counter = 0

        while self.is_running:
            ret, frame = cap.read()
            if not ret:
                continue

            frame = cv2.resize(frame, (640, 480))
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = self.face_cascade.detectMultiScale(
                gray, scaleFactor=1.1, minNeighbors=5, minSize=(90, 90)
            )

            status = "Searching for Face..."
            buf_pct = 0
            detected_expr = "Neutral"

            if len(faces) > 0:
                (x, y, fw, fh) = max(faces, key=lambda f: f[2] * f[3])
                face_gray = gray[y:y+fh, x:x+fw]

                rx1 = int(x + fw * 0.28)
                rx2 = int(x + fw * 0.72)
                ry1 = int(y + fh * 0.12)
                ry2 = int(y + fh * 0.28)

                roi = frame[ry1:ry2, rx1:rx2]
                if roi.size > 0:
                    self.r_buffer.append(float(np.mean(roi[:, :, 2])))
                    self.g_buffer.append(float(np.mean(roi[:, :, 1])))
                    self.b_buffer.append(float(np.mean(roi[:, :, 0])))
                    self.timestamps.append(time.time())

                cv2.rectangle(frame, (x, y), (x + fw, y + fh), (0, 200, 255), 1)
                cv2.rectangle(frame, (rx1, ry1), (rx2, ry2), (57, 255, 20), 2)
                cv2.putText(frame, "rPPG ROI", (rx1, ry1 - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (57, 255, 20), 1)

                buf_pct = min(100, int((len(self.g_buffer) / self.min_window) * 100))

                if len(self.g_buffer) >= self.min_window:
                    status = "ACTIVE: Real-Time CHROM rPPG Locked"
                    if frame_counter % 4 == 0:
                        new_bpm = self.compute_chrom_bpm()
                        if new_bpm > 0:
                            self.current_bpm = (0.88 * self.current_bpm) + (0.12 * new_bpm)
                else:
                    status = f"CALIBRATING: Filling rPPG Buffer ({buf_pct}%)"

                detected_expr, decision = self.lookup_raga_and_params(
                    face_gray, (x, y, fw, fh), self.current_bpm
                )
            else:
                self.r_buffer.clear()
                self.g_buffer.clear()
                self.b_buffer.clear()
                self.timestamps.clear()
                self.latest_pulse_sample = 0.0
                status = "WAITING: Position Face Inside Camera Frame"
                decision = self.lookup_raga_and_params(gray, (0, 0, 640, 480), self.current_bpm)[1]

            decision["pulse_bpm"] = round(self.current_bpm, 1)
            self.data_ready.emit(
                self.current_bpm, detected_expr, decision, frame, status, buf_pct, self.latest_pulse_sample
            )
            frame_counter += 1

        cap.release()

    def stop(self):
        self.is_running = False
        self.wait()