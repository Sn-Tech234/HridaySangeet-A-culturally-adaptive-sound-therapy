import threading
import numpy as np
import sounddevice as sd


class AudioEngine:
    def __init__(self, sample_rate=44100):
        self.sample_rate = sample_rate
        self.lock = threading.Lock()
        self.phase = 0

        # Active synthesis parameters (Table 3.4 & Fig. 3.6)
        self.carrier_hz = 130.81
        self.harm_5th = 0.40
        self.harm_oct = 0.25
        self.binaural_enabled = True
        self.binaural_offset = 6.0
        self.pulse_bpm = 72.0

        self.stream = sd.OutputStream(
            samplerate=self.sample_rate,
            channels=2,
            dtype="float32",
            callback=self._audio_callback,
            blocksize=1024
        )
        self.stream.start()

    def update_parameters(self, params):
        with self.lock:
            self.carrier_hz = params["carrier_hz"]
            self.harm_5th = params["harm_5th"]
            self.harm_oct = params["harm_oct"]
            self.binaural_enabled = params["binaural_enabled"]
            self.binaural_offset = params["binaural_offset"]
            self.pulse_bpm = max(45.0, min(150.0, params["pulse_bpm"]))

    def _audio_callback(self, outdata, frames, time_info, status):
        with self.lock:
            f_c = self.carrier_hz
            w5 = self.harm_5th
            wo = self.harm_oct
            bin_on = self.binaural_enabled
            bin_off = self.binaural_offset
            bpm = self.pulse_bpm

        t = (np.arange(frames, dtype=np.float64) + self.phase) / self.sample_rate
        self.phase += frames

        # BPM-driven rhythmic modulation envelope (Fig. 3.6c)
        pulse_freq = bpm / 60.0
        envelope = 0.70 + 0.30 * np.sin(2.0 * np.pi * pulse_freq * t)

        # Left channel: Carrier + Fifth (1.5x) + Octave (2.0x)
        left_wave = (
            1.00 * np.sin(2.0 * np.pi * f_c * t)
            + w5 * np.sin(2.0 * np.pi * (1.5 * f_c) * t)
            + wo * np.sin(2.0 * np.pi * (2.0 * f_c) * t)
        )

        # Right channel: Optional binaural frequency offset (Table 3.4)
        f_right = f_c + bin_off if bin_on else f_c
        right_wave = (
            1.00 * np.sin(2.0 * np.pi * f_right * t)
            + w5 * np.sin(2.0 * np.pi * (1.5 * f_right) * t)
            + wo * np.sin(2.0 * np.pi * (2.0 * f_right) * t)
        )

        # Normalize amplitude to prevent clipping
        norm = 1.0 + w5 + wo
        outdata[:, 0] = (0.25 * envelope * (left_wave / norm)).astype(np.float32)
        outdata[:, 1] = (0.25 * envelope * (right_wave / norm)).astype(np.float32)

    def stop(self):
        try:
            if self.stream.active:
                self.stream.stop()
            self.stream.close()
        except Exception:
            pass