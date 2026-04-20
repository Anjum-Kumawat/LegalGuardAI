from langdetect import detect, DetectorFactory, LangDetectException
from deep_translator import GoogleTranslator

# Makes language detection deterministic
DetectorFactory.seed = 42

# Google's translation API has a 5000-char limit per request
MAX_CHARS = 4500


def detect_language(text: str) -> str:
    """Returns ISO 639-1 language code (e.g. 'en', 'fr', 'de'). Defaults to 'en' on failure."""
    try:
        sample = text[:1000] if len(text) > 1000 else text
        return detect(sample)
    except LangDetectException:
        return "en"


def _split_into_chunks(text: str, max_chars: int = MAX_CHARS) -> list:
    """Splits long text on sentence boundaries to stay under the API limit."""
    if len(text) <= max_chars:
        return [text]

    chunks, current = [], ""
    for sentence in text.split(". "):
        if len(current) + len(sentence) + 2 > max_chars:
            if current:
                chunks.append(current)
            current = sentence
        else:
            current = current + ". " + sentence if current else sentence
    if current:
        chunks.append(current)
    return chunks


def translate_to_english(text: str, source_lang: str = "auto") -> str:
    """Translates any language to English. Returns original text on failure."""
    if not text or not text.strip():
        return text

    try:
        translator = GoogleTranslator(source=source_lang, target="en")
        chunks = _split_into_chunks(text)
        translated_chunks = [translator.translate(c) for c in chunks]
        return " ".join(translated_chunks)
    except Exception as e:
        print(f"[translator] Translation failed: {e}")
        return text


def ensure_english(text: str) -> tuple:
    """
    Master function: detect language, translate if needed.

    Returns:
        (translated_text, detected_language_code, was_translated)
    """
    if not text or not text.strip():
        return text, "en", False

    lang = detect_language(text)
    if lang == "en":
        return text, "en", False

    print(f"[translator] Detected language: {lang}. Translating to English...")
    translated = translate_to_english(text, source_lang=lang)
    return translated, lang, True
