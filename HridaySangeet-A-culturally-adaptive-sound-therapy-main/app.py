import gradio as gr
import cv2
import numpy as np

from biometrics import BiometricTracker
from ai_engine import (
    compute_ragachikitsa_matrix,
    request_generative_audio
)


# ============================================================
# GLOBAL BIOMETRIC TRACKER
# ============================================================

tracker = BiometricTracker(
    buffer_size=300,
    fps=30
)


# ============================================================
# AUDIO CACHE
# ============================================================

last_prompt = None
last_raga = None
cached_audio = None


# ============================================================
# PROCESS LIVE CAMERA FRAME
# ============================================================

def process_stream(frame, regional_style, user_mood):

    global last_prompt
    global last_raga
    global cached_audio

    # --------------------------------------------------------
    # Camera check
    # --------------------------------------------------------

    if frame is None:
        return (
            None,
            "⚠️ Camera feed not detected.",
            0,
            cached_audio
        )

    # --------------------------------------------------------
    # 1. Process incoming webcam frame
    # --------------------------------------------------------

    green_val, annotated_frame = tracker.process_frame(frame)

    # --------------------------------------------------------
    # 2. Calculate live BPM
    # --------------------------------------------------------

    current_bpm = tracker.calculate_bpm()

    buffer_len = len(tracker.green_buffer)

    # --------------------------------------------------------
    # 3. Calculate Raga Decision Matrix
    # --------------------------------------------------------

    prompt, targeted_raga = compute_ragachikitsa_matrix(
        current_bpm,
        regional_style,
        user_mood
    )

    # --------------------------------------------------------
    # 4. Generate audio ONLY when decision changes
    # --------------------------------------------------------
    #
    # DO NOT generate audio on every webcam frame.
    #
    # Webcam can send many frames per second.
    # Generating audio every frame will block the stream.
    # --------------------------------------------------------

    if current_bpm > 0:

        if (
            prompt != last_prompt or
            targeted_raga != last_raga
        ):

            try:

                print(
                    f"Generating new audio for: "
                    f"{targeted_raga}"
                )

                cached_audio = request_generative_audio(
                    prompt
                )

                last_prompt = prompt
                last_raga = targeted_raga

            except Exception as e:

                print(
                    "Audio generation error:",
                    e
                )

    # --------------------------------------------------------
    # 5. Determine processing status
    # --------------------------------------------------------

    if buffer_len < 100:

        processing_status = (
            "BUILDING BASELINE "
            "(Keep head still ~3-5 sec)"
        )

    elif current_bpm <= 0:

        processing_status = (
            "ANALYZING PULSE SIGNAL..."
        )

    else:

        processing_status = (
            "CALCULATING LIVE BPM..."
        )

    # --------------------------------------------------------
    # 6. Status console
    # --------------------------------------------------------

    status_log = (
        f"🟢 BIO-ADAPTIVE STREAMING ACTIVE\n"
        f"----------------------------------------\n"
        f"• Buffer State        : "
        f"{buffer_len}/300 frames captured\n"
        f"• Processing Status   : "
        f"{processing_status}\n"
        f"• Detected Pulse Rate : "
        f"{current_bpm} BPM\n"
        f"• Target Raga Scale   : "
        f"{targeted_raga}\n"
        f"• Generated Prompt    : "
        f"{prompt}\n"
        f"----------------------------------------"
    )

    # --------------------------------------------------------
    # 7. Return values to Gradio
    # --------------------------------------------------------

    return (
        annotated_frame,
        status_log,
        current_bpm,
        cached_audio
    )


# ============================================================
# RESET TRACKER
# ============================================================

def reset_tracker():

    global last_prompt
    global last_raga
    global cached_audio

    tracker.reset()

    last_prompt = None
    last_raga = None
    cached_audio = None

    return (
        "Tracker reset. Please keep your face inside "
        "the camera frame for a few seconds.",
        0
    )


# ============================================================
# GRADIO UI
# ============================================================

with gr.Blocks(
    title="HridaySangeet Live Biometrics"
) as demo:

    gr.Markdown(
        """
        # 🎵 HridaySangeet
        ## Live rPPG Biometric Stream

        Keep your face steady and make sure your forehead
        is visible to the camera.
        """
    )

    with gr.Row():

        # ====================================================
        # LEFT COLUMN
        # ====================================================

        with gr.Column():

            webcam_feed = gr.Image(
                sources=["webcam"],
                streaming=True,
                type="numpy",
                label="Live Camera Stream"
            )

            style_opt = gr.Dropdown(
                choices=[
                    "Northern Classical",
                    "Southern Classical"
                ],
                value="Northern Classical",
                label="Aesthetic"
            )

            mood_opt = gr.Dropdown(
                choices=[
                    "Overwhelmed",
                    "Restless"
                ],
                value="Overwhelmed",
                label="State"
            )

            reset_button = gr.Button(
                "🔄 Reset Biometric Tracker"
            )

        # ====================================================
        # RIGHT COLUMN
        # ====================================================

        with gr.Column():

            annotated_output = gr.Image(
                label=(
                    "Live Tracking "
                    "(Blue: Face | Green: Forehead ROI)"
                )
            )

            live_bpm = gr.Number(
                label="❤️ Calculated Heart Rate (BPM)",
                value=0
            )

            status_console = gr.Textbox(
                label="System Console Logs",
                lines=8
            )

            audio_output = gr.Audio(
                label="🎵 Therapeutic Soundscape",
                type="numpy"
            )

    # ========================================================
    # CAMERA STREAM EVENT
    # ========================================================

    webcam_feed.stream(
        fn=process_stream,
        inputs=[
            webcam_feed,
            style_opt,
            mood_opt
        ],
        outputs=[
            annotated_output,
            status_console,
            live_bpm,
            audio_output
        ],
        show_progress="hidden"
    )

    # ========================================================
    # RESET BUTTON
    # ========================================================

    reset_button.click(
        fn=reset_tracker,
        inputs=[],
        outputs=[
            status_console,
            live_bpm
        ]
    )


# ============================================================
# START APPLICATION
# ============================================================

if __name__ == "__main__":

    demo.launch()