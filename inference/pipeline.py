import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import torch
from transformers import AutoTokenizer
from config import BASE_MODEL, MAX_SEQ_LEN, MODEL_SAVE_PATH, CATEGORY_LABELS, DEVICE
from data.preprocessor import chunk_text
from data.regional_logic import get_regional_flag
from data.translator import ensure_english
from data.keyword_scanner import scan_clause, combine_ai_and_keywords
from data.scoring import compute_policy_score
from data.history import save_audit
from model.classifier import build_model
from scraper.auto_scout import scrape_policy

RISK_MAP = {0: "good", 1: "neutral", 2: "blocker"}
DEV = torch.device(DEVICE if torch.cuda.is_available() else "cpu")

HIGH_CONFIDENCE_CUTOFF = 0.95
LOW_CONFIDENCE_CUTOFF  = 0.73
BATCH_SIZE = 16

LANG_NAMES = {
    "en": "English", "fr": "French", "de": "German", "es": "Spanish", "it": "Italian",
    "pt": "Portuguese", "nl": "Dutch", "pl": "Polish", "ru": "Russian", "ja": "Japanese",
    "zh-cn": "Chinese", "ko": "Korean", "ar": "Arabic", "tr": "Turkish", "sv": "Swedish",
    "da": "Danish", "fi": "Finnish", "no": "Norwegian", "cs": "Czech", "el": "Greek",
    "hu": "Hungarian", "ro": "Romanian", "bg": "Bulgarian", "uk": "Ukrainian", "hi": "Hindi",
}

_MODEL = None
_TOKENIZER = None

def load_model_and_tokenizer():
    global _MODEL, _TOKENIZER
    if _MODEL is None:
        print("[pipeline] Loading model (first time)...")
        _TOKENIZER = AutoTokenizer.from_pretrained(BASE_MODEL)
        _MODEL = build_model().to(DEV)
        _MODEL.load_state_dict(torch.load(MODEL_SAVE_PATH, map_location=DEV))
        _MODEL.eval()
        print("[pipeline] Model loaded and cached.")
    return _MODEL, _TOKENIZER


def classify_chunks_batched(chunks, model, tok, batch_size=BATCH_SIZE):
    results = []
    total = len(chunks)
    print(f"[pipeline] Classifying {total} chunks in batches of {batch_size}...")

    for batch_start in range(0, total, batch_size):
        batch = chunks[batch_start:batch_start + batch_size]
        enc = tok(batch, max_length=MAX_SEQ_LEN, padding="max_length", truncation=True, return_tensors="pt")
        input_ids, attention_mask = enc["input_ids"].to(DEV), enc["attention_mask"].to(DEV)

        with torch.no_grad():
            risk_logits, cat_logits = model(input_ids, attention_mask)

        risk_probs = torch.softmax(risk_logits, dim=-1)
        risk_idxs = risk_probs.argmax(dim=-1)
        cat_idxs = cat_logits.argmax(dim=-1)

        for i, chunk in enumerate(batch):
            ri = risk_idxs[i].item()
            ai_risk = RISK_MAP[ri]
            ai_confidence = risk_probs[i, ri].item()
            ai_category = CATEGORY_LABELS[cat_idxs[i].item()]

            keyword_result = scan_clause(chunk)
            combined = combine_ai_and_keywords(
                ai_risk=ai_risk, ai_category=ai_category,
                ai_confidence=ai_confidence, keyword_result=keyword_result,
                confidence_threshold=HIGH_CONFIDENCE_CUTOFF,
            )

            results.append({
                "text":            chunk,
                "risk":            combined["final_risk"],
                "category":        combined["final_category"],
                "risk_conf":       round(combined["final_confidence"], 3),
                "ai_risk":         ai_risk,
                "ai_confidence":   round(ai_confidence, 3),
                "override_reason": combined["override_reason"],
                "matched_phrases": combined["matched_phrases"],
            })
    return results


def classify_by_confidence(item) -> str:
    has_blocker_keyword = (
        bool(item.get("matched_phrases")) and item.get("risk") == "blocker"
    )
    conf = item["ai_confidence"]
    ai_risk = item["ai_risk"]

    if has_blocker_keyword:
        return "violation"
    if conf >= HIGH_CONFIDENCE_CUTOFF:
        return "compliant" if ai_risk == "good" else "violation"
    if conf >= LOW_CONFIDENCE_CUTOFF:
        return "caution"
    return "violation"


def generate_health_report(url, region):
    res = scrape_policy(url)

    if not res["raw_text"]:
        if res["policy_url"]:
            return {"error": (
                f"Found the privacy policy page at {res['policy_url']}, "
                f"but could not extract readable text. Try Netflix, LinkedIn, Spotify, or Google."
            )}
        return {"error": (
            "Could not find a privacy policy page. "
            "Try https://www.netflix.com or https://policies.google.com/privacy"
        )}

    word_count = len(res["raw_text"].split())
    if word_count < 100:
        return {"error": (
            f"Only extracted {word_count} words. The site likely renders content with JavaScript. "
            f"Try reliable sites: Netflix, LinkedIn, Spotify, Google, Facebook."
        )}

    english_text, detected_lang, was_translated = ensure_english(res["raw_text"])
    lang_name = LANG_NAMES.get(detected_lang, detected_lang.upper())

    chunks = chunk_text(english_text)
    if not chunks:
        return {"error": "Extracted text could not be chunked."}

    model, tok = load_model_and_tokenizer()
    classified = classify_chunks_batched(chunks, model, tok)

    summary_confidence = {"violation": 0, "caution": 0, "compliant": 0}
    keyword_triggered = 0
    confidence_triggered = 0

    for item in classified:
        flag = get_regional_flag(item["category"], region)
        item["legal_status"] = flag["status"]
        item["regulation"]   = flag["regulation"]
        item["explanation"]  = flag["explanation"]
        item["confidence_tab"] = classify_by_confidence(item)
        summary_confidence[item["confidence_tab"]] += 1
        if item["matched_phrases"]:
            keyword_triggered += 1
        if "confidence" in item["override_reason"].lower():
            confidence_triggered += 1

    tab_order = {"violation": 0, "caution": 1, "compliant": 2}
    classified.sort(key=lambda x: (tab_order[x["confidence_tab"]], -x["ai_confidence"]))

    score_info = compute_policy_score(summary_confidence, len(classified), keyword_triggered)

    try:
        save_audit(
            url=url,
            policy_url=res["policy_url"],
            region=region,
            score_info=score_info,
            summary=summary_confidence,
            total_clauses=len(classified),
            detected_lang=detected_lang,
        )
    except Exception as e:
        print(f"[pipeline] Warning: could not save to history: {e}")

    return {
        "policy_url":            res["policy_url"],
        "flagged":               classified,
        "summary":               summary_confidence,
        "detected_lang":         detected_lang,
        "lang_name":             lang_name,
        "was_translated":        was_translated,
        "keyword_triggered":     keyword_triggered,
        "confidence_triggered":  confidence_triggered,
        "high_cutoff":           int(HIGH_CONFIDENCE_CUTOFF * 100),
        "low_cutoff":            int(LOW_CONFIDENCE_CUTOFF * 100),
        "total_clauses":         len(classified),
        "score":                 score_info,
        # NEW: store English text for chat backend (truncated to avoid bloating session state)
        "english_text":          english_text[:50000],
    }
