import gradio as gr
import cv2
from biometrics import BiometricTracker
from ai_engine import compute_ragachikitsa_matrix, request_generative_audio

tracker = BiometricTracker()

def run_biometric_sample(video_input, regional_style, user_mood):
    if video_input is None:
        return None, "🔴 Video frame stream disconnected.", 0
        
    frame = cv2.imread(video_input)
    if frame is None:
        return None, "🔴 Error reading webcam capture image frame.", 0

    _, processed_frame = tracker.process_frame(frame)
    current_bpm = tracker.calculate_bpm()
    
    preview_img_path = "live_face_roi.jpg"
    cv2.imwrite(preview_img_path, processed_frame)
    
    prompt, targeted_raga = compute_ragachikitsa_matrix(current_bpm, regional_style, user_mood)
    
    audio_bytes = request_generative_audio(prompt)
    output_audio_path = "therapy_session_loop.wav"
    
    if audio_bytes:
        with open(output_audio_path, "wb") as f:
            f.write(audio_bytes)
        status_log = f"🟢 Success!\n[Biometrics]: {current_bpm if current_bpm > 0 else 'Stabilizing...'} BPM\n[Raga Engine]: Locked onto {targeted_raga}\n[Prompt]: {prompt}"
    else:
        output_audio_path = None
        status_log = f"🟢 Stage 1 Framework Active.\n[Biometrics Input]: {current_bpm if current_bpm > 0 else 'Calculating baseline...'} BPM\n[Raga Selection Matrix]: Locked onto {targeted_raga}\n[Compiled Prompt]: {prompt}"

    return preview_img_path, status_log, current_bpm

with gr.Blocks(title="HridaySangeet App Platform") as demo:
    gr.Markdown("# 🎵 HridaySangeet Dashboard")
    gr.Markdown("### Bio-Adaptive Sound Therapeutics Using Contactless rPPG and Generative AI")
    
    with gr.Row():
        with gr.Column():
            webcam_feed = gr.Image(sources=["webcam"], type="filepath", label="Live Biometric Capture Window")
            style_opt = gr.Dropdown(choices=["Northern Classical", "Southern Classical", "Western Devotional", "Eastern Folk"], value="Northern Classical", label="Regional Flavor")
            mood_opt = gr.Dropdown(choices=["Anxious & Restless", "Overwhelmed", "Mentally Fatigued"], value="Overwhelmed", label="Subjective Mood Check")
            trigger_btn = gr.Button("Initialize Bio-Adaptive Session", variant="primary")
            
        with gr.Column():
            roi_preview = gr.Image(label="Isolating Forehead Blood Volume Pulse ROI Zone")
            live_bpm_display = gr.Number(label="Live Heart Rate (BPM Output)", value=0)
            audio_playback = gr.Audio(label="AI Synthesized Raga Healing Loop", type="filepath")
            console_logs = gr.Textbox(label="System Architecture Decision Logs", lines=6)
            
    trigger_btn.click(
        fn=run_biometric_sample,
        inputs=[webcam_feed, style_opt, mood_opt],
        outputs=[roi_preview, console_logs, live_bpm_display]
    )

if __name__ == "__main__":
    demo.launch()
