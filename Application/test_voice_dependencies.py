"""
test_voice_dependencies.py
--------------------------
Check if all voice agent dependencies are installed.
"""

import sys

print("=" * 70)
print("  VOICE AGENT DEPENDENCY CHECK")
print("=" * 70)

dependencies = {
    "SpeechRecognition": "Speech-to-Text",
    "pyaudio": "Audio input/output",
    "gtts": "Text-to-Speech (Google)",
    "pydub": "Audio format conversion",
    "googletrans": "Translation API",
}

missing = []
installed = []

for package, description in dependencies.items():
    try:
        __import__(package)
        installed.append((package, description))
        print(f"✓ {package:<20} {description}")
    except ImportError:
        missing.append((package, description))
        print(f"✗ {package:<20} {description} - NOT INSTALLED")

print("=" * 70)

if missing:
    print("\n⚠️  MISSING DEPENDENCIES:")
    print("=" * 70)
    for package, description in missing:
        print(f"  • {package} - {description}")
    
    print("\n📦 INSTALLATION COMMANDS:")
    print("=" * 70)
    
    if any(pkg == "pyaudio" for pkg, _ in missing):
        print("\n# For PyAudio on Windows:")
        print("pip install pipwin")
        print("pipwin install pyaudio")
        print("\n# Or download wheel from:")
        print("# https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio")
    
    print("\n# For other packages:")
    print("pip install " + " ".join([pkg for pkg, _ in missing if pkg != "pyaudio"]))
    
    print("\n# Or install all extended features:")
    print("pip install -r requirements_extended.txt")
    
    sys.exit(1)
else:
    print("\n✅ ALL VOICE AGENT DEPENDENCIES INSTALLED")
    print("=" * 70)
    
    # Additional checks
    print("\n🔍 ADDITIONAL CHECKS:")
    print("=" * 70)
    
    # Check if microphone is accessible
    try:
        import speech_recognition as sr
        recognizer = sr.Recognizer()
        mics = sr.Microphone.list_microphone_names()
        print(f"✓ Microphones detected: {len(mics)}")
        if mics:
            print(f"  Default: {mics[0]}")
    except Exception as e:
        print(f"⚠️  Microphone check failed: {e}")
    
    # Check googletrans version
    try:
        import googletrans
        print(f"✓ googletrans version: {googletrans.__version__}")
        if not googletrans.__version__.startswith("4.0.0"):
            print("  ⚠️  Warning: Use googletrans==4.0.0rc1 for stability")
    except Exception as e:
        print(f"⚠️  Version check failed: {e}")
    
    print("=" * 70)
    print("\n✅ Voice agent is ready to use!")
    print("\nTest the Flask endpoint:")
    print("  python app.py")
    print("  # Then open http://localhost:5000/complaint")
    print("  # Click 'Voice Input' button and try recording")
    print("=" * 70)
    
    sys.exit(0)
