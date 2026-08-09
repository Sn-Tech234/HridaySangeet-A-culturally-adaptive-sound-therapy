import gradio as gr
import cv2
import numpy as np
from biometrics import BiometricTracker
from ai_engine import compute_ragachikitsa_matrix, request_generative_audio

tracker = BiometricTracker()

def process_stream(frame, regional_style, user_mood):
    if frame is None:
        return None, "⚠️ Camera feed not detected.", 0, None

    # 1. Process incoming webcam frame
    green_val, annotated_frame = tracker.process_frame(frame)
    
    # 2. Compute BPM from buffer
    current_bpm = tracker.calculate_bpm()
    buffer_len = len(tracker.green_buffer)

    # 3. Decision Matrix
    prompt, targeted_raga = compute_ragachikitsa_matrix(current_bpm, regional_style, user_mood)
    
    # Generate audio once baseline BPM is established (>0)
    audio_bytes = None
    if current_bpm > 0:
        audio_bytes = request_generative_audio(prompt)

    # Status Logs
    status_log = (
        f"🟢 BIO-ADAPTIVE STREAMING ACTIVE\n"
        f"----------------------------------------\n"
        f"• Buffer State        : {buffer_len}/300 frames captured\n"
        f"• Processing Status   : {'CALCULATING LIVE BPM...' if current_bpm > 0 else 'BUILDING BASELINE (Keep head still ~5 sec)'}\n"
        f"• Detected Pulse Rate : {current_bpm} BPM\n"
        f"• Target Raga Scale   : {targeted_raga}\n"
        f"• Generated Prompt    : {prompt}\n"
        f"----------------------------------------"
    )

    return annotated_frame, status_log, current_bpm, audio_bytes

with gr.Blocks(title="HridaySangeet Live Biometrics") as demo:
    gr.Markdown("# 🎵 HridaySangeet - Live rPPG Biometric Stream")
    
    with gr.Row():
        with gr.Column():
            # STREAMING WEBCAM INPUT
            webcam_feed = gr.Image(sources=["webcam"], streaming=True, type="numpy", label="Live Camera Stream")
            style_opt = gr.Dropdown(choices=["Northern Classical", "Southern Classical"], value="Northern Classical", label="Aesthetic")
            mood_opt = gr.Dropdown(choices=["Overwhelmed", "Restless"], value="Overwhelmed", label="State")
        
        with gr.Column():
            annotated_output = gr.Image(label="Live Tracking (Blue: Face | Green: Forehead ROI)")
            live_bpm = gr.Number(label="Calculated Heart Rate (BPM)", value=0)
            status_console = gr.Textbox(label="System Console Logs", lines=6)
            audio_output = gr.Audio(label="Therapeutic Soundscape", type="numpy")

    # Connect stream event
    webcam_feed.stream(
        fn=process_stream,
        inputs=[webcam_feed, style_opt, mood_opt],
        outputs=[annotated_output, status_console, live_bpm, audio_output]
    )

if __name__ == "__main__":
    demo.launch()