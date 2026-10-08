import numpy as np
import pygame

# Initialize Pygame Audio Engine
pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)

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
    "Sufi & Qawwali Tradition": {
        "Anxiety & Stress Relief": {"raga": "Raga Pilu", "base_freq": 140.0, "beat_freq": 6.0, "description": "Mystical Longing"},
        "Focus & Cognitive Clarity": {"raga": "Raga Kafi", "base_freq": 220.0, "beat_freq": 12.0, "description": "Ecstatic Flow"},
        "Sleep & Deep Rest": {"raga": "Raga Darbari", "base_freq": 98.0, "beat_freq": 2.0, "description": "Deep Sama Resonance"},
        "Emotional Healing & Karuna": {"raga": "Raga Jog", "base_freq": 135.0, "beat_freq": 7.0, "description": "Surrender & Release"},
        "High-Energy Peak Performance": {"raga": "Raga Sohini", "base_freq": 310.0, "beat_freq": 20.0, "description": "Spiritual Elevation"},
        "Kundalini & Spiritual Awakening": {"raga": "Raga Bhairav", "base_freq": 216.0, "beat_freq": 40.0, "description": "Divine Remembrance (Zikr)"},
        "Panic Attack Grounding": {"raga": "Raga Asavari", "base_freq": 105.0, "beat_freq": 1.5, "description": "Grounding Devotion"},
        "Creativity & Flow State": {"raga": "Raga Khamaj", "base_freq": 240.0, "beat_freq": 10.0, "description": "Joyful Ecstasy"},
        "Pain Relief & Physical Relaxation": {"raga": "Raga Todi", "base_freq": 110.0, "beat_freq": 0.8, "description": "Heartfelt Solace"},
        "Memory Enhancement & Retention": {"raga": "Raga Alhaiya Bilawal", "base_freq": 260.0, "beat_freq": 14.0, "description": "Bright Awakening"}
    },
    "Vedic Chanting & Mantra Soundscapes": {
        "Anxiety & Stress Relief": {"raga": "Omkara resonance (Shadaj)", "base_freq": 136.10, "beat_freq": 7.0, "description": "Cosmic Prime Tone"},
        "Focus & Cognitive Clarity": {"raga": "Gayatri Mantra Pitch", "base_freq": 216.0, "beat_freq": 12.0, "description": "Solar Illumination"},
        "Sleep & Deep Rest": {"raga": "Pranav Low Drone", "base_freq": 108.0, "beat_freq": 2.0, "description": "Root Chakra Grounding"},
        "Emotional Healing & Karuna": {"raga": "Rudraksha Frequency", "base_freq": 144.0, "beat_freq": 7.5, "description": "Cellular Restoration"},
        "High-Energy Peak Performance": {"raga": "Agni Suktam Scale", "base_freq": 320.0, "beat_freq": 22.0, "description": "Transformative Fire"},
        "Kundalini & Spiritual Awakening": {"raga": "Chakra Activation Drone", "base_freq": 256.0, "beat_freq": 40.0, "description": "Ascending Energy"},
        "Panic Attack Grounding": {"raga": "Maha Mrityunjaya Anchor", "base_freq": 100.0, "beat_freq": 1.0, "description": "Immortality & Protection"},
        "Creativity & Flow State": {"raga": "Saraswati Vandana Scale", "base_freq": 270.0, "beat_freq": 10.0, "description": "Divine Inspiration"},
        "Pain Relief & Physical Relaxation": {"raga": "Dhanvantari Healing Tone", "base_freq": 111.0, "beat_freq": 0.5, "description": "Physical Rejuvenation"},
        "Memory Enhancement & Retention": {"raga": "Vedic Akshara Frequency", "base_freq": 288.0, "beat_freq": 15.0, "description": "Vocal Precision"}
    },
    "Gurbani & Sikh Shabad Kirtan": {
        "Anxiety & Stress Relief": {"raga": "Raga Asa", "base_freq": 150.0, "beat_freq": 6.5, "description": "Morning Hope & Courage"},
        "Focus & Cognitive Clarity": {"raga": "Raga Ramkali", "base_freq": 250.0, "beat_freq": 14.0, "description": "Disciplined Focus"},
        "Sleep & Deep Rest": {"raga": "Raga Tilang", "base_freq": 115.0, "beat_freq": 2.2, "description": "Peaceful Surrender"},
        "Emotional Healing & Karuna": {"raga": "Raga Sorath", "base_freq": 140.0, "beat_freq": 7.8, "description": "Blissful Comfort"},
        "High-Energy Peak Performance": {"raga": "Raga Bilaval", "base_freq": 300.0, "beat_freq": 20.0, "description": "Triumphant Joy"},
        "Kundalini & Spiritual Awakening": {"raga": "Raga Prabhati", "base_freq": 220.0, "beat_freq": 40.0, "description": "Divine Illumination"},
        "Panic Attack Grounding": {"raga": "Raga Jaijawanti", "base_freq": 105.0, "beat_freq": 1.5, "description": "Steadfast Equilibrium"},
        "Creativity & Flow State": {"raga": "Raga Dhanasari", "base_freq": 260.0, "beat_freq": 10.0, "description": "Graceful Flow"},
        "Pain Relief & Physical Relaxation": {"raga": "Raga Kalyan", "base_freq": 120.0, "beat_freq": 0.8, "description": "Deep Soothing Harmony"},
        "Memory Enhancement & Retention": {"raga": "Raga Suhi", "base_freq": 280.0, "beat_freq": 16.0, "description": "Pure Intellect"}
    },
    "Assamese Bihu & Folk": {
        "Anxiety & Stress Relief": {"raga": "Bihu Spring Melody", "base_freq": 160.0, "beat_freq": 7.0, "description": "Refreshing Breeze"},
        "Focus & Cognitive Clarity": {"raga": "Goalparia Folk Scale", "base_freq": 270.0, "beat_freq": 12.0, "description": "Rhythmic Clarity"},
        "Sleep & Deep Rest": {"raga": "Borgeet Lullaby", "base_freq": 110.0, "beat_freq": 2.0, "description": "Devotional Night Calm"},
        "Emotional Healing & Karuna": {"raga": "Kamrupi Folk Scale", "base_freq": 145.0, "beat_freq": 7.5, "description": "Earth-Centered Healing"},
        "High-Energy Peak Performance": {"raga": "Bihu Dhol Rhythm Peak", "base_freq": 330.0, "beat_freq": 22.0, "description": "Harvest Vigor"},
        "Kundalini & Spiritual Awakening": {"raga": "Namghar Spiritual Drone", "base_freq": 210.0, "beat_freq": 40.0, "description": "Communal Resonance"},
        "Panic Attack Grounding": {"raga": "Bihu Bass Anchor", "base_freq": 100.0, "beat_freq": 1.2, "description": "Steady Earth Beat"},
        "Creativity & Flow State": {"raga": "Pobitra Flow Scale", "base_freq": 250.0, "beat_freq": 10.0, "description": "River Valley Joy"},
        "Pain Relief & Physical Relaxation": {"raga": "Bihu Flute Soft Scale", "base_freq": 115.0, "beat_freq": 0.5, "description": "Bamboo Solace"},
        "Memory Enhancement & Retention": {"raga": "Assamese Folk Clarity", "base_freq": 285.0, "beat_freq": 15.0, "description": "Sharp Folk Focus"}
    },
    "Bengali Baul & Rabindra Sangeet": {
        "Anxiety & Stress Relief": {"raga": "Baul Ektara Melody", "base_freq": 155.0, "beat_freq": 6.8, "description": "Nomadic Freedom"},
        "Focus & Cognitive Clarity": {"raga": "Bilash Khan Todi Fusion", "base_freq": 265.0, "beat_freq": 13.0, "description": "Reflective Depth"},
        "Sleep & Deep Rest": {"raga": "Rabindra Sangeet Night Mode", "base_freq": 108.0, "beat_freq": 2.0, "description": "Melancholic Rest"},
        "Emotional Healing & Karuna": {"raga": "Baul Karuna Scale", "base_freq": 138.0, "beat_freq": 7.2, "description": "Soul Searching"},
        "High-Energy Peak Performance": {"raga": "Ananda Mela Scale", "base_freq": 310.0, "beat_freq": 20.0, "description": "Joyful Jubilation"},
        "Kundalini & Spiritual Awakening": {"raga": "Madhyadi Spiritual Scale", "base_freq": 225.0, "beat_freq": 40.0, "description": "Mystic Awakening"},
        "Panic Attack Grounding": {"raga": "Padavali Deep Anchor", "base_freq": 102.0, "beat_freq": 1.0, "description": "Rooted Baul Beat"},
        "Creativity & Flow State": {"raga": "Bhairavi Folk Flow", "base_freq": 245.0, "beat_freq": 10.5, "description": "Bohemian Flow"},
        "Pain Relief & Physical Relaxation": {"raga": "Santoor Soft Resonance", "base_freq": 112.0, "beat_freq": 0.6, "description": "Gentle Strings"},
        "Memory Enhancement & Retention": {"raga": "Bengali Academic Pitch", "base_freq": 275.0, "beat_freq": 15.5, "description": "Intellectual Poise"}
    },
    "Rajasthani Folk & Manganiar": {
        "Anxiety & Stress Relief": {"raga": "Raga Maand", "base_freq": 165.0, "beat_freq": 7.2, "description": "Desert Sunset Calm"},
        "Focus & Cognitive Clarity": {"raga": "Desert Khamaj Scale", "base_freq": 280.0, "beat_freq": 14.0, "description": "Vibrant Horizon"},
        "Sleep & Deep Rest": {"raga": "Khartal Night Lullaby", "base_freq": 105.0, "beat_freq": 2.0, "description": "Dune Silence"},
        "Emotional Healing & Karuna": {"raga": "Manganiar Sorrow Scale", "base_freq": 142.0, "beat_freq": 7.5, "description": "Soulful Evocation"},
        "High-Energy Peak Performance": {"raga": "Kalbelia Fire Rhythm", "base_freq": 340.0, "beat_freq": 22.0, "description": "Desert Serpent Energy"},
        "Kundalini & Spiritual Awakening": {"raga": "Bhairavi Desert Drone", "base_freq": 218.0, "beat_freq": 40.0, "description": "Mystic Sand Vibrations"},
        "Panic Attack Grounding": {"raga": "Morchang Deep Anchor", "base_freq": 98.0, "beat_freq": 1.2, "description": "Jaw Harp Metal Anchor"},
        "Creativity & Flow State": {"raga": "Desh Desert Fusion", "base_freq": 255.0, "beat_freq": 10.0, "description": "Nomadic Wind Flow"},
        "Pain Relief & Physical Relaxation": {"raga": "Sarangi Soft Healing", "base_freq": 118.0, "beat_freq": 0.5, "description": "Bow String Comfort"},
        "Memory Enhancement & Retention": {"raga": "Rajasthani Clarity Scale", "base_freq": 290.0, "beat_freq": 16.0, "description": "Folk Wisdom Focus"}
    },
    "South Indian Folk & Gaana": {
        "Anxiety & Stress Relief": {"raga": "Tamil Folk Soft Scale", "base_freq": 158.0, "beat_freq": 7.0, "description": "Village Breeze"},
        "Focus & Cognitive Clarity": {"raga": "Carnatic Folk Fusion", "base_freq": 270.0, "beat_freq": 13.0, "description": "Lively Precision"},
        "Sleep & Deep Rest": {"raga": "Thalattu Lullaby Scale", "base_freq": 108.0, "beat_freq": 2.0, "description": "Traditional Cradle Song"},
        "Emotional Healing & Karuna": {"raga": "Nattupura Karuna Scale", "base_freq": 136.0, "beat_freq": 7.5, "description": "Earthy Release"},
        "High-Energy Peak Performance": {"raga": "Parai Drum Rhythm Scale", "base_freq": 320.0, "beat_freq": 21.0, "description": "Celebratory Pulse"},
        "Kundalini & Spiritual Awakening": {"raga": "Temple Urumi Scale", "base_freq": 215.0, "beat_freq": 40.0, "description": "Ritual Awakening"},
        "Panic Attack Grounding": {"raga": "Deep Village Anchor", "base_freq": 100.0, "beat_freq": 1.0, "description": "Solid Earth Beat"},
        "Creativity & Flow State": {"raga": "Villupattu Flow Scale", "base_freq": 248.0, "beat_freq": 10.0, "description": "Storyteller Rhythm"},
        "Pain Relief & Physical Relaxation": {"raga": "Nadaswaram Soft Note", "base_freq": 114.0, "beat_freq": 0.7, "description": "Wind Reed Soothe"},
        "Memory Enhancement & Retention": {"raga": "South Folk Clarity", "base_freq": 280.0, "beat_freq": 15.0, "description": "Sharp Folk Focus"}
    },
    "Himalayan & Folk Music": {
        "Anxiety & Stress Relief": {"raga": "Garhwali Pahari Scale", "base_freq": 150.0, "beat_freq": 6.5, "description": "Mountain Serenity"},
        "Focus & Cognitive Clarity": {"raga": "Himachali Folk Clarity", "base_freq": 260.0, "beat_freq": 12.5, "description": "Alpine Air"},
        "Sleep & Deep Rest": {"raga": "Valley Night Lullaby", "base_freq": 102.0, "beat_freq": 1.8, "description": "Snow Peak Silence"},
        "Emotional Healing & Karuna": {"raga": "Kashmiri Sufi Folk Scale", "base_freq": 135.0, "beat_freq": 7.2, "description": "Chinar Leaf Solace"},
        "High-Energy Peak Performance": {"raga": "Hudka Rhythm Peak", "base_freq": 310.0, "beat_freq": 20.0, "description": "Mountain Vigor"},
        "Kundalini & Spiritual Awakening": {"raga": "Monastery Bell Frequency", "base_freq": 220.0, "beat_freq": 40.0, "description": "High Altitude Resonance"},
        "Panic Attack Grounding": {"raga": "Deep Valley Anchor", "base_freq": 95.0, "beat_freq": 1.0, "description": "Tectonic Stability"},
        "Creativity & Flow State": {"raga": "Pahari Dhun Flow", "base_freq": 240.0, "beat_freq": 10.0, "description": "Stream Flow"},
        "Pain Relief & Physical Relaxation": {"raga": "Flute in the Mist", "base_freq": 110.0, "beat_freq": 0.5, "description": "Pine Forest Softness"},
        "Memory Enhancement & Retention": {"raga": "Himalayan Scholar Pitch", "base_freq": 270.0, "beat_freq": 15.0, "description": "Clear Mountain Focus"}
    },
    "Global Meditation & Ambient Soundscapes": {
        "Anxiety & Stress Relief": {"raga": "432Hz Solfeggio", "base_freq": 144.0, "beat_freq": 6.0, "description": "Universal Harmonic Calm"},
        "Focus & Cognitive Clarity": {"raga": "528Hz DNA Repair Tone", "base_freq": 264.0, "beat_freq": 12.0, "description": "Transformation & Focus"},
        "Sleep & Deep Rest": {"raga": "Delta Theta Delta Drone", "base_freq": 96.0, "beat_freq": 2.0, "description": "Deep Theta Sleep"},
        "Emotional Healing & Karuna": {"raga": "639Hz Relationship Harmony", "base_freq": 159.75, "beat_freq": 7.5, "description": "Heart Connection"},
        "High-Energy Peak Performance": {"raga": "741Hz Intuition Spike", "base_freq": 185.25, "beat_freq": 20.0, "description": "Awakening Expression"},
        "Kundalini & Spiritual Awakening": {"raga": "963Hz Crown Activation", "base_freq": 240.75, "beat_freq": 40.0, "description": "Pure Divine Consciousness"},
        "Panic Attack Grounding": {"raga": "Schumann Resonance (7.83Hz)", "base_freq": 111.0, "beat_freq": 1.0, "description": "Earth Electromagnetic Pulse"},
        "Creativity & Flow State": {"raga": "Alpha Wave Flow Scale", "base_freq": 220.0, "beat_freq": 10.0, "description": "Relaxed Alertness"},
        "Pain Relief & Physical Relaxation": {"raga": "174Hz Natural Anesthetic", "base_freq": 87.0, "beat_freq": 0.5, "description": "Somatic Foundation"},
        "Memory Enhancement & Retention": {"raga": "Gamma Wave Focus Tone", "base_freq": 300.0, "beat_freq": 16.0, "description": "High-Level Cognitive Sync"}
    }
}

class PrecisionAudioEngine:
    def __init__(self, region, mental_state):
        self.sample_rate = 44100
        self.region = region
        self.mental_state = mental_state
        self.config = THERAPY_MATRIX.get(region, list(THERAPY_MATRIX.values())[0])[mental_state]
        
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