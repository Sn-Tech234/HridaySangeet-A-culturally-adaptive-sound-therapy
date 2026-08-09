import datetime
import time
import requests
import os
from dotenv import load_dotenv
load_dotenv()

HF_API_TOKEN = os.getenv("HF_API_TOKEN")
API_URL = "https://api-inference.huggingface.co/models/facebook/musicgen-small"
headers = {"Authorization": f"Bearer {HF_API_TOKEN}"} if HF_API_TOKEN else {}


def compute_ragachikitsa_matrix(bpm, style, mood):
    hour = datetime.datetime.now().hour
    prahar = "Morning" if 5 <= hour < 12 else "Afternoon" if 12 <= hour < 17 else "Evening"

    if bpm > 85 or bpm == 0:
        state, tempo, rules = "High_Stress", "slow vilambit tempo, 60 BPM", "deeply calming and therapeutic sound design"
    else:
        state, tempo, rules = "Fatigued", "medium drut tempo, 85 BPM", "uplifting scale progressions and sharp notes"

    raga_db = {
        "Morning": {"High_Stress": "Raga Ahir Bhairav (soothing Bansuri flute)", "Fatigued": "Raga Bilawal (bright Sitar plucking)"},
        "Afternoon": {"High_Stress": "Raga Shuddha Sarang (gentle Sarangi drone)", "Fatigued": "Raga Bhimpalasi (warm Santoor strokes)"},
        "Evening": {"High_Stress": "Raga Yaman (serene Veena strings)", "Fatigued": "Raga Bageshri (mellow atmospheric flute)"}
    }

    selected_framework = raga_db[prahar][state]
    prompt = (
        f"A high-fidelity ambient therapeutic loop based on {selected_framework}. "
        f"Using {tempo}, {rules}. Tailored to counteract feeling {mood} using a {style} structural layer. "
        f"Organic classical instruments, smooth sustaining textures, strictly no modern electronic drum loops."
    )
    return prompt, selected_framework


def request_generative_audio(prompt_string, max_wait_seconds=90, poll_interval=5):
    """
    Calls the HF Inference API for MusicGen. Returns audio bytes on success,
    or None on failure (reason is printed for debugging).

    Handles the common HF cold-start case: a 503 with "estimated_time" means
    the model is loading, not that the request failed — worth waiting on
    rather than giving up on the first response.
    """
    if not HF_API_TOKEN:
        print("HF_API_TOKEN is not set (check your .env file) — skipping cloud audio generation.")
        return None

    payload = {"inputs": prompt_string, "options": {"wait_for_model": True}}
    deadline = time.time() + max_wait_seconds

    while time.time() < deadline:
        try:
            response = requests.post(API_URL, headers=headers, json=payload, timeout=60)
        except requests.exceptions.Timeout:
            print("HF Inference API request timed out.")
            return None
        except Exception as e:
            print(f"Cloud connection failure: {e}")
            return None

        if response.status_code == 200:
            return response.content

        if response.status_code == 503:
            # Model is still loading on HF's side — back off and retry within the deadline.
            try:
                wait_hint = response.json().get("estimated_time", poll_interval)
            except Exception:
                wait_hint = poll_interval
            print(f"Model loading on Hugging Face (~{wait_hint:.0f}s) — retrying...")
            time.sleep(min(wait_hint, poll_interval * 2))
            continue

        if response.status_code == 401:
            print("HF Inference API rejected the token (401) — check HF_API_TOKEN.")
            return None

        if response.status_code == 429:
            print("HF Inference API rate limit hit (429).")
            return None

        # Any other error — log the body so failures are debuggable instead of silent.
        print(f"HF Inference API error {response.status_code}: {response.text[:300]}")
        return None

    print("Gave up waiting for the model to finish loading.")
    return None