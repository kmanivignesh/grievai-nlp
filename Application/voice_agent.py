"""
voice_agent.py
--------------
Multilingual voice agent for GrievAI with Indian language support.

Supported Languages:
  - Hindi (hi-IN)
  - English (en-IN)
  - Tamil (ta-IN)
  - Telugu (te-IN)
  - Bengali (bn-IN)
  - Marathi (mr-IN)
  - Gujarati (gu-IN)
  - Kannada (kn-IN)
  - Malayalam (ml-IN)
  - Punjabi (pa-IN)

Features:
  1. Speech-to-Text (STT) — Google Speech Recognition / Whisper
  2. Text translation — Indian languages ↔ English
  3. RAG-powered response generation
  4. Text-to-Speech (TTS) — gTTS / Azure TTS

Architecture:
  User (Hindi audio) → STT → Hindi text → Translate to English
  → RAG pipeline → English response → Translate to Hindi → TTS → Hindi audio

Dependencies:
  pip install SpeechRecognition pyaudio gtts pydub googletrans==4.0.0rc1
  pip install openai-whisper  (optional, for offline STT)
"""

import os
import sys
import json
from typing import Optional, Tuple
from dataclasses import dataclass

os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["HF_DATASETS_OFFLINE"] = "1"

_APP_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _APP_DIR)

from rag.generator import draft_response
from rag.retriever import retrieve_combined


# ── Supported languages ──────────────────────────────────────────────────────

SUPPORTED_LANGUAGES = {
    "en": "English (India)",
    "hi": "Hindi",
    "ta": "Tamil",
    "te": "Telugu",
    "bn": "Bengali",
    "mr": "Marathi",
    "gu": "Gujarati",
    "kn": "Kannada",
    "ml": "Malayalam",
    "pa": "Punjabi",
}

LANG_CODES_GOOGLE = {
    "en": "en-IN",
    "hi": "hi-IN",
    "ta": "ta-IN",
    "te": "te-IN",
    "bn": "bn-IN",
    "mr": "mr-IN",
    "gu": "gu-IN",
    "kn": "kn-IN",
    "ml": "ml-IN",
    "pa": "pa-IN",
}


# ── Result dataclass ─────────────────────────────────────────────────────────

@dataclass
class VoiceAgentResult:
    user_audio_path: str
    detected_text: str
    detected_language: str
    translated_to_english: str
    rag_response_english: str
    rag_response_translated: str
    response_audio_path: str
    provider: str
    error: Optional[str] = None


# ── Speech-to-Text ───────────────────────────────────────────────────────────

def speech_to_text_google(audio_path: str, language: str = "hi") -> Tuple[str, str]:
    """
    Transcribe audio using Google Speech Recognition (free, requires internet).
    Returns (transcribed_text, detected_language).
    """
    try:
        import speech_recognition as sr
        
        recognizer = sr.Recognizer()
        
        with sr.AudioFile(audio_path) as source:
            audio_data = recognizer.record(source)
        
        lang_code = LANG_CODES_GOOGLE.get(language, "en-IN")
        
        # Google Speech Recognition supports auto-detection if language="en-US"
        # For Indian languages, specify exact code
        text = recognizer.recognize_google(audio_data, language=lang_code)
        
        print(f"[VoiceAgent] STT (Google): '{text}' (lang={language})")
        return text, language
    
    except sr.UnknownValueError:
        print("[VoiceAgent] Google STT could not understand audio")
        return "", language
    except sr.RequestError as e:
        print(f"[VoiceAgent] Google STT request failed: {e}")
        return "", language
    except ImportError:
        print("[VoiceAgent] SpeechRecognition not installed.")
        print("             Install with: pip install SpeechRecognition pyaudio")
        return "", language
    except Exception as e:
        print(f"[VoiceAgent] STT failed: {e}")
        return "", language


def speech_to_text_whisper(audio_path: str, language: str = "hi") -> Tuple[str, str]:
    """
    Transcribe audio using OpenAI Whisper (offline, GPU recommended).
    """
    try:
        import whisper
        
        # Load model (small = 244MB, base = 74MB, tiny = 39MB)
        # For production, use 'small' or 'medium'
        model = whisper.load_model("base")
        
        result = model.transcribe(audio_path, language=language)
        text = result["text"]
        detected_lang = result.get("language", language)
        
        print(f"[VoiceAgent] STT (Whisper): '{text}' (detected={detected_lang})")
        return text, detected_lang
    
    except ImportError:
        print("[VoiceAgent] Whisper not installed.")
        print("             Install with: pip install openai-whisper")
        return "", language
    except Exception as e:
        print(f"[VoiceAgent] Whisper STT failed: {e}")
        return "", language


# ── Translation ──────────────────────────────────────────────────────────────

def translate_text(text: str, source_lang: str, target_lang: str) -> str:
    """
    Translate text between languages using Google Translate (free).
    For production, use Google Cloud Translation API or Azure Translator.
    """
    if source_lang == target_lang:
        return text
    
    try:
        from googletrans import Translator
        
        translator = Translator()
        result = translator.translate(text, src=source_lang, dest=target_lang)
        
        translated = result.text
        print(f"[VoiceAgent] Translated ({source_lang}→{target_lang}): '{translated[:80]}...'")
        return translated
    
    except ImportError:
        print("[VoiceAgent] googletrans not installed.")
        print("             Install with: pip install googletrans==4.0.0rc1")
        return text  # Return original if translation fails
    except Exception as e:
        print(f"[VoiceAgent] Translation failed: {e}")
        return text


# ── Text-to-Speech ───────────────────────────────────────────────────────────

def text_to_speech_gtts(text: str, language: str, output_path: str) -> bool:
    """
    Convert text to speech using Google Text-to-Speech (free, requires internet).
    """
    try:
        from gtts import gTTS
        
        lang_code = LANG_CODES_GOOGLE.get(language, "en-IN").split("-")[0]  # en-IN → en
        
        tts = gTTS(text=text, lang=lang_code, slow=False)
        tts.save(output_path)
        
        print(f"[VoiceAgent] TTS saved to {output_path}")
        return True
    
    except ImportError:
        print("[VoiceAgent] gTTS not installed.")
        print("             Install with: pip install gtts")
        return False
    except Exception as e:
        print(f"[VoiceAgent] TTS failed: {e}")
        return False


def text_to_speech_azure(text: str, language: str, output_path: str) -> bool:
    """
    Convert text to speech using Azure Cognitive Services (paid, high quality).
    Requires AZURE_SPEECH_KEY and AZURE_SPEECH_REGION in .env file.
    """
    try:
        import azure.cognitiveservices.speech as speechsdk
        
        speech_key = os.getenv("AZURE_SPEECH_KEY")
        service_region = os.getenv("AZURE_SPEECH_REGION", "centralindia")
        
        if not speech_key:
            print("[VoiceAgent] Azure TTS requires AZURE_SPEECH_KEY in .env")
            return False
        
        speech_config = speechsdk.SpeechConfig(subscription=speech_key, region=service_region)
        
        # Voice names for Indian languages
        voice_map = {
            "hi": "hi-IN-SwaraNeural",
            "en": "en-IN-NeerjaNeural",
            "ta": "ta-IN-PallaviNeural",
            "te": "te-IN-ShrutiNeural",
            "bn": "bn-IN-TanishaaNeural",
            "mr": "mr-IN-AarohiNeural",
            "gu": "gu-IN-DhwaniNeural",
            "kn": "kn-IN-SapnaNeural",
            "ml": "ml-IN-SobhanaNeural",
            "pa": "pa-IN-GurpreetNeural",
        }
        
        speech_config.speech_synthesis_voice_name = voice_map.get(language, "en-IN-NeerjaNeural")
        audio_config = speechsdk.audio.AudioOutputConfig(filename=output_path)
        
        synthesizer = speechsdk.SpeechSynthesizer(speech_config=speech_config, audio_config=audio_config)
        result = synthesizer.speak_text_async(text).get()
        
        if result.reason == speechsdk.ResultReason.SynthesizingAudioCompleted:
            print(f"[VoiceAgent] Azure TTS saved to {output_path}")
            return True
        else:
            print(f"[VoiceAgent] Azure TTS failed: {result.reason}")
            return False
    
    except ImportError:
        print("[VoiceAgent] Azure Speech SDK not installed.")
        print("             Install with: pip install azure-cognitiveservices-speech")
        return False
    except Exception as e:
        print(f"[VoiceAgent] Azure TTS failed: {e}")
        return False


# ── Main voice agent pipeline ────────────────────────────────────────────────

def process_voice_complaint(
    audio_path: str,
    department: str,
    language: str = "hi",
    priority: str = "Medium",
    use_whisper: bool = False,
    use_azure_tts: bool = False,
) -> VoiceAgentResult:
    """
    End-to-end voice complaint processing:
      1. Audio → Text (STT)
      2. Indian language → English (Translation)
      3. RAG response generation
      4. English → Indian language (Translation)
      5. Text → Audio (TTS)
    
    Args:
        audio_path   : Path to input audio file (WAV, MP3, FLAC)
        department   : Department name (RBI, RailMinIndia, etc.)
        language     : Input language code (hi, ta, te, etc.)
        priority     : Complaint priority
        use_whisper  : Use Whisper STT instead of Google (offline)
        use_azure_tts: Use Azure TTS instead of gTTS (higher quality)
    
    Returns:
        VoiceAgentResult with all intermediate steps and output audio path
    """
    print("=" * 70)
    print("  GRIEVAI VOICE AGENT")
    print("=" * 70)
    print(f"  Input language : {SUPPORTED_LANGUAGES.get(language, language)}")
    print(f"  Department     : {department}")
    print(f"  Audio file     : {audio_path}")
    print("=" * 70)
    
    result = VoiceAgentResult(
        user_audio_path=audio_path,
        detected_text="",
        detected_language=language,
        translated_to_english="",
        rag_response_english="",
        rag_response_translated="",
        response_audio_path="",
        provider="",
    )
    
    # Step 1: Speech-to-Text
    print("\n[1/5] Transcribing audio...")
    if use_whisper:
        detected_text, detected_lang = speech_to_text_whisper(audio_path, language)
    else:
        detected_text, detected_lang = speech_to_text_google(audio_path, language)
    
    if not detected_text:
        result.error = "Speech recognition failed"
        return result
    
    result.detected_text = detected_text
    result.detected_language = detected_lang
    
    # Step 2: Translate to English (if not already English)
    print("\n[2/5] Translating to English...")
    if detected_lang != "en":
        english_text = translate_text(detected_text, detected_lang, "en")
    else:
        english_text = detected_text
    
    result.translated_to_english = english_text
    
    # Step 3: Generate RAG response
    print("\n[3/5] Generating RAG response...")
    rag_result = draft_response(
        complaint_text=english_text,
        department=department,
        priority=priority,
        citizen_name="Citizen",
        fast_mode=False,
    )
    
    result.rag_response_english = rag_result.draft_response
    result.provider = rag_result.provider
    
    # Step 4: Translate response back to original language
    print("\n[4/5] Translating response...")
    if detected_lang != "en":
        translated_response = translate_text(rag_result.draft_response, "en", detected_lang)
    else:
        translated_response = rag_result.draft_response
    
    result.rag_response_translated = translated_response
    
    # Step 5: Text-to-Speech
    print("\n[5/5] Generating response audio...")
    output_audio = os.path.join(_APP_DIR, "static", "audio", f"response_{department}_{language}.mp3")
    os.makedirs(os.path.dirname(output_audio), exist_ok=True)
    
    if use_azure_tts:
        success = text_to_speech_azure(translated_response, detected_lang, output_audio)
    else:
        success = text_to_speech_gtts(translated_response, detected_lang, output_audio)
    
    if success:
        result.response_audio_path = output_audio
    else:
        result.error = "Text-to-speech generation failed"
    
    print("\n" + "=" * 70)
    print("  VOICE AGENT COMPLETED")
    print("=" * 70)
    print(f"  Detected: {detected_text}")
    print(f"  English : {english_text}")
    print(f"  Response: {translated_response[:100]}...")
    print(f"  Audio   : {output_audio}")
    print("=" * 70)
    
    return result


# ── Flask API endpoint (add to app.py) ───────────────────────────────────────

def add_voice_endpoints(app):
    """
    Add voice agent endpoints to Flask app.
    Call this from app.py: add_voice_endpoints(app)
    """
    from flask import request, jsonify, send_file
    
    @app.route("/api/voice/transcribe", methods=["POST"])
    def transcribe_audio():
        """
        Upload audio file and get transcription.
        
        POST /api/voice/transcribe
        Form data:
          - audio: audio file (WAV, MP3, FLAC)
          - language: language code (hi, ta, en, etc.)
        """
        if "audio" not in request.files:
            return jsonify({"error": "No audio file provided"}), 400
        
        audio_file = request.files["audio"]
        language = request.form.get("language", "hi")
        
        # Save uploaded file
        audio_path = os.path.join(_APP_DIR, "temp", f"upload_{language}.wav")
        os.makedirs(os.path.dirname(audio_path), exist_ok=True)
        audio_file.save(audio_path)
        
        # Transcribe
        text, detected_lang = speech_to_text_google(audio_path, language)
        
        return jsonify({
            "text": text,
            "detected_language": detected_lang,
            "success": bool(text),
        })
    
    @app.route("/api/voice/complaint", methods=["POST"])
    def voice_complaint():
        """
        Process full voice complaint pipeline.
        
        POST /api/voice/complaint
        Form data:
          - audio: audio file
          - department: department name
          - language: language code
          - priority: Low/Medium/High
        """
        if "audio" not in request.files:
            return jsonify({"error": "No audio file provided"}), 400
        
        audio_file = request.files["audio"]
        department = request.form.get("department", "RailMinIndia")
        language = request.form.get("language", "hi")
        priority = request.form.get("priority", "Medium")
        
        # Save uploaded file
        audio_path = os.path.join(_APP_DIR, "temp", f"voice_complaint_{language}.wav")
        os.makedirs(os.path.dirname(audio_path), exist_ok=True)
        audio_file.save(audio_path)
        
        # Process
        result = process_voice_complaint(audio_path, department, language, priority)
        
        if result.error:
            return jsonify({"error": result.error}), 500
        
        return jsonify({
            "detected_text": result.detected_text,
            "detected_language": result.detected_language,
            "translated_text": result.translated_to_english,
            "response_english": result.rag_response_english,
            "response_translated": result.rag_response_translated,
            "response_audio_url": f"/static/audio/{os.path.basename(result.response_audio_path)}",
            "provider": result.provider,
        })
    
    print("[VoiceAgent] Voice endpoints registered: /api/voice/transcribe, /api/voice/complaint")


# ── CLI for testing ──────────────────────────────────────────────────────────

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="GrievAI Voice Agent CLI")
    parser.add_argument("--audio", required=True, help="Path to audio file")
    parser.add_argument("--dept", required=True, help="Department name")
    parser.add_argument("--lang", default="hi", choices=list(SUPPORTED_LANGUAGES.keys()),
                        help="Input language code")
    parser.add_argument("--priority", default="Medium", choices=["Low", "Medium", "High"])
    parser.add_argument("--whisper", action="store_true", help="Use Whisper STT (offline)")
    parser.add_argument("--azure", action="store_true", help="Use Azure TTS (requires key)")
    args = parser.parse_args()
    
    result = process_voice_complaint(
        audio_path=args.audio,
        department=args.dept,
        language=args.lang,
        priority=args.priority,
        use_whisper=args.whisper,
        use_azure_tts=args.azure,
    )
    
    if result.error:
        print(f"\n❌ ERROR: {result.error}")
        sys.exit(1)
    else:
        print(f"\n✅ SUCCESS — Response audio saved to: {result.response_audio_path}")


if __name__ == "__main__":
    main()
