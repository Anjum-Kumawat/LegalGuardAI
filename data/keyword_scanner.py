# data/keyword_scanner.py
# Rule-based keyword scanner that complements the AI classifier.
# Catches obvious red flags by matching against known suspicious phrases.

import re

# ═══════════════════════════════════════════════════════════
# SUSPICIOUS KEYWORDS BY CATEGORY
# Each category maps to (risk_level, list_of_phrases)
# risk_level: "blocker" (red) | "neutral" (yellow)
# ═══════════════════════════════════════════════════════════

SUSPICIOUS_KEYWORDS = {
    # ── HIGH RISK (blocker / red) ──────────────────────────
    "Third-Party Sharing": ("blocker", [
        "share with third parties",
        "sell to our partners",
        "sell your information",
        "sell your personal",
        "provide to affiliates",
        "transfer to advertisers",
        "disclose to unaffiliated",
        "marketing partners",
        "data brokers",
        "sell your data",
        "share your data with",
        "sold to",
    ]),

    "Data Retention": ("blocker", [
        "indefinitely",
        "as long as we deem necessary",
        "perpetually",
        "for any duration",
        "even after you delete",
        "retain after termination",
        "keep your data forever",
        "indefinite period",
        "no time limit",
    ]),

    "Arbitration": ("blocker", [
        "binding arbitration",
        "waive your right to a jury",
        "waive the right to",
        "class action waiver",
        "individual basis only",
        "mandatory arbitration",
        "no class action",
        "waive any right",
    ]),

    "Content Ownership": ("blocker", [
        "perpetual license",
        "irrevocable license",
        "royalty-free license",
        "sublicensable",
        "worldwide license to your content",
        "grant us unlimited",
        "unrestricted right",
        "grant a perpetual",
    ]),

    "Jurisdiction": ("blocker", [
        "exclusive jurisdiction",
        "submit to the jurisdiction",
        "governed by the laws of",
        "exclusive venue",
    ]),

    # ── MEDIUM RISK (neutral / yellow) ─────────────────────
    "Data Collection": ("neutral", [
        "including but not limited to",
        "any information we deem",
        "automatically collected",
        "technical information",
        "device identifiers",
        "behavioral data",
        "inferred information",
        "any other information",
        "collect information about you",
    ]),

    "Unilateral Change": ("neutral", [
        "may modify these terms",
        "without notice",
        "at our sole discretion",
        "continued use constitutes",
        "reserve the right to change",
        "may update at any time",
        "modify at any time",
    ]),

    "Liability": ("neutral", [
        "as is, without warranty",
        "no responsibility for",
        "maximum extent permitted by law",
        "not liable for any damages",
        "indirect, consequential",
        "no warranties",
        "disclaim all warranties",
    ]),

    "Termination": ("neutral", [
        "terminate at any time for any reason",
        "without cause",
        "no refund",
        "terminate immediately",
        "suspend your account",
    ]),

    "Tracking": ("neutral", [
        "tracking pixels",
        "cross-site tracking",
        "device fingerprinting",
        "behavioral advertising",
        "third-party cookies",
        "analytics partners",
    ]),
}


def scan_clause(text: str) -> dict:
    """
    Scans a single clause for suspicious keywords.

    Returns:
        {
            "matched":       bool,
            "risk_level":    "blocker" | "neutral" | None,
            "category":      str or None,
            "matched_phrases": list of matched phrase strings,
        }
    """
    if not text:
        return {"matched": False, "risk_level": None, "category": None, "matched_phrases": []}

    text_lower = text.lower()
    matches = []
    highest_risk = None      # "blocker" beats "neutral"
    top_category = None

    for category, (risk, phrases) in SUSPICIOUS_KEYWORDS.items():
        for phrase in phrases:
            if phrase.lower() in text_lower:
                matches.append({
                    "phrase":   phrase,
                    "category": category,
                    "risk":     risk,
                })
                # Upgrade risk if we find a blocker
                if risk == "blocker" and highest_risk != "blocker":
                    highest_risk = "blocker"
                    top_category = category
                elif risk == "neutral" and highest_risk is None:
                    highest_risk = "neutral"
                    top_category = category

    return {
        "matched":         bool(matches),
        "risk_level":      highest_risk,
        "category":        top_category,
        "matched_phrases": [m["phrase"] for m in matches],
    }


def combine_ai_and_keywords(ai_risk: str, ai_category: str, ai_confidence: float,
                             keyword_result: dict,
                             confidence_threshold: float = 0.95) -> dict:
    """
    Merges the AI classifier output with the keyword scanner output.

    Rules (in priority order):
        1. If keyword scanner finds a BLOCKER phrase → final = blocker (rules win)
        2. If AI confidence < 95% → downgrade to "neutral" (caution)
        3. If keyword says neutral but AI says good → upgrade to neutral
        4. Otherwise keep the AI's verdict

    Returns dict with:
        final_risk, final_category, final_confidence,
        override_reason (why the decision was made),
        matched_phrases (if any)
    """
    final_risk       = ai_risk
    final_category   = ai_category
    final_confidence = ai_confidence
    override_reason  = "AI classifier"

    # Rule 1: keyword scanner blocker always wins
    if keyword_result["matched"] and keyword_result["risk_level"] == "blocker":
        final_risk       = "blocker"
        final_category   = keyword_result["category"]
        override_reason  = f"Keyword match: '{keyword_result['matched_phrases'][0]}'"

    # Rule 2: low AI confidence → caution
    elif ai_confidence < confidence_threshold and ai_risk != "blocker":
        final_risk      = "neutral"
        override_reason = f"AI confidence {int(ai_confidence*100)}% below {int(confidence_threshold*100)}% threshold"

    # Rule 3: keyword says neutral, AI says good → upgrade to neutral
    elif keyword_result["matched"] and keyword_result["risk_level"] == "neutral" and ai_risk == "good":
        final_risk      = "neutral"
        final_category  = keyword_result["category"]
        override_reason = f"Suspicious phrase: '{keyword_result['matched_phrases'][0]}'"

    return {
        "final_risk":       final_risk,
        "final_category":   final_category,
        "final_confidence": final_confidence,
        "override_reason":  override_reason,
        "matched_phrases":  keyword_result["matched_phrases"],
    }


if __name__ == "__main__":
    # Quick tests
    tests = [
        "We may share your data with third parties for marketing purposes.",
        "You hereby grant us a perpetual, irrevocable license to your content.",
        "We collect information about you, including but not limited to your name.",
        "Our website uses cookies to enhance user experience.",
    ]
    for t in tests:
        r = scan_clause(t)
        print(f"\nText: {t}")
        print(f"  → Matched: {r['matched']} | Risk: {r['risk_level']} | Category: {r['category']}")
        print(f"  → Phrases: {r['matched_phrases']}")
