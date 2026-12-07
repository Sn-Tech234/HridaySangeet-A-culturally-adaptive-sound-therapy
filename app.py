import cv2
import numpy as np
import sounddevice as sd
from biometrics import BiometricTracker
from ai_engine import CulturalRagaEngine

engine = CulturalRagaEngine(sample_rate=22050)

# Global Session Controls
current_bpm = 72
selected_mood = "Calm/Relaxed"
selected_state_key = "Maharashtra"

def select_user_preferences():
    global selected_mood, selected_state_key

    print("\n" + "="*70)
    print("      WELCOME TO HRIDAY SANGEET: BIO-ADAPTIVE SOUND THERAPY      ")
    print("="*70)

    # 1. MOOD SELECTION
    print("\n[STEP 1] Select Emotional Target:")
    print("1. Anxious / Stressed (Therapy Mode)")
    print("2. Calm / Relaxed")
    print("3. Focused / Meditative")
    print("4. Happy / Joyful")
    print("5. Energetic / Active")
    
    m_map = {
        "1": "Anxious/Stressed",
        "2": "Calm/Relaxed",
        "3": "Focused/Meditative",
        "4": "Happy/Joyful",
        "5": "Energetic/Active"
    }
    
    m_choice = ""
    while m_choice not in m_map:
        m_choice = input("Enter Choice (1-5): ").strip()
    selected_mood = m_map[m_choice]

    # 2. DETAILED STATE & FOLK/CLASSICAL SELECTION
    all_states = list(engine.regional_styles.keys())
    print("\n[STEP 2] Select Cultural Origin & Style:")
    for idx, state_name in enumerate(all_states, 1):
        style = engine.regional_styles[state_name]["style"]
        print(f"{idx:2d}. {state_name:<25} ({style})")

    s_choice = -1
    while not (1 <= s_choice <= len(all_states)):
        try:
            s_choice = int(input(f"\nEnter State Choice (1-{len(all_states)}): "))
        except ValueError:
            pass

    selected_state_key = all_states[s_choice - 1]

    print("\n" + "="*70)
    print(" CONFIRMED SESSION PROFILE:")
    print(f" • Target Mood       : {selected_mood}")
    print(f" • Region & Style    : {selected_state_key} - {engine.regional_styles[selected_state_key]['style']}")
    print("="*70 + "\n")

def audio_callback(outdata, frames, time_info, status):
    global current_bpm, selected_state_key, selected_mood
    # Dynamically adapts tone/frequency according to live calculated heart rate (BPM)
    audio_data = engine.generate_buffer(
        bpm=current_bpm,
        state_style_key=selected_state_key,
        target_mood=selected_mood,
        num_samples=frames
    )
    outdata[:] = audio_data.reshape(-1, 1)

def run_app():
    global current_bpm
    
    select_user_preferences()

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("[ERROR] Webcam not accessible.")
        return

    face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
    detector = BiometricTracker(buffer_size=160, fps=20)

    print("[INFO] Live monitoring activated. Press 'Q' on the video window to stop.\n")

    with sd.OutputStream(channels=1, samplerate=22050, blocksize=2048, callback=audio_callback):
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = face_cascade.detectMultiScale(gray, 1.3, 5)

            status_msg = "Searching Face..."
            for (x, y, w, h) in faces:
                cv2.rectangle(frame, (x, y), (x + w, y + h), (255, 0, 0), 2)
                
                roi = frame[y:y+h, x:x+w]
                bpm_val, status_msg, fh_coords = detector.process_frame(roi, (x, y, w, h))
                
                if isinstance(bpm_val, (int, float)) and bpm_val > 0:
                    current_bpm = float(bpm_val)

                if fh_coords:
                    fx, fy, fw, fh = fh_coords
                    cv2.rectangle(frame, (fx, fy), (fx + fw, fy + fh), (0, 255, 0), 2)
                    cv2.putText(frame, "Forehead rPPG Region", (fx, fy - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 0), 1)

            # LIVE MONITORING DISPLAY
            cv2.putText(frame, f"rPPG Estimated Heart Rate: {int(current_bpm)} BPM", (20, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 255, 0), 2)
            cv2.putText(frame, f"State/Style: {selected_state_key}", (20, 65), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 0), 2)
            cv2.putText(frame, f"Therapy Target: {selected_mood}", (20, 95), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1)
            cv2.putText(frame, f"Adaptive Status: {status_msg}", (20, 125), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)

            cv2.imshow("HridaySangeet - Real-time Bio-Adaptive Sound Therapy", frame)

            key = cv2.waitKey(1) & 0xFF
            if key in (ord('q'), ord('Q')):
                break

    cap.release()
    cv2.destroyAllWindows()
    print("[INFO] Sound therapy session completed.")

if __name__ == "__main__":
    run_app()