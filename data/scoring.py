# data/scoring.py — Convert audit results into A-F letter grades

def compute_policy_score(summary: dict, total_clauses: int, keyword_triggered: int) -> dict:
    """
    Compute an overall letter grade (A+ to F) for a privacy policy.
    """
    if total_clauses == 0:
        return {
            "score": 0, "grade": "N/A", "color": "#64748b",
            "description": "Not enough clauses to score.",
            "emoji": "❓",
            "violation_pct": 0, "caution_pct": 0, "compliant_pct": 0,
        }

    violations = summary.get("violation", 0)
    cautions   = summary.get("caution",   0)
    compliant  = summary.get("compliant", 0)

    violation_pct = (violations / total_clauses) * 100
    caution_pct   = (cautions   / total_clauses) * 100
    compliant_pct = (compliant  / total_clauses) * 100

    score = 100
    score -= violation_pct * 2.0
    score -= caution_pct   * 0.5

    keyword_pct = (keyword_triggered / total_clauses) * 100
    score -= keyword_pct * 1.0

    score = max(0, min(100, round(score, 1)))

    if   score >= 93: grade, emoji, color, desc = "A+", "🏆", "#10b981", "Excellent — strong user protection"
    elif score >= 87: grade, emoji, color, desc = "A",  "⭐", "#22c55e", "Very Good — aligns well with regulations"
    elif score >= 80: grade, emoji, color, desc = "B+", "✅", "#84cc16", "Good — minor concerns"
    elif score >= 73: grade, emoji, color, desc = "B",  "👍", "#a3e635", "Above Average — some questionable clauses"
    elif score >= 65: grade, emoji, color, desc = "C+", "⚠️", "#eab308", "Average — multiple caution areas"
    elif score >= 55: grade, emoji, color, desc = "C",  "⚠️", "#f59e0b", "Below Average — review carefully"
    elif score >= 40: grade, emoji, color, desc = "D",  "🚨", "#f97316", "Poor — significant violations"
    else:             grade, emoji, color, desc = "F",  "❌", "#ef4444", "Failing — major user-rights issues"

    return {
        "score":       score,
        "grade":       grade,
        "emoji":       emoji,
        "color":       color,
        "description": desc,
        "violation_pct": round(violation_pct, 1),
        "caution_pct":   round(caution_pct,   1),
        "compliant_pct": round(compliant_pct, 1),
    }
