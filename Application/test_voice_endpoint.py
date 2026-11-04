"""
test_voice_endpoint.py
----------------------
Test script for the voice transcription endpoint.

Usage:
  python test_voice_endpoint.py

Requirements:
  - Flask app running on localhost:5000
  - Test audio file (can be generated if not exists)
"""

import os
import sys
import requests
from gtts import gTTS

# Configuration
API_URL = "http://localhost:5000/api/voice/transcribe"
TEST_AUDIO = "test_voice_hindi.mp3"


def create_test_audio():
    """Create a test audio file in Hindi."""
    print("[Test] Creating test audio file...")
    try:
        text = "मेरी शिकायत है कि ट्रेन में पानी नहीं था और बाथरूम बहुत गंदा था"
        tts = gTTS(text=text, lang='hi', slow=False)
        tts.save(TEST_AUDIO)
        print(f"[Test] ✅ Test audio created: {TEST_AUDIO}")
        print(f"[Test]    Expected transcription: {text}")
        return True
    except Exception as e:
        print(f"[Test] ❌ Failed to create test audio: {e}")
        print(f"[Test]    Install gTTS: pip install gtts")
        return False


def test_transcription(audio_file, language="hi"):
    """Test the voice transcription endpoint."""
    print(f"\n[Test] Testing transcription endpoint...")
    print(f"[Test]    URL: {API_URL}")
    print(f"[Test]    Audio file: {audio_file}")
    print(f"[Test]    Language: {language}")
    
    try:
        with open(audio_file, 'rb') as f:
            files = {'audio': (audio_file, f, 'audio/mp3')}
            data = {'language': language}
            
            print(f"[Test] Uploading audio and requesting transcription...")
            response = requests.post(API_URL, files=files, data=data, timeout=30)
        
        print(f"[Test] Response status: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"\n[Test] ✅ SUCCESS!")
            print(f"[Test] Response:")
            print(f"[Test]    success: {result.get('success')}")
            print(f"[Test]    text (Hindi): {result.get('text')}")
            print(f"[Test]    translated_text (English): {result.get('translated_text')}")
            print(f"[Test]    detected_language: {result.get('detected_language')}")
            return True
        else:
            error = response.json() if response.content else {}
            print(f"\n[Test] ❌ FAILED!")
            print(f"[Test] Error: {error.get('error', 'Unknown error')}")
            return False
            
    except requests.exceptions.ConnectionError:
        print(f"\n[Test] ❌ FAILED!")
        print(f"[Test] Error: Could not connect to Flask server")
        print(f"[Test] Make sure the app is running: python app.py")
        return False
    except FileNotFoundError:
        print(f"\n[Test] ❌ FAILED!")
        print(f"[Test] Error: Audio file not found: {audio_file}")
        return False
    except Exception as e:
        print(f"\n[Test] ❌ FAILED!")
        print(f"[Test] Error: {e}")
        return False


def test_all_languages():
    """Test transcription with all supported languages."""
    languages = {
        "en": "This is a test complaint about water shortage",
        "hi": "मुझे पानी की समस्या है",
        "ta": "எனக்கு நீர் பிரச்சனை உள்ளது",
        "te": "నాకు నీటి సమస్య ఉంది",
    }
    
    print("\n" + "=" * 70)
    print("  TESTING ALL LANGUAGES")
    print("=" * 70)
    
    results = {}
    for lang_code, test_text in languages.items():
        print(f"\n[Test] Creating audio for {lang_code}: {test_text}")
        
        try:
            audio_file = f"test_{lang_code}.mp3"
            tts = gTTS(text=test_text, lang=lang_code.split('-')[0], slow=False)
            tts.save(audio_file)
            
            success = test_transcription(audio_file, lang_code)
            results[lang_code] = success
            
            # Cleanup
            try:
                os.remove(audio_file)
            except:
                pass
                
        except Exception as e:
            print(f"[Test] ❌ Error testing {lang_code}: {e}")
            results[lang_code] = False
    
    # Summary
    print("\n" + "=" * 70)
    print("  TEST SUMMARY")
    print("=" * 70)
    for lang, success in results.items():
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"  {lang}: {status}")
    print("=" * 70)


def main():
    """Main test runner."""
    print("=" * 70)
    print("  GRIEVAI VOICE ENDPOINT TEST")
    print("=" * 70)
    
    # Check if Flask server is running
    try:
        response = requests.get("http://localhost:5000/", timeout=2)
        print("[Test] ✅ Flask server is running")
    except:
        print("[Test] ❌ Flask server not running!")
        print("[Test]    Please start the server: cd Application && python app.py")
        sys.exit(1)
    
    # Create or check test audio
    if not os.path.exists(TEST_AUDIO):
        if not create_test_audio():
            print("[Test] ❌ Cannot proceed without test audio")
            sys.exit(1)
    else:
        print(f"[Test] ✅ Using existing test audio: {TEST_AUDIO}")
    
    # Test single Hindi transcription
    success = test_transcription(TEST_AUDIO, "hi")
    
    # Ask if user wants to test all languages
    if success:
        print("\n" + "=" * 70)
        try:
            response = input("Test all languages? (y/n): ").strip().lower()
            if response == 'y':
                test_all_languages()
        except KeyboardInterrupt:
            print("\n[Test] Test cancelled by user")
    
    # Cleanup
    try:
        os.remove(TEST_AUDIO)
    except:
        pass
    
    print("\n[Test] Test completed!")


if __name__ == "__main__":
    main()
