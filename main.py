import streamlit as st
import requests
import os
import pyttsx3
import pythoncom
from dotenv import load_dotenv

# =========================
# LOAD ENV VARIABLES
# =========================
load_dotenv()
HF_API_KEY = os.getenv("HF_API_KEY", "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")  # Put your key here if not in .env

# =========================
# CONFIG
# =========================
st.set_page_config(page_title="EchoVerse - AI Audiobook", layout="wide")

# Models
TEXT_REWRITE_MODEL = "facebook/blenderbot-400M-distill"
TTS_MODEL_HF = "suno/bark-small"


# =========================
# FUNCTIONS
# =========================
def rewrite_text(original_text, tone):
    """Rewrite text with selected tone using Hugging Face model."""
    headers = {"Authorization": f"Bearer {HF_API_KEY}"}
    prompt = f"Rewrite the following text in a {tone} tone:\n\n{original_text}"
    response = requests.post(
        f"https://api-inference.huggingface.co/models/{TEXT_REWRITE_MODEL}",
        headers=headers,
        json={"inputs": prompt}
    )
    if response.status_code == 200:
        try:
            return response.json()[0]["generated_text"]
        except (KeyError, IndexError):
            return original_text
    else:
        st.error(f"Text rewrite failed: {response.text}")
        return original_text


def generate_tts_audio_local(text, voice_id=0):
    """Generate audio using local pyttsx3 TTS."""
    try:
        pythoncom.CoInitialize()  # ✅ Fix for COM initialization issue on Windows
        engine = pyttsx3.init()
        voices = engine.getProperty("voices")
        if voice_id < len(voices):
            engine.setProperty("voice", voices[voice_id].id)
        engine.setProperty("rate", 150)

        temp_audio_path = "temp_audio.mp3"
        engine.save_to_file(text, temp_audio_path)
        engine.runAndWait()

        with open(temp_audio_path, "rb") as f:
            audio_data = f.read()

        os.remove(temp_audio_path)
        return audio_data
    except Exception as e:
        st.warning(f"Local TTS failed: {e}")
        return None


def generate_tts_audio_hf(text):
    """Generate audio using Hugging Face TTS model."""
    headers = {"Authorization": f"Bearer {HF_API_KEY}"}
    st.write(f"Generating TTS using HF model: {TTS_MODEL_HF}...")
    response = requests.post(
        f"https://api-inference.huggingface.co/models/{TTS_MODEL_HF}",
        headers=headers,
        json={"inputs": text}
    )
    if response.status_code == 200 and response.headers.get("content-type", "").startswith("audio/"):
        return response.content
    else:
        st.error(f"TTS failed on Hugging Face: {response.status_code} — {response.text}")
        return None


# =========================
# UI
# =========================
st.title("🎧 EchoVerse - AI Audiobook Generator")
st.markdown("Transform your text into expressive, downloadable audiobooks.")

col1, col2 = st.columns(2)

with col1:
    uploaded_file = st.file_uploader("📂 Upload a .txt file", type=["txt"])
    input_text = ""
    if uploaded_file is not None:
        input_text = uploaded_file.read().decode("utf-8")
    else:
        input_text = st.text_area("✍ Or paste your text here", height=300)

with col2:
    tone = st.selectbox("🎭 Select Narrative Tone", ["Neutral", "Suspenseful", "Inspiring", "Formal", "Casual"])
    voice_style = st.selectbox("🎙 Select Voice Style", ["Default", "Lisa", "Michael", "Kate"])  # Placeholder
    voice_index = 0  # Default to first voice

if st.button("✨ Rewrite & Generate Audiobook"):
    if not input_text.strip():
        st.error("Please upload or enter some text.")
    else:
        with st.spinner("Rewriting text..."):
            rewritten = rewrite_text(input_text, tone)

        st.subheader("📝 Original vs Rewritten Text")
        colA, colB = st.columns(2)
        with colA:
            st.text_area("Original Text", input_text, height=300)
        with colB:
            st.text_area("Rewritten Text", rewritten, height=300)

        with st.spinner("🎶 Generating audio..."):
            # Try local TTS first
            audio_bytes = generate_tts_audio_local(rewritten, voice_id=voice_index)
            if not audio_bytes:
                # Fall back to Hugging Face TTS
                audio_bytes = generate_tts_audio_hf(rewritten)

            if audio_bytes:
                st.audio(audio_bytes, format="audio/mp3")
                st.download_button(
                    label="💾 Download MP3",
                    data=audio_bytes,
                    file_name="audiobook.mp3",
                    mime="audio/mpeg"
                )

st.markdown("---")
st.caption("EchoVerse © 2025 | Powered by Hugging Face + Local TTS")
