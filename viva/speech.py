"""
Modular Speech Services for AI Viva (Piper TTS + faster-whisper STT).
Uses local open-source engines when models are configured, with clean
fallback signaling to the browser's built-in Web Speech API so the Viva
module works out-of-the-box for every student without paid APIs.
"""
import io
import os
import tempfile
import wave
from django.conf import settings


def synthesize_speech_piper(text: str) -> bytes | None:
    """
    Attempt local TTS synthesis using piper-tts if PIPER_MODEL_PATH is configured.
    Returns WAV bytes on success, or None to fall back to browser Web Speech TTS.
    """
    model_path = getattr(settings, 'PIPER_MODEL_PATH', '')
    if not model_path or not os.path.exists(model_path):
        return None
    try:
        from piper.voice import PiperVoice
        voice = PiperVoice.load(model_path)
        buf = io.BytesIO()
        with wave.open(buf, 'wb') as wav_file:
            voice.synthesize(text, wav_file)
        return buf.getvalue()
    except Exception:
        return None


def transcribe_audio_whisper(audio_file) -> str | None:
    """
    Attempt local STT transcription using faster-whisper if installed.
    Returns transcript string on success, or None if unavailable.
    """
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        return None

    model_size = getattr(settings, 'WHISPER_MODEL_SIZE', 'base')
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix='.webm') as tmp:
            for chunk in audio_file.chunks():
                tmp.write(chunk)
            tmp_path = tmp.name

        model = WhisperModel(model_size, device='cpu', compute_type='int8')
        segments, _ = model.transcribe(tmp_path, beam_size=1)
        transcript = ' '.join(seg.text.strip() for seg in segments).strip()
        return transcript
    except Exception:
        return None
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass
