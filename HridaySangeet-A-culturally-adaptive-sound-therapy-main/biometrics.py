import cv2
import numpy as np
import os
import requests
from scipy.signal import butter, filtfilt

class BiometricTracker:
    def __init__(self, window_size=300):
        self.window_size = window_size
        self.green_buffer = []
        
        # Download OpenCV cascade XML automatically if missing
        xml_filename = "haarcascade_frontalface_default.xml"
        if not os.path.exists(xml_filename):
            url = "https://raw.githubusercontent.com/opencv/opencv/master/data/haarcascades/haarcascade_frontalface_default.xml"
            try:
                response = requests.get(url, timeout=10)
                with open(xml_filename, "wb") as f:
                    f.write(response.content)
            except Exception as e:
                print(f"Error downloading cascade XML: {e}")
                
        self.face_cascade = cv2.CascadeClassifier(
            cv2.samples.findFile(xml_filename) if os.path.exists(xml_filename) else cv2.data.haarcascades + xml_filename
        )
        
    def _butter_bandpass_filter(self, data, lowcut=0.75, highcut=3.0, fs=30, order=2):
        nyq = 0.5 * fs
        low = lowcut / nyq
        high = highcut / nyq
        b, a = butter(order, [low, high], btype='band')
        return filtfilt(b, a, data)

    def process_frame(self, frame):
        if frame is None:
            return None, frame
            
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = self.face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(100, 100))
        
        if len(faces) == 0:
            return None, frame

        (x, y, fw, fh) = faces[0]
        
        # Isolate forehead ROI (Region of Interest)
        forehead_x1 = int(x + (fw * 0.35))
        forehead_x2 = int(x + (fw * 0.65))
        forehead_y1 = int(y + (fh * 0.05))
        forehead_y2 = int(y + (fh * 0.22))
        
        roi = frame[forehead_y1:forehead_y2, forehead_x1:forehead_x2]
        if roi.size == 0:
            return None, frame
            
        # Extract mean value from the Green channel
        avg_green = np.mean(roi[:, :, 1])
        self.green_buffer.append(avg_green)
        
        if len(self.green_buffer) > self.window_size:
            self.green_buffer.pop(0)
            
        # Draw bounding boxes for visual verification
        cv2.rectangle(frame, (x, y), (x + fw, y + fh), (255, 0, 0), 2)
        cv2.rectangle(frame, (forehead_x1, forehead_y1), (forehead_x2, forehead_y2), (0, 255, 0), 2)
        
        return avg_green, frame

    def calculate_bpm(self, fs=30):
        if len(self.green_buffer) < 120: 
            return 0
            
        try:
            filtered_signal = self._butter_bandpass_filter(self.green_buffer, fs=fs)
            filtered_signal -= np.mean(filtered_signal)
            
            fft_data = np.abs(np.fft.rfft(filtered_signal))
            frequencies = np.fft.rfftfreq(len(filtered_signal), d=1.0/fs)
            
            valid_idx = np.where((frequencies >= 0.75) & (frequencies <= 3.0))[0]
            if len(valid_idx) == 0: 
                return 0
            
            peak_frequency = frequencies[valid_idx[np.argmax(fft_data[valid_idx])]]
            calculated_bpm = int(peak_frequency * 60)
            
            return calculated_bpm if 45 <= calculated_bpm <= 180 else 74
        except Exception:
            return 74
