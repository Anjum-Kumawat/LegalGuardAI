# inference/chat_engine.py — Q&A over scraped privacy policies
#
# Two backends:
#   - "local"  (default, free, no API key)
#   - "claude" (optional, requires ANTHROPIC_API_KEY)
#
# Top-level function: answer_question(question, clauses, policy_text, backend=...)

import re
import os
from collections import Counter


# ═══════════════════════════════════════════════════════════
# QUESTION INTENT DETECTION
# Maps common question types to LegalGuard categories + keywords
# ═══════════════════════════════════════════════════════════
QUESTION_INTENTS = {
    "sell_data": {
        "patterns": [r"\bsell\b.*data", r"\bsell\b.*info", r"\bselling\b", r"\bmonetiz"],
        "categories": ["Third-Party Sharing"],
        "search_words": ["sell", "sale", "sold", "sharing", "third party", "partner"],
    },
    "share_with_third_parties": {
        "patterns": [r"share.*(with|to).*(third|partner|advertis)", r"who.*(has|gets).*data"],
        "categories": ["Third-Party Sharing"],
        "search_words": ["third party", "third-party", "partner", "affiliate", "advertiser", "share"],
    },
    "retention": {
        "patterns": [r"how\s+long", r"keep.*data", r"retain", r"delete.*after", r"retention"],
        "categories": ["Data Retention"],
        "search_words": ["retain", "retention", "delete", "kept", "storage", "indefinit", "period"],
    },
    "delete_account": {
        "patterns": [r"delete.*(account|data)", r"remove.*account", r"right.*erasure", r"close.*account"],
        "categories": ["User Rights", "Data Retention"],
        "search_words": ["delete", "erase", "remove", "close account", "deactivate", "erasure"],
    },
    "arbitration": {
        "patterns": [r"arbitrat", r"\bsue\b", r"class action", r"dispute.*resol", r"waive.*jury"],
        "categories": ["Arbitration"],
        "search_words": ["arbitration", "dispute", "class action", "jury", "court", "litigation"],
    },
    "tracking": {
        "patterns": [r"cookie", r"track", r"pixel", r"fingerprint", r"advertis.*id"],
        "categories": ["Tracking"],
        "search_words": ["cookie", "tracking", "pixel", "analytics", "advertising", "beacon"],
    },
    "user_rights": {
        "patterns": [r"my\s+right", r"can\s+i\s+(access|download|export|get)", r"right\s+to"],
        "categories": ["User Rights"],
        "search_words": ["right", "access", "portability", "download", "export", "correct"],
    },
    "data_collected": {
        "patterns": [r"what.*data.*(collect|gather|record)", r"what.*info.*(collect|gather)", r"what.*track"],
        "categories": ["Data Collection"],
        "search_words": ["collect", "gather", "record", "information", "personal", "device"],
    },
    "contact_minor": {
        "patterns": [r"child", r"minor", r"under\s+13", r"under\s+16", r"age"],
        "categories": ["Data Collection"],
        "search_words": ["child", "minor", "parent", "age", "13", "16", "teen"],
    },
    "change_policy": {
        "patterns": [r"change.*(policy|terms)", r"modif", r"update.*terms", r"without\s+notice"],
        "categories": ["Unilateral Change"],
        "search_words": ["modify", "change", "update", "notice", "discretion", "amend"],
    },
}


def _detect_intent(question: str):
    """Detects which category of question the user is asking."""
    q = question.lower()
    matches = []
    for intent_name, intent in QUESTION_INTENTS.items():
        for pattern in intent["patterns"]:
            if re.search(pattern, q):
                matches.append(intent_name)
                break
    return matches


def _extract_keywords_from_question(question: str) -> set:
    """Pull meaningful content words from question, dropping stop words."""
    stop_words = {
        "the","a","an","is","are","do","does","did","can","could","will","would",
        "my","your","their","our","i","you","we","they","this","that","these","those",
        "what","when","where","who","why","how","which","whom",
        "to","of","in","on","at","for","with","about","from","by","as",
        "and","or","but","not","if","so","than","then",
        "have","has","had","be","been","being","get","got","make","made",
    }
    words = re.findall(r"[a-zA-Z]{3,}", question.lower())
    return {w for w in words if w not in stop_words}


def _score_clause(clause: dict, question: str, intents: list, q_keywords: set) -> float:
    """
    Ranks a clause by relevance to the question.

    Points for:
      - Being in an intent-matched category (strongest signal)
      - Text containing question keywords
      - Text containing intent-specific search words
      - Already flagged (interesting to mention)
    """
    score = 0.0
    text_lower = clause["text"].lower()
    category = clause.get("category", "")

    # 1. Category match via detected intent
    for intent_name in intents:
        intent = QUESTION_INTENTS[intent_name]
        if category in intent["categories"]:
            score += 5.0
        # Intent-specific search words
        for word in intent["search_words"]:
            if word.lower() in text_lower:
                score += 1.5

    # 2. Question keyword overlap
    clause_words = set(re.findall(r"[a-zA-Z]{3,}", text_lower))
    overlap = len(q_keywords & clause_words)
    score += overlap * 0.8

    # 3. Boost flagged clauses (they matter more)
    tab = clause.get("confidence_tab", "")
    if tab == "violation":
        score += 1.0
    elif tab == "caution":
        score += 0.5

    # 4. Small boost for matched scanner keywords
    if clause.get("matched_phrases"):
        score += 1.0

    return score


def _retrieve_relevant_clauses(question: str, clauses: list, top_k: int = 5) -> list:
    """Returns the top-k most relevant clauses for the question."""
    if not clauses:
        return []

    intents = _detect_intent(question)
    q_keywords = _extract_keywords_from_question(question)

    scored = [(c, _score_clause(c, question, intents, q_keywords)) for c in clauses]
    scored.sort(key=lambda x: -x[1])

    # Only return clauses with meaningful scores
    relevant = [c for c, s in scored if s >= 2.0][:top_k]
    # If nothing scored high, fall back to top-k anyway so we can say "nothing found"
    if not relevant:
        relevant = [c for c, s in scored[:top_k]]
    return relevant


# ═══════════════════════════════════════════════════════════
# ANSWER GENERATION
# ═══════════════════════════════════════════════════════════
INTENT_INTROS = {
    "sell_data":                "Here's what I found about whether this service sells your data:",
    "share_with_third_parties": "Here's what the policy says about sharing your data with third parties:",
    "retention":                "Here's what the policy says about how long your data is kept:",
    "delete_account":           "Here's what the policy says about deleting your account or data:",
    "arbitration":              "Here's what the policy says about dispute resolution and arbitration:",
    "tracking":                 "Here's what the policy says about tracking, cookies, and advertising IDs:",
    "user_rights":              "Here's what the policy says about your rights as a user:",
    "data_collected":           "Here's what the policy says about what data is collected:",
    "contact_minor":            "Here's what the policy says about children and minors:",
    "change_policy":            "Here's what the policy says about changes to the terms:",
}


def _build_summary(question: str, relevant_clauses: list, intents: list) -> str:
    """Generate a short natural-language summary based on the found clauses."""
    if not relevant_clauses:
        return "I couldn't find clauses directly answering your question in this policy."

    # Count severity
    violations = sum(1 for c in relevant_clauses if c.get("confidence_tab") == "violation")
    cautions   = sum(1 for c in relevant_clauses if c.get("confidence_tab") == "caution")
    compliants = sum(1 for c in relevant_clauses if c.get("confidence_tab") == "compliant")

    parts = []

    # Intent-specific takeaways
    if "sell_data" in intents or "share_with_third_parties" in intents:
        if violations > 0:
            parts.append("⚠️ The policy contains language suggesting data is shared with third parties, partners, or advertisers.")
        elif cautions > 0:
            parts.append("⚠️ The policy has some concerning language around data sharing — review the details carefully.")
        else:
            parts.append("✅ I didn't find strong red flags about selling or sharing data.")

    elif "retention" in intents:
        # Look for indefinite retention phrases
        all_text = " ".join(c["text"].lower() for c in relevant_clauses)
        if "indefinit" in all_text or "perpetua" in all_text or "as long as we deem" in all_text:
            parts.append("🚨 The policy contains language suggesting **indefinite retention** — a common GDPR violation.")
        elif violations > 0:
            parts.append("⚠️ The retention clauses raise concerns — review them for specific time periods.")
        else:
            parts.append("ℹ️ Retention is mentioned but without obvious red flags.")

    elif "delete_account" in intents:
        if compliants > 0:
            parts.append("✅ The policy mentions your right to delete/erase data.")
        else:
            parts.append("⚠️ I couldn't find a clear right-to-delete clause. That may be a concern.")

    elif "arbitration" in intents:
        all_text = " ".join(c["text"].lower() for c in relevant_clauses)
        if "arbitrat" in all_text or "class action" in all_text or "waive" in all_text:
            parts.append("⚠️ The policy contains arbitration or class-action-waiver language — this limits your legal options.")
        else:
            parts.append("ℹ️ I didn't find strong arbitration clauses in this policy.")

    elif "tracking" in intents:
        if violations > 0 or cautions > 0:
            parts.append("⚠️ The policy describes tracking, cookies, or advertising identifiers.")
        else:
            parts.append("ℹ️ Tracking is mentioned but without obvious red flags.")

    elif "user_rights" in intents:
        if compliants > 0:
            parts.append("✅ The policy mentions user rights (access, correction, or deletion).")
        else:
            parts.append("⚠️ User rights are not clearly described — this may be a concern.")

    elif "change_policy" in intents:
        all_text = " ".join(c["text"].lower() for c in relevant_clauses)
        if "sole discretion" in all_text or "without notice" in all_text or "at any time" in all_text:
            parts.append("⚠️ The policy allows changes without notice or at the company's sole discretion.")
        else:
            parts.append("ℹ️ Policy-change clauses are present but without obvious red flags.")

    else:
        # Generic summary
        if violations > 0:
            parts.append(f"⚠️ I found **{violations} violation(s)** and **{cautions} caution(s)** related to your question.")
        elif cautions > 0:
            parts.append(f"⚠️ I found **{cautions} caution(s)** but no clear violations related to your question.")
        else:
            parts.append(f"✅ I found {compliants} compliant clauses and no red flags.")

    return " ".join(parts)


def _format_clause_citation(idx: int, clause: dict, region_names: dict = None) -> dict:
    """Returns structured citation data the UI can render."""
    tab = clause.get("confidence_tab", "compliant")
    emoji = {"violation": "🔴", "caution": "🟡", "compliant": "🟢"}.get(tab, "⚪")
    label = {"violation": "VIOLATION", "caution": "CAUTION", "compliant": "COMPLIANT"}.get(tab, "UNKNOWN")

    # Truncate very long clauses
    text = clause["text"]
    if len(text) > 400:
        text = text[:400] + "..."

    return {
        "index": idx,
        "emoji": emoji,
        "label": label,
        "category": clause.get("category", "Other"),
        "confidence": int(clause.get("ai_confidence", 0) * 100),
        "text": text,
        "regulation": clause.get("regulation", ""),
        "matched_phrases": clause.get("matched_phrases", []),
        "tab": tab,
    }


# ═══════════════════════════════════════════════════════════
# BACKEND 1: LOCAL RAG (default, free)
# ═══════════════════════════════════════════════════════════
def _answer_local(question: str, clauses: list) -> dict:
    """
    Local retrieval-based Q&A. No API needed.
    Returns a dict with the answer structure.
    """
    if not question or not question.strip():
        return {
            "answer": "Please ask a question about the policy.",
            "citations": [],
            "intents": [],
            "backend": "local",
        }

    intents = _detect_intent(question)
    relevant = _retrieve_relevant_clauses(question, clauses, top_k=5)

    # Build intro
    if intents:
        intro = INTENT_INTROS.get(intents[0], "Here's what I found in the policy:")
    else:
        intro = "Here's what I found in the policy:"

    # Summary
    summary = _build_summary(question, relevant, intents)

    # Citations
    citations = [_format_clause_citation(i + 1, c) for i, c in enumerate(relevant)]

    # Combined answer
    answer_text = f"{intro}\n\n**Summary:** {summary}"
    if not relevant:
        answer_text += (
            "\n\n💡 **Tip:** Try more specific wording, like:"
            "\n- *'Do they sell my data?'*"
            "\n- *'How long do they keep my data?'*"
            "\n- *'Can I delete my account?'*"
        )

    return {
        "answer": answer_text,
        "citations": citations,
        "intents": intents,
        "backend": "local",
    }


# ═══════════════════════════════════════════════════════════
# BACKEND 2: CLAUDE API (optional, needs ANTHROPIC_API_KEY)
# ═══════════════════════════════════════════════════════════
def _answer_claude(question: str, clauses: list, policy_text: str = "") -> dict:
    """
    Uses the Anthropic Claude API for more natural answers.
    Falls back to local if API key is missing or call fails.
    """
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("[chat_engine] No ANTHROPIC_API_KEY found — falling back to local.")
        return _answer_local(question, clauses)

    try:
        # Lazy import so users without the library aren't forced to install it
        from anthropic import Anthropic
    except ImportError:
        print("[chat_engine] anthropic library not installed — falling back to local.")
        return _answer_local(question, clauses)

    # Retrieve relevant clauses first (still use our RAG to keep context small)
    relevant = _retrieve_relevant_clauses(question, clauses, top_k=8)
    context = "\n\n".join([
        f"[Clause {i+1}] Category: {c.get('category','Other')} | "
        f"Status: {c.get('confidence_tab','?')} | Confidence: {int(c.get('ai_confidence',0)*100)}%\n"
        f"Text: {c['text'][:500]}"
        for i, c in enumerate(relevant)
    ])

    system_prompt = (
        "You are LegalGuard, an assistant that answers questions about privacy policies. "
        "You are given relevant clauses from the policy (already analysed). "
        "Answer concisely in 2-3 sentences. Start with a clear yes/no or summary. "
        "Cite clause numbers like [1], [2] when useful. Use plain language."
    )

    try:
        client = Anthropic(api_key=api_key)
        response = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=500,
            system=system_prompt,
            messages=[{
                "role": "user",
                "content": f"Relevant clauses:\n{context}\n\nUser question: {question}",
            }],
        )
        answer_text = response.content[0].text

        citations = [_format_clause_citation(i + 1, c) for i, c in enumerate(relevant)]
        return {
            "answer": answer_text,
            "citations": citations,
            "intents": _detect_intent(question),
            "backend": "claude",
        }
    except Exception as e:
        print(f"[chat_engine] Claude API failed: {e} — falling back to local.")
        return _answer_local(question, clauses)


# ═══════════════════════════════════════════════════════════
# TOP-LEVEL DISPATCHER
# ═══════════════════════════════════════════════════════════
def answer_question(question: str, clauses: list, policy_text: str = "",
                    backend: str = "local") -> dict:
    """
    Top-level Q&A function.

    Args:
        question:     User's question
        clauses:      List of classified clauses from the audit
        policy_text:  Optional raw English policy text (for Claude backend)
        backend:      "local" (default, free) or "claude" (needs API key)

    Returns:
        {
            "answer":    str (markdown),
            "citations": list of clause dicts,
            "intents":   list of detected intent names,
            "backend":   which backend actually answered
        }
    """
    if backend == "claude":
        return _answer_claude(question, clauses, policy_text)
    return _answer_local(question, clauses)


# Quick-question presets for the UI
PRESET_QUESTIONS = [
    "Does this policy sell my data?",
    "How long is my data kept?",
    "Can I delete my account?",
    "Is there forced arbitration?",
    "Who do they share my data with?",
    "Do they use tracking cookies?",
    "What are my rights as a user?",
    "Can they change the policy without telling me?",
]
