from pathlib import Path


def text_to_speech(text: str, path: Path, lang: str = "uk") -> bool:
    try:
        from gtts import gTTS
    except ImportError:
        print("[WARN] gTTS not installed – skipping audio")
        return False
    snippet = text[:4500]
    try:
        gTTS(text=snippet, lang=lang, slow=False).save(str(path))
        print(f"[OK] TTS audio saved {path} ({len(snippet)} chars)")
        return True
    except Exception as e:
        print(f"[WARN] gTTS failed: {e}")
        return False
