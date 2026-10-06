import numpy as np

class CulturalRagaEngine:
    def __init__(self, sample_rate=22050):
        self.sample_rate = sample_rate
        self.phase = 0.0
        
        # FULL INDIAN REGIONAL MUSIC MAPPING
        self.regional_styles = {
            # NORTH INDIA
            "Punjab": {"scale": [261.63, 293.66, 329.63, 392.00, 440.00], "style": "Bhangra / Giddha / Jugni"},
            "Rajasthan": {"scale": [261.63, 277.18, 329.63, 349.23, 392.00, 415.30, 493.88], "style": "Maand / Manganiyar / Langa"},
            "Uttar Pradesh": {"scale": [261.63, 293.66, 329.63, 349.23, 392.00, 440.00], "style": "Rasa Lila / Kajri / Chaiti"},
            "Kashmir": {"scale": [261.63, 277.18, 311.13, 349.23, 392.00, 415.30], "style": "Sufiana Kalam / Rouf"},
            "Himachal Pradesh": {"scale": [261.63, 293.66, 329.63, 392.00, 440.00], "style": "Nati Folk Songs"},
            "Uttarakhand": {"scale": [261.63, 293.66, 349.23, 392.00, 440.00], "style": "Choliya / Jhora"},
            
            # SOUTH INDIA
            "Tamil Nadu": {"scale": [261.63, 277.18, 329.63, 392.00, 415.30], "style": "Carnatic (Mayamalavagowla) / Parai Attam"},
            "Kerala": {"scale": [261.63, 293.66, 329.63, 392.00, 440.00], "style": "Sopana Sangeetham / Chenda Melam"},
            "Karnataka": {"scale": [261.63, 293.66, 329.63, 349.23, 392.00, 440.00, 493.88], "style": "Carnatic Classical / Dollu Kunitha"},
            "Andhra Pradesh / Telangana": {"scale": [261.63, 293.66, 329.63, 392.00, 440.00], "style": "Annamayya Sankirtanas / Burrakatha"},

            # WEST INDIA
            "Maharashtra": {"scale": [261.63, 293.66, 329.63, 349.23, 392.00, 440.00], "style": "Abhang / Natya Sangeet / Lavani / Povada"},
            "Gujarat": {"scale": [261.63, 293.66, 329.63, 392.00, 440.00], "style": "Garba / Raas / Sugam Sangeet"},
            "Goa": {"scale": [261.63, 293.66, 329.63, 349.23, 392.00, 440.00, 493.88], "style": "Mando / Dulpod / Fugdi"},

            # EAST & NORTH-EAST INDIA
            "Assam": {"scale": [261.63, 293.66, 329.63, 392.00, 440.00], "style": "Bihu / Borgeet / Zikir"},
            "West Bengal": {"scale": [261.63, 293.66, 329.63, 349.23, 392.00, 440.00], "style": "Rabindra Sangeet / Baul / Bhatiali"},
            "Odisha": {"scale": [261.63, 277.18, 329.63, 392.00, 415.30], "style": "Odissi Classical / Sambalpuri Folk"},
            "Nagaland": {"scale": [261.63, 293.66, 349.23, 392.00], "style": "Zeliang / Heliam Folk Songs"},
            "Meghalaya": {"scale": [261.63, 293.66, 329.63, 392.00], "style": "Khasi & Garo Folk Melodies"},
            "Mizoram": {"scale": [261.63, 293.66, 329.63, 392.00, 440.00], "style": "Cheraw - Bamboo Dance Songs"},
            "Manipur": {"scale": [261.63, 293.66, 329.63, 392.00, 440.00], "style": "Pung Cholom / Khongjom Parva"},
            "Arunachal Pradesh": {"scale": [261.63, 293.66, 349.23, 392.00], "style": "Ja-Jin-Ja / Buiya Folk"},

            # CENTRAL INDIA
            "Madhya Pradesh": {"scale": [261.63, 293.66, 329.63, 349.23, 392.00], "style": "Dhrupad / Bundelkhandi Folk"},
            "Chhattisgarh": {"scale": [261.63, 293.66, 329.63, 392.00, 440.00], "style": "Pandavani / Panthi / Raut Nacha"}
        }

    def generate_buffer(self, bpm, state_style_key, target_mood, num_samples):
        """
        Dynamically adjusts sound frequencies, tempo, and resonance based on live BPM and detected mood updates.
        """
        style_data = self.regional_styles.get(state_style_key, self.regional_styles["Maharashtra"])
        scale = style_data["scale"]

        # REAL-TIME DYNAMIC FREQUENCY SHIFT BASED ON BIOMETRICS
        # Normal relaxed baseline BPM = 65-75. Higher BPM/stress lowers target frequency to soothe user.
        bpm_factor = np.clip(bpm / 72.0, 0.7, 1.5)
        
        if "Anxious" in target_mood or "Stressed" in target_mood:
            # Calming Mode: Lowers fundamental frequency progressively as user relaxes
            base_freq = scale[0] * (1.2 / bpm_factor)  
            smooth_decay = 0.5
        elif "Happy" in target_mood or "Active" in target_mood:
            base_freq = scale[2] * bpm_factor
            smooth_decay = 0.8
        else: # Calm / Meditative
            base_freq = scale[1] / (bpm_factor * 0.9)
            smooth_decay = 0.3

        # Generate audio buffer
        t = (np.arange(num_samples) + self.phase) / self.sample_rate
        self.phase += num_samples

        # Multi-harmonic binaural synthesis for sound therapy
        fundamental = np.sin(2 * np.pi * base_freq * t)
        harmonic_1 = 0.4 * np.sin(2 * np.pi * (base_freq * 1.5) * t)
        harmonic_2 = 0.2 * np.sin(2 * np.pi * (base_freq * 2.0) * t)

        audio_signal = (fundamental + harmonic_1 + harmonic_2) * smooth_decay
        
        # Soft envelope to prevent audio clipping clicks
        audio_signal = np.clip(audio_signal, -0.8, 0.8)
        return audio_signal.astype(np.float32)