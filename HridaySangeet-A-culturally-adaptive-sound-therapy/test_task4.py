import sys
import time
import cv2
import numpy as np
import mediapipe as mp
from scipy.signal import butter, filtfilt, detrend, find_peaks
import pyqtgraph as pg
import pygame

from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QHBoxLayout, 
                             QVBoxLayout, QLabel, QComboBox, QDialog, QPushButton, QFormLayout)
from PyQt5.QtCore import QThread, pyqtSignal, Qt, QEvent
from PyQt5.QtGui import QImage, QPixmap

# Initialize Pygame Audio Engine
pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)

# Full Expanded Therapeutic Matrix (12 Cultural Regions x 10 Target Mental States)
THERAPY_MATRIX = {
    "Maharashtrian (Natyasangeet & Abhang)": {
        "Anxiety & Stress Relief": {"raga": "Raga Bhupali", "base_freq": 164.81, "beat_freq": 7.0, "description": "Devotional & Soothing (Bhakti)"},
        "Focus & Cognitive Clarity": {"raga": "Raga Yaman-Kalyan", "base_freq": 293.66, "beat_freq": 12.0, "description": "Uplifting & Expressive"},
        "Sleep & Deep Rest": {"raga": "Raga Malkauns", "base_freq": 128.0, "beat_freq": 2.5, "description": "Quiet Internalization"},
        "Emotional Healing & Karuna": {"raga": "Raga Jogiya", "base_freq": 136.10, "beat_freq": 7.5, "description": "Compassionate Release"},
        "High-Energy Peak Performance": {"raga": "Raga Shankara", "base_freq": 329.63, "beat_freq": 20.0, "description": "Heroic Drive (Veera Rasa)"},
        "Kundalini & Spiritual Awakening": {"raga": "Raga Bhairav", "base_freq": 216.0, "beat_freq": 40.0, "description": "Transcendental Vibrations"},
        "Panic Attack Grounding": {"raga": "Raga Gorakh Kalyan", "base_freq": 108.0, "beat_freq": 1.5, "description": "Deep Grounding Anchors"},
        "Creativity & Flow State": {"raga": "Raga Desh", "base_freq": 261.63, "beat_freq": 10.0, "description": "Inspiring Monsoon Flow"},
        "Pain Relief & Physical Relaxation": {"raga": "Raga Bilaskhani Todi", "base_freq": 110.0, "beat_freq": 0.5, "description": "Somatic Comfort"},
        "Memory Enhancement & Retention": {"raga": "Raga Bageshri", "base_freq": 220.0, "beat_freq": 16.0, "description": "Cognitive Retention"}
    },
    "Hindustani Classical (North India)": {
        "Anxiety & Stress Relief": {"raga": "Raga Bhairavi", "base_freq": 136.10, "beat_freq": 6.0, "description": "Peaceful / Soothing"},
        "Focus & Cognitive Clarity": {"raga": "Raga Yaman", "base_freq": 216.0, "beat_freq": 14.0, "description": "Serene / Inspiring"},
        "Sleep & Deep Rest": {"raga": "Raga Darbari Kanada", "base_freq": 108.0, "beat_freq": 2.5, "description": "Grand / Deep Rest"},
        "Emotional Healing & Karuna": {"raga": "Raga Ahir Bhairav", "base_freq": 146.83, "beat_freq": 7.5, "description": "Gentle Renewal"},
        "High-Energy Peak Performance": {"raga": "Raga Durga", "base_freq": 293.66, "beat_freq": 22.0, "description": "Invincible Vitality"},
        "Kundalini & Spiritual Awakening": {"raga": "Raga Lalit", "base_freq": 256.0, "beat_freq": 40.0, "description": "Dawn Consciousness"},
        "Panic Attack Grounding": {"raga": "Raga Marwa", "base_freq": 100.0, "beat_freq": 1.2, "description": "Stabilizing Stillness"},
        "Creativity & Flow State": {"raga": "Raga Khamaj", "base_freq": 240.0, "beat_freq": 10.5, "description": "Playful Elegance"},
        "Pain Relief & Physical Relaxation": {"raga": "Raga Puriya Dhanashree", "base_freq": 115.0, "beat_freq": 0.8, "description": "Deep Soothing Tension Release"},
        "Memory Enhancement & Retention": {"raga": "Raga Saraswati", "base_freq": 288.0, "beat_freq": 15.5, "description": "Intellectual Focus"}
    },
    "Carnatic Classical (South India)": {
        "Anxiety & Stress Relief": {"raga": "Raga Mayamalavagowla", "base_freq": 146.83, "beat_freq": 5.5, "description": "Harmonizing Balance"},
        "Focus & Cognitive Clarity": {"raga": "Raga Shankarabharanam", "base_freq": 261.63, "beat_freq": 15.0, "description": "Bright Clarity"},
        "Sleep & Deep Rest": {"raga": "Raga Neelambari", "base_freq": 110.0, "beat_freq": 1.5, "description": "Sacred Lullaby"},
        "Emotional Healing & Karuna": {"raga": "Raga Sahana", "base_freq": 150.0, "beat_freq": 8.0, "description": "Heart-Centered Calm"},
        "High-Energy Peak Performance": {"raga": "Raga Hamsadhwani", "base_freq": 300.0, "beat_freq": 21.0, "description": "Auspicious Drive"},
        "Kundalini & Spiritual Awakening": {"raga": "Raga Revati", "base_freq": 210.0, "beat_freq": 40.0, "description": "Ascending Resonance"},
        "Panic Attack Grounding": {"raga": "Raga Varali", "base_freq": 105.0, "beat_freq": 1.0, "description": "Internal Anchor"},
        "Creativity & Flow State": {"raga": "Raga Mohanam", "base_freq": 250.0, "beat_freq": 10.0, "description": "Universal Harmony"},
        "Pain Relief & Physical Relaxation": {"raga": "Raga Charukesi", "base_freq": 120.0, "beat_freq": 0.5, "description": "Nervous System Softening"},
        "Memory Enhancement & Retention": {"raga": "Raga Keeravani", "base_freq": 270.0, "beat_freq": 16.0, "description": "Analytical Alignment"}
    },
    "Bengali (Rabindra Sangeet & Bhatiali)": {
        "Anxiety & Stress Relief": {"raga": "Bhatiali River Scale", "base_freq": 174.0, "beat_freq": 6.5, "description": "River Flow Calm"},
        "Focus & Cognitive Clarity": {"raga": "Raga Khamaj (Tagore Tune)", "base_freq": 256.0, "beat_freq": 10.0, "description": "Joyful Clarity"},
        "Sleep & Deep Rest": {"raga": "Baul Mystic Scale", "base_freq": 120.0, "beat_freq": 2.0, "description": "Mystic Stillness"},
        "Emotional Healing & Karuna": {"raga": "Raga Kafi (Tagore Style)", "base_freq": 144.0, "beat_freq": 7.2, "description": "Poetic Comfort"},
        "High-Energy Peak Performance": {"raga": "Raga Mallar", "base_freq": 280.0, "beat_freq": 19.5, "description": "Monsoon Energy"},
        "Kundalini & Spiritual Awakening": {"raga": "Moner Manush Tone", "base_freq": 222.0, "beat_freq": 40.0, "description": "Inner Soul Resonance"},
        "Panic Attack Grounding": {"raga": "Ektara Low Drone", "base_freq": 98.0, "beat_freq": 1.4, "description": "Rooted Simplicity"},
        "Creativity & Flow State": {"raga": "Raga Behag", "base_freq": 260.0, "beat_freq": 11.0, "description": "Expressive Synthesis"},
        "Pain Relief & Physical Relaxation": {"raga": "Raga Hemant", "base_freq": 112.0, "beat_freq": 0.6, "description": "Winter Softness"},
        "Memory Enhancement & Retention": {"raga": "Raga Jhinjhoti", "base_freq": 230.0, "beat_freq": 15.0, "description": "Melodic Memory"}
    },
    "Assamese (Borgeet & Folk)": {
        "Anxiety & Stress Relief": {"raga": "Raga Ahir Bhairav (Borgeet)", "base_freq": 138.59, "beat_freq": 6.0, "description": "Spiritual Calmness"},
        "Focus & Cognitive Clarity": {"raga": "Raga Bageshri", "base_freq": 220.0, "beat_freq": 13.0, "description": "Deep Emotional Focus"},
        "Sleep & Deep Rest": {"raga": "Tokari Geet Tone", "base_freq": 115.0, "beat_freq": 2.2, "description": "Resonant Folk Rest"},
        "Emotional Healing & Karuna": {"raga": "Raga Kau", "base_freq": 142.0, "beat_freq": 7.0, "description": "Bhakti Healing"},
        "High-Energy Peak Performance": {"raga": "Bihu Rhythmic Tone", "base_freq": 310.0, "beat_freq": 24.0, "description": "Vibrant Spring Energy"},
        "Kundalini & Spiritual Awakening": {"raga": "Sankardev Chanting Resonance", "base_freq": 216.0, "beat_freq": 40.0, "description": "Sacred Elevation"},
        "Panic Attack Grounding": {"raga": "Brahmaputra Low Drone", "base_freq": 96.0, "beat_freq": 1.1, "description": "Valley Grounding"},
        "Creativity & Flow State": {"raga": "Raga Dhanashree", "base_freq": 245.0, "beat_freq": 10.2, "description": "Flowing Inspiration"},
        "Pain Relief & Physical Relaxation": {"raga": "Raga Kalyani (Folk)", "base_freq": 118.0, "beat_freq": 0.7, "description": "Somatic Release"},
        "Memory Enhancement & Retention": {"raga": "Raga Sareng", "base_freq": 275.0, "beat_freq": 14.8, "description": "Mental Sharpness"}
    },
    "Sufi & Qawwali (North-West / Punjab)": {
        "Anxiety & Stress Relief": {"raga": "Raga Megh (Sufi Drone)", "base_freq": 150.0, "beat_freq": 5.0, "description": "Transcendental Relief"},
        "Focus & Cognitive Clarity": {"raga": "Raga Kafi", "base_freq": 240.0, "beat_freq": 14.0, "description": "Rhythmic Devotion"},
        "Sleep & Deep Rest": {"raga": "Sufi Meditation Scale", "base_freq": 112.0, "beat_freq": 2.0, "description": "Trance Stillness"},
        "Emotional Healing & Karuna": {"raga": "Raga Asa", "base_freq": 135.0, "beat_freq": 7.8, "description": "Soulful Surrender"},
        "High-Energy Peak Performance": {"raga": "Dhamaal Drum Resonance", "base_freq": 320.0, "beat_freq": 25.0, "description": "Ecstatic Vitality"},
        "Kundalini & Spiritual Awakening": {"raga": "Fakir Chanting Drone", "base_freq": 210.0, "beat_freq": 40.0, "description": "Divine Unity"},
        "Panic Attack Grounding": {"raga": "Bulleh Shah Low Tone", "base_freq": 92.0, "beat_freq": 1.3, "description": "Ego Deconstruction Anchor"},
        "Creativity & Flow State": {"raga": "Raga Tilang", "base_freq": 252.0, "beat_freq": 10.8, "description": "Ecstatic Flow"},
        "Pain Relief & Physical Relaxation": {"raga": "Raga Pahadi (Sufi)", "base_freq": 106.0, "beat_freq": 0.4, "description": "Complete Relief"},
        "Memory Enhancement & Retention": {"raga": "Raga Jaijaivanti", "base_freq": 268.0, "beat_freq": 16.2, "description": "Focus Alignment"}
    },
    "Garhwali & Kumaoni (Himalayan Folk)": {
        "Anxiety & Stress Relief": {"raga": "Raga Pahadi", "base_freq": 160.0, "beat_freq": 6.8, "description": "Mountain Serenity"},
        "Focus & Cognitive Clarity": {"raga": "Raga Bhupali (Himalayan Tune)", "base_freq": 270.0, "beat_freq": 11.5, "description": "Crisp Altitude Focus"},
        "Sleep & Deep Rest": {"raga": "Himalayan Drone", "base_freq": 105.0, "beat_freq": 1.8, "description": "Deep Pine Rest"},
        "Emotional Healing & Karuna": {"raga": "Nyoli Folk Tune", "base_freq": 148.0, "beat_freq": 7.4, "description": "Heart Echoes"},
        "High-Energy Peak Performance": {"raga": "Chholiya Drum Scale", "base_freq": 305.0, "beat_freq": 22.5, "description": "Martial Energy"},
        "Kundalini & Spiritual Awakening": {"raga": "Shiva Stuti Himalayan Drone", "base_freq": 216.0, "beat_freq": 40.0, "description": "Peak Consciousness"},
        "Panic Attack Grounding": {"raga": "Glacier Low Tone", "base_freq": 90.0, "beat_freq": 1.0, "description": "Rock-Solid Grounding"},
        "Creativity & Flow State": {"raga": "Flute Mountain Scale", "base_freq": 258.0, "beat_freq": 10.0, "description": "Wind Flow"},
        "Pain Relief & Physical Relaxation": {"raga": "Valley Echo Resonance", "base_freq": 102.0, "beat_freq": 0.5, "description": "Muscular Release"},
        "Memory Enhancement & Retention": {"raga": "Raga Shivranjani", "base_freq": 282.0, "beat_freq": 15.0, "description": "Sharp Retention"}
    },
    "Rajasthani (Maand & Manganiyar)": {
        "Anxiety & Stress Relief": {"raga": "Raga Maand", "base_freq": 180.0, "beat_freq": 7.2, "description": "Warm Oasis Relaxation"},
        "Focus & Cognitive Clarity": {"raga": "Raga Sarang", "base_freq": 288.0, "beat_freq": 12.5, "description": "Vibrant Desert Energy"},
        "Sleep & Deep Rest": {"raga": "Marwar Folk Scale", "base_freq": 124.0, "beat_freq": 2.8, "description": "Night Desert Silence"},
        "Emotional Healing & Karuna": {"raga": "Raga Sorath", "base_freq": 140.0, "beat_freq": 7.6, "description": "Desert Solace"},
        "High-Energy Peak Performance": {"raga": "Kamaicha Rhythmic Drone", "base_freq": 315.0, "beat_freq": 23.0, "description": "High Nomad Drive"},
        "Kundalini & Spiritual Awakening": {"raga": "Mira Bhakti Resonance", "base_freq": 220.0, "beat_freq": 40.0, "description": "Devotional Trance"},
        "Panic Attack Grounding": {"raga": "Dune Low Frequency", "base_freq": 94.0, "beat_freq": 1.2, "description": "Deep Earth Anchor"},
        "Creativity & Flow State": {"raga": "Raga Gorakh", "base_freq": 248.0, "beat_freq": 10.4, "description": "Vast Horizon Flow"},
        "Pain Relief & Physical Relaxation": {"raga": "Raga Desi", "base_freq": 108.0, "beat_freq": 0.6, "description": "Thermal Body Soothing"},
        "Memory Enhancement & Retention": {"raga": "Raga Multani", "base_freq": 272.0, "beat_freq": 15.8, "description": "Intense Focus"}
    },
    "Odisha (Odissi Music)": {
        "Anxiety & Stress Relief": {"raga": "Raga Mangala Gujjari", "base_freq": 140.0, "beat_freq": 5.8, "description": "Temple Grace"},
        "Focus & Cognitive Clarity": {"raga": "Raga Vasanta", "base_freq": 250.0, "beat_freq": 13.5, "description": "Spring Flow"},
        "Sleep & Deep Rest": {"raga": "Raga Kalyani (Odissi Style)", "base_freq": 118.0, "beat_freq": 2.1, "description": "Meditative Devotion"},
        "Emotional Healing & Karuna": {"raga": "Raga Asavari (Odissi)", "base_freq": 138.0, "beat_freq": 7.1, "description": "Soothing Surrender"},
        "High-Energy Peak Performance": {"raga": "Raga Nata", "base_freq": 310.0, "beat_freq": 21.5, "description": "Dynamic Performance"},
        "Kundalini & Spiritual Awakening": {"raga": "Jagannath Temple Chanting", "base_freq": 216.0, "beat_freq": 40.0, "description": "Cosmic Grace"},
        "Panic Attack Grounding": {"raga": "Mardala Low Tone", "base_freq": 95.0, "beat_freq": 1.3, "description": "Rhythmic Anchor"},
        "Creativity & Flow State": {"raga": "Raga Baradi", "base_freq": 255.0, "beat_freq": 10.6, "description": "Artistic Expression"},
        "Pain Relief & Physical Relaxation": {"raga": "Raga Kamodi", "base_freq": 105.0, "beat_freq": 0.5, "description": "Restorative Waves"},
        "Memory Enhancement & Retention": {"raga": "Raga Sankarabharanam (Odissi)", "base_freq": 265.0, "beat_freq": 14.5, "description": "Memory Structure"}
    },
    "Kerala (Sopanam Sangeetham)": {
        "Anxiety & Stress Relief": {"raga": "Raga Saveri (Sopanam)", "base_freq": 142.0, "beat_freq": 6.2, "description": "Sacred Sanctuary Calm"},
        "Focus & Cognitive Clarity": {"raga": "Raga Mohanam", "base_freq": 265.0, "beat_freq": 14.5, "description": "Clear Temple Resonance"},
        "Sleep & Deep Rest": {"raga": "Sopanam Ritual Tone", "base_freq": 106.0, "beat_freq": 1.9, "description": "Tranquil Rest"},
        "Emotional Healing & Karuna": {"raga": "Raga Punnagavarali", "base_freq": 132.0, "beat_freq": 7.3, "description": "Gentle Snake Scale Healing"},
        "High-Energy Peak Performance": {"raga": "Chenda Melam Scale", "base_freq": 330.0, "beat_freq": 24.5, "description": "Vibrant Temple Beats"},
        "Kundalini & Spiritual Awakening": {"raga": "Kathakali Entrance Drone", "base_freq": 212.0, "beat_freq": 40.0, "description": "Archetypal Awakening"},
        "Panic Attack Grounding": {"raga": "Maddalam Low Resonance", "base_freq": 88.0, "beat_freq": 1.1, "description": "Root Grounding"},
        "Creativity & Flow State": {"raga": "Raga Yadukula Kambhoji", "base_freq": 242.0, "beat_freq": 10.1, "description": "Fluid Movement"},
        "Pain Relief & Physical Relaxation": {"raga": "Raga Ahiri", "base_freq": 114.0, "beat_freq": 0.6, "description": "Somatic Release"},
        "Memory Enhancement & Retention": {"raga": "Raga Mukhari", "base_freq": 278.0, "beat_freq": 15.2, "description": "Deep Mental Clarity"}
    },
    "Tamil Nadu (Tevaram & Pann Isai)": {
        "Anxiety & Stress Relief": {"raga": "Pann Sevvazhi", "base_freq": 152.0, "beat_freq": 5.7, "description": "Ancient Devotional Peace"},
        "Focus & Cognitive Clarity": {"raga": "Pann Shendurutti", "base_freq": 248.0, "beat_freq": 12.8, "description": "Dynamic Focus"},
        "Sleep & Deep Rest": {"raga": "Pann Kousikam", "base_freq": 114.0, "beat_freq": 2.3, "description": "Deep Sacred Quiet"},
        "Emotional Healing & Karuna": {"raga": "Pann Nattappadai", "base_freq": 145.0, "beat_freq": 7.9, "description": "Compassionate Shield"},
        "High-Energy Peak Performance": {"raga": "Pann Takkeshi", "base_freq": 308.0, "beat_freq": 21.0, "description": "Heroic Zeal"},
        "Kundalini & Spiritual Awakening": {"raga": "Nayanmar Chanting Tone", "base_freq": 216.0, "beat_freq": 40.0, "description": "Divine Illumination"},
        "Panic Attack Grounding": {"raga": "Thavil Low Resonance", "base_freq": 91.0, "beat_freq": 1.0, "description": "Subterranean Anchor"},
        "Creativity & Flow State": {"raga": "Pann Sikamaram", "base_freq": 252.0, "beat_freq": 10.3, "description": "Sacred Flow"},
        "Pain Relief & Physical Relaxation": {"raga": "Pann Kolli", "base_freq": 107.0, "beat_freq": 0.4, "description": "Body Calmness"},
        "Memory Enhancement & Retention": {"raga": "Pann Sadari", "base_freq": 280.0, "beat_freq": 16.5, "description": "Cognitive Order"}
    },
    "Sacred Chanting & Vedic Mantras": {
        "Anxiety & Stress Relief": {"raga": "Sama Veda Resonance", "base_freq": 136.10, "beat_freq": 6.0, "description": "Universal Om Vibrations"},
        "Focus & Cognitive Clarity": {"raga": "Rig Veda Rhythmic Tone", "base_freq": 216.0, "beat_freq": 14.0, "description": "Metrical Sharpness"},
        "Sleep & Deep Rest": {"raga": "Om Chanting Low Drone", "base_freq": 108.0, "beat_freq": 2.0, "description": "Cosmic Stillness"},
        "Emotional Healing & Karuna": {"raga": "Maha Mrityunjaya Frequency", "base_freq": 136.10, "beat_freq": 7.5, "description": "Cellular Rejuvenation"},
        "High-Energy Peak Performance": {"raga": "Gayatri Mantra High Harmonic", "base_freq": 324.0, "beat_freq": 22.0, "description": "Solar Illumination"},
        "Kundalini & Spiritual Awakening": {"raga": "Pranava Om (432 Hz Base)", "base_freq": 216.0, "beat_freq": 40.0, "description": "Absolute Consciousness"},
        "Panic Attack Grounding": {"raga": "Earth Frequency (7.83 Hz / Om)", "base_freq": 108.0, "beat_freq": 1.0, "description": "Schumann Grounding"},
        "Creativity & Flow State": {"raga": "Yajur Veda Flow Tone", "base_freq": 256.0, "beat_freq": 10.5, "description": "Rhythmic Order"},
        "Pain Relief & Physical Relaxation": {"raga": "174 Hz Solfeggio Harmonic", "base_freq": 174.0, "beat_freq": 0.5, "description": "Anesthetic Frequency"},
        "Memory Enhancement & Retention": {"raga": "528 Hz Transformation Frequency", "base_freq": 264.0, "beat_freq": 15.0, "description": "DNA Repair & Clarity"}
    }
}


class TherapyConfigDialog(QDialog):
    """Configuration Dialog for Cultural Region and Expanded Target Mental State."""
    def __init__(self):
        super().__init__()
        self.setWindowTitle("HridaySangeet - Therapeutic Setup")
        self.setFixedSize(580, 280)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.region_cb = QComboBox()
        self.region_cb.addItems(list(THERAPY_MATRIX.keys()))

        self.state_cb = QComboBox()
        # Extract mental states dynamically from the first matrix entry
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


class PrecisionAudioEngine:
    """Generates continuous acoustic drones with binaural brainwave entrainment."""
    def __init__(self, region, mental_state):
        self.sample_rate = 44100
        self.region = region
        self.mental_state = mental_state
        self.config = THERAPY_MATRIX[region][mental_state]
        
        self.current_carrier = self.config["base_freq"]
        self.beat_freq = self.config["beat_freq"]
        
        self.play_therapeutic_tone()

    def play_therapeutic_tone(self):
        duration = 1.0
        t = np.linspace(0, duration, int(self.sample_rate * duration), False)
        
        f_left = self.current_carrier
        f_right = self.current_carrier + self.beat_freq

        wave_left = 0.5 * np.sin(2 * np.pi * f_left * t) + 0.25 * np.sin(2 * np.pi * (f_left * 1.5) * t)
        wave_right = 0.5 * np.sin(2 * np.pi * f_right * t) + 0.25 * np.sin(2 * np.pi * (f_right * 1.5) * t)

        audio_left = (wave_left * 32767).astype(np.int16)
        audio_right = (wave_right * 32767).astype(np.int16)

        stereo_audio = np.column_stack((audio_left, audio_right))
        sound = pygame.sndarray.make_sound(stereo_audio)
        sound.play(-1)

    def update_biofeedback(self, bpm):
        if bpm is None:
            return self.config["raga"], self.config["description"], self.config["base_freq"], self.beat_freq

        target_carrier = self.config["base_freq"]
        if bpm > 85:
            target_carrier *= 0.98
        elif bpm < 60:
            target_carrier *= 1.02

        if abs(self.current_carrier - target_carrier) > 0.5:
            self.current_carrier = target_carrier
            pygame.mixer.stop()
            self.play_therapeutic_tone()

        return self.config["raga"], self.config["description"], self.config["base_freq"], self.beat_freq


# --- RPPG SIGNAL PROCESSING MODULES ---

def butter_bandpass_filter(data, lowcut=0.83, highcut=2.17, fs=30.0, order=3):
    """Butterworth bandpass filter strictly constrained to 50 BPM - 130 BPM range."""
    nyq = 0.5 * fs
    b, a = butter(order, [lowcut / nyq, highcut / nyq], btype='band')
    return filtfilt(b, a, data)


def pos_rppg_calibrated(rgb_signals, fps=30.0):
    """Plane-Orthogonal-to-Skin (POS) algorithm with temporal mean normalization."""
    C = np.array(rgb_signals).T
    if C.shape[1] < int(fps * 3):
        return np.zeros(C.shape[1])
    
    mean_C = np.mean(C, axis=1, keepdims=True)
    mean_C[mean_C == 0] = 1.0
    Cn = C / mean_C
    
    S1 = Cn[1] - Cn[2]  # G - B
    S2 = Cn[1] + Cn[2] - 2 * Cn[0]  # G + B - 2R
    
    std_s2 = np.std(S2)
    alpha = np.std(S1) / std_s2 if std_s2 != 0 else 0
    H = S1 + alpha * S2
    
    return detrend(H)


def compute_calibrated_bpm(filtered_bvp, fps=30.0):
    """Dual-validation frequency & time-domain pulse computation."""
    if len(filtered_bvp) < int(fps * 4):
        return None

    # Spectral Analysis via FFT
    fft_vals = np.abs(np.fft.rfft(filtered_bvp))
    fft_freqs = np.fft.rfftfreq(len(filtered_bvp), 1.0 / fps)
    
    valid_mask = (fft_freqs >= 0.83) & (fft_freqs <= 2.17)
    if not np.any(valid_mask):
        return None

    fft_bpm = fft_freqs[valid_mask][np.argmax(fft_vals[valid_mask])] * 60.0

    # Time-domain peak distance check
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
        
        # Install global key event filter to catch 'q' / 'Q' press
        qApp.installEventFilter(self)

    def eventFilter(self, obj, event):
        """Catches 'q' or 'Q' key presses globally to quit the app."""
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