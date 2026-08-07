import datetime
import requests

HF_API_TOKEN = "YOUR_HUGGINGFACE_API_TOKEN_HERE"  
API_URL = "https://api-inference.huggingface.co/models/facebook/musicgen-small"
headers = {"Authorization": f"Bearer {HF_API_TOKEN}"}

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

def request_generative_audio(prompt_string):
    if HF_API_TOKEN == "YOUR_HUGGINGFACE_API_TOKEN_HERE":
        return None  
        
    try:
        response = requests.post(API_URL, headers=headers, json={"inputs": prompt_string}, timeout=45)
        if response.status_code == 200:
            return response.content
    except Exception as e:
        print(f"Cloud Connection Failure: {e}")
    return None
