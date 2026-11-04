# 🎤 Voice Agent Not Working - Fix Guide

## ❌ Problem Identified

The voice agent dependencies are **NOT INSTALLED** on your system. The voice agent requires 5 Python packages that are currently missing.

---

## ✅ Solution: Install Voice Agent Dependencies

### **Option 1: Install Extended Features (Recommended)**

This installs all RAG + Voice + Evaluation dependencies:

```bash
cd Application
pip install -r requirements_extended.txt
```

---

### **Option 2: Install Voice-Only Dependencies**

If you only want voice features without evaluation metrics:

```bash
# Install core voice packages
pip install SpeechRecognition gtts pydub googletrans==4.0.0rc1

# Install PyAudio (Windows - SPECIAL STEPS REQUIRED)
pip install pipwin
pipwin install pyaudio
```

**⚠️ PyAudio on Windows** requires special installation:
- **Method 1** (Recommended): Use `pipwin` (shown above)
- **Method 2**: Download pre-compiled wheel from [https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio](https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio)
  ```bash
  # Download PyAudio‑0.2.11‑cp3XX‑cp3XX‑win_amd64.whl
  # (Replace XX with your Python version: 38, 39, 310, 311, 312)
  pip install PyAudio‑0.2.11‑cp3XX‑cp3XX‑win_amd64.whl
  ```

---

### **Option 3: Install Manually One-by-One**

```bash
pip install SpeechRecognition>=3.10.0
pip install gtts>=2.3.0
pip install pydub>=0.25.0
pip install googletrans==4.0.0rc1

# PyAudio (Windows)
pip install pipwin
pipwin install pyaudio
```

---

## 🧪 Verify Installation

After installing, run the test script:

```bash
cd Application
python test_voice_dependencies.py
```

**Expected output when fixed:**
```
======================================================================
  VOICE AGENT DEPENDENCY CHECK
======================================================================
✓ SpeechRecognition    Speech-to-Text
✓ pyaudio              Audio input/output
✓ gtts                 Text-to-Speech (Google)
✓ pydub                Audio format conversion
✓ googletrans          Translation API
======================================================================
✅ ALL VOICE AGENT DEPENDENCIES INSTALLED
======================================================================
```

---

## 🚀 Test the Voice Agent

Once dependencies are installed:

### 1. **Start the Flask App**
```bash
cd Application
python app.py
```

### 2. **Open Web Interface**
Navigate to: `http://localhost:5000/complaint`

### 3. **Test Voice Input**
1. Click the **"Voice Input"** button (top-right of complaint textarea)
2. Select your language (default: Hindi)
3. Click **"Start Recording"**
4. Speak your complaint clearly
5. Click **"Stop Recording"**
6. Wait 2-3 seconds for transcription
7. Click **"Use This Text"** to insert into form

---

## 🎤 Supported Languages

The voice agent supports **10 Indian languages**:

| Language | Code | Quality |
|----------|------|---------|
| English (India) | `en` | ⭐⭐⭐⭐⭐ Excellent |
| हिन्दी (Hindi) | `hi` | ⭐⭐⭐⭐⭐ Excellent |
| தமிழ் (Tamil) | `ta` | ⭐⭐⭐⭐ Good |
| తెలుగు (Telugu) | `te` | ⭐⭐⭐⭐ Good |
| বাংলা (Bengali) | `bn` | ⭐⭐⭐⭐ Good |
| मराठी (Marathi) | `mr` | ⭐⭐⭐ Good |
| ગુજરાતી (Gujarati) | `gu` | ⭐⭐⭐ Good |
| ಕನ್ನಡ (Kannada) | `kn` | ⭐⭐⭐ Good |
| മലയാളം (Malayalam) | `ml` | ⭐⭐⭐ Good |
| ਪੰਜਾਬੀ (Punjabi) | `pa` | ⭐⭐⭐ Good |

---

## 🔧 Troubleshooting

### Problem: "No module named 'speech_recognition'"
**Fix**: Run `pip install SpeechRecognition`

### Problem: "No module named 'pyaudio'"
**Fix**: 
```bash
# Windows
pip install pipwin
pipwin install pyaudio

# Linux/Mac
sudo apt-get install portaudio19-dev python3-pyaudio  # Ubuntu/Debian
brew install portaudio  # macOS
pip install pyaudio
```

### Problem: "Error opening audio device" or "No microphone detected"
**Fix**:
1. Check microphone permissions in Windows Settings
2. Ensure microphone is not being used by another application
3. Try closing other apps (Zoom, Teams, etc.)
4. Test microphone in Windows Sound Settings

### Problem: "Transcription failed" in browser
**Fix**:
1. Check browser console (F12) for errors
2. Ensure Flask app is running (`python app.py`)
3. Allow microphone permission when browser prompts
4. Check if Chrome/Edge browser is being used (best compatibility)

### Problem: "Translation failed"
**Fix**:
1. Check internet connection (Google Translate requires internet)
2. Ensure `googletrans==4.0.0rc1` is installed (not other versions)
3. Try: `pip uninstall googletrans && pip install googletrans==4.0.0rc1`

### Problem: Browser says "Microphone permission denied"
**Fix**:
1. Click the lock icon in browser address bar
2. Allow microphone permission for `localhost`
3. Refresh the page
4. Try again

---

## 📊 How Voice Agent Works

```
┌──────────────────────────────────────────────────────────────┐
│                    VOICE AGENT PIPELINE                       │
├──────────────────────────────────────────────────────────────┤
│                                                              │
│  1. USER SPEAKS (Hindi)                                      │
│     "मेरी ट्रेन पांच घंटे देरी से है"                        │
│                           ↓                                  │
│  2. BROWSER RECORDS (MediaRecorder API)                      │
│     Creates WebM audio file                                  │
│                           ↓                                  │
│  3. UPLOAD TO FLASK (/api/voice/transcribe)                  │
│     POST request with audio + language                       │
│                           ↓                                  │
│  4. SPEECH-TO-TEXT (Google Speech Recognition)               │
│     Audio → Hindi text                                       │
│     Output: "मेरी ट्रेन पांच घंटे देरी से है"               │
│                           ↓                                  │
│  5. TRANSLATION (Google Translate)                           │
│     Hindi → English                                          │
│     Output: "My train is 5 hours late"                       │
│                           ↓                                  │
│  6. RETURN TO BROWSER                                        │
│     Display transcribed text                                 │
│                           ↓                                  │
│  7. USER CLICKS "USE THIS TEXT"                              │
│     Text inserted into complaint form                        │
│                           ↓                                  │
│  8. SUBMIT COMPLAINT                                         │
│     → Classification → RAG Response                          │
│                                                              │
└──────────────────────────────────────────────────────────────┘
```

---

## 🎯 What Gets Installed

| Package | Size | Purpose | Free? |
|---------|------|---------|-------|
| **SpeechRecognition** | 3MB | Speech-to-Text API wrapper | ✅ Yes |
| **pyaudio** | 5MB | Audio input/output | ✅ Yes |
| **gtts** | 1MB | Text-to-Speech (Google) | ✅ Yes |
| **pydub** | 2MB | Audio format conversion (WebM → WAV) | ✅ Yes |
| **googletrans** | 1MB | Translation API (unofficial) | ✅ Yes |

**Total**: ~12MB additional storage

---

## 🔐 Privacy & Security

### ✅ What's Safe
- Audio is processed locally on your machine (Flask server)
- Only text is sent to Google APIs for STT/Translation
- No audio files are stored permanently
- Temporary files are deleted after processing

### ⚠️ What Requires Internet
- **Speech-to-Text**: Google Speech Recognition API (free, no API key required)
- **Translation**: Google Translate API (unofficial, free, no API key required)
- **Text-to-Speech**: gTTS (Google TTS, free, no API key required)

### 🔒 For Offline Mode (Optional)
```bash
# Install Whisper for offline STT (244MB download)
pip install openai-whisper

# Use in voice_agent.py by changing:
# result = speech_to_text_google(audio_path, language)
# to:
# result = speech_to_text_whisper(audio_path, language)
```

---

## 📱 Browser Compatibility

| Browser | Voice Input | Recording | Transcription |
|---------|-------------|-----------|---------------|
| **Chrome** | ✅ Excellent | ✅ Yes | ✅ Yes |
| **Edge** | ✅ Excellent | ✅ Yes | ✅ Yes |
| **Firefox** | ⚠️ Good | ✅ Yes | ✅ Yes |
| **Safari** | ⚠️ Limited | ⚠️ Partial | ✅ Yes |
| **Opera** | ✅ Good | ✅ Yes | ✅ Yes |

**Recommended**: Chrome or Edge for best compatibility

---

## 🎓 Next Steps

After installing dependencies:

1. ✅ Run `python test_voice_dependencies.py` to verify
2. ✅ Start Flask app: `python app.py`
3. ✅ Open `http://localhost:5000/complaint`
4. ✅ Click "Voice Input" button
5. ✅ Test with a sample complaint in your language
6. ✅ Submit the complaint to see RAG response

---

## 📚 Documentation

- **Voice Agent Code**: `Application/voice_agent.py`
- **API Endpoint**: `Application/app.py:834` (`/api/voice/transcribe`)
- **Frontend UI**: `Application/templates/complaint.html:333`
- **JavaScript**: `Application/static/js/complaint.js:359`

---

## 💡 Common Use Cases

### Government Officer Testing
```
Language: Hindi
Complaint: "मेरा बैंक खाता बिना बताए बंद कर दिया गया"
Expected: Transcribes + translates + classifies to RBI department
```

### Citizen Filing Complaint
```
Language: Tamil
Complaint: "ரயில் நேரத்துக்கு வரவில்லை, மாற்று ஏற்பாடு செய்யவும்"
Expected: Transcribes + translates + routes to RailMinIndia
```

### Testing All Languages
Use the test cases in `Application/rag/test_cases_evaluation.json` and speak them in different languages.

---

**Need Help?** Check the console output when you:
1. Click "Start Recording" (should see browser permission prompt)
2. Click "Stop Recording" (should see "Processing Audio...")
3. Check Flask terminal for `[Voice] Transcribed: ...` logs

If you see errors, copy the error message and we can debug further!
