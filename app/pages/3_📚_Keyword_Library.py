import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import streamlit as st
import pandas as pd
from data.keyword_scanner import SUSPICIOUS_KEYWORDS
from ui_common import apply_shared_styles, render_sidebar_nav

st.set_page_config(page_title="Keyword Library · LegalGuard AI", page_icon="📚", layout="wide")

apply_shared_styles()
render_sidebar_nav()

st.markdown("""
<style>
    .keyword-chip {
        display: inline-block; padding: 0.4rem 0.8rem;
        border-radius: 10px; font-family: 'Courier New', monospace;
        font-size: 0.9rem; margin: 0.3rem 0.3rem 0.3rem 0;
        font-weight: 500;
    }
    .chip-blocker {
        background: rgba(239, 68, 68, 0.18); color: #fca5a5;
        border: 1px solid rgba(239, 68, 68, 0.4);
    }
    .chip-neutral {
        background: rgba(245, 158, 11, 0.18); color: #fcd34d;
        border: 1px solid rgba(245, 158, 11, 0.4);
    }

    .category-header {
        background: rgba(30,41,59,0.6); border-left: 4px solid #6366f1;
        padding: 1rem 1.2rem; border-radius: 10px;
        margin: 1.5rem 0 0.75rem 0;
    }
    .category-header-blocker { border-left-color: #ef4444; }
    .category-header-neutral { border-left-color: #f59e0b; }

    .category-title { font-size: 1.3rem; font-weight: 700; color: white; margin: 0; }
    .category-subtitle { font-size: 0.85rem; color: #94a3b8; margin-top: 0.25rem; }

    .match-highlight {
        background: rgba(245, 158, 11, 0.35); color: #fde68a;
        padding: 1px 4px; border-radius: 3px; font-weight: 600;
    }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
    <h1>📚 Keyword Library</h1>
    <p>Browse every suspicious phrase LegalGuard looks for</p>
</div>
""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("#### 📚 About this page")
    st.caption("All keywords are matched case-insensitively.")
    st.divider()
    st.markdown("#### 🎯 Impact of keywords")
    st.markdown("""
- **🔴 Blocker keyword** → always **Violation**
- **🟡 Neutral keyword** → upgrades to **Caution**
    """)

total_keywords = sum(len(phrases) for _, phrases in SUSPICIOUS_KEYWORDS.values())
blocker_categories = [cat for cat, (risk, _) in SUSPICIOUS_KEYWORDS.items() if risk == "blocker"]
neutral_categories = [cat for cat, (risk, _) in SUSPICIOUS_KEYWORDS.items() if risk == "neutral"]
blocker_count = sum(len(SUSPICIOUS_KEYWORDS[c][1]) for c in blocker_categories)
neutral_count = sum(len(SUSPICIOUS_KEYWORDS[c][1]) for c in neutral_categories)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total Keywords",      total_keywords)
c2.metric("🔴 Blocker Phrases",  blocker_count, f"{len(blocker_categories)} categories")
c3.metric("🟡 Neutral Phrases",  neutral_count, f"{len(neutral_categories)} categories")
c4.metric("Categories",          len(SUSPICIOUS_KEYWORDS))

st.divider()

st.markdown("### 🔎 Search the library")
search = st.text_input(
    "Filter keywords or categories",
    placeholder="🔎 e.g. 'arbitration', 'perpetual', 'retention'",
    label_visibility="collapsed",
)

def highlight_search(text: str, search_term: str) -> str:
    if not search_term:
        return text
    import re, html
    safe = html.escape(text)
    pattern = re.compile(re.escape(search_term), re.IGNORECASE)
    return pattern.sub(lambda m: f'<span class="match-highlight">{m.group(0)}</span>', safe)


sorted_categories = sorted(
    SUSPICIOUS_KEYWORDS.items(),
    key=lambda x: (0 if x[1][0] == "blocker" else 1, x[0])
)

search_lower = search.lower().strip() if search else ""
any_matches = False

for category, (risk, phrases) in sorted_categories:
    if search_lower:
        matching_phrases = [p for p in phrases
                           if search_lower in p.lower() or search_lower in category.lower()]
        if not matching_phrases:
            continue
    else:
        matching_phrases = phrases

    any_matches = True
    header_class = "category-header-blocker" if risk == "blocker" else "category-header-neutral"
    risk_emoji = "🔴" if risk == "blocker" else "🟡"
    risk_label = "BLOCKER — always flags as Violation" if risk == "blocker" else "NEUTRAL — flags as Caution"

    st.markdown(f"""
<div class="category-header {header_class}">
    <div class="category-title">{risk_emoji} {category}</div>
    <div class="category-subtitle">{risk_label} · {len(matching_phrases)} phrase(s)</div>
</div>
    """, unsafe_allow_html=True)

    chip_class = "chip-blocker" if risk == "blocker" else "chip-neutral"
    chips_html = "".join([
        f'<span class="keyword-chip {chip_class}">{highlight_search(p, search_lower)}</span>'
        for p in matching_phrases
    ])
    st.markdown(chips_html, unsafe_allow_html=True)

if not any_matches and search_lower:
    st.info(f"No keywords match '{search}'. Try 'arbitration', 'retention', or 'license'.")

st.divider()

st.markdown("### 🧪 Test any text against the library")
st.caption("Paste any clause or paragraph below.")

test_text = st.text_area(
    "Text to scan",
    placeholder="Paste any privacy policy text here...",
    height=150,
    label_visibility="collapsed",
)

if test_text and test_text.strip():
    from data.keyword_scanner import scan_clause
    result = scan_clause(test_text)

    if result["matched"]:
        import re, html
        highlighted = html.escape(test_text)
        for phrase in sorted(result["matched_phrases"], key=len, reverse=True):
            pattern = re.compile(re.escape(phrase), re.IGNORECASE)
            highlighted = pattern.sub(
                lambda m: f'<span class="match-highlight">{m.group(0)}</span>',
                highlighted,
            )

        risk = result["risk_level"]
        emoji = "🔴" if risk == "blocker" else "🟡"
        label = "VIOLATION (blocker keyword)" if risk == "blocker" else "CAUTION (neutral keyword)"

        st.success(f"{emoji} **{label}** detected in category **{result['category']}**")

        st.markdown("**Matched phrases:**")
        chip_class = "chip-blocker" if risk == "blocker" else "chip-neutral"
        chips = "".join([
            f'<span class="keyword-chip {chip_class}">{p}</span>'
            for p in result["matched_phrases"]
        ])
        st.markdown(chips, unsafe_allow_html=True)

        st.markdown("**Your text (matches highlighted):**")
        st.markdown(
            f'<div style="background:rgba(30,41,59,0.6);padding:1rem;border-radius:10px;'
            f'border-left:3px solid #6366f1;line-height:1.7;color:#e2e8f0">{highlighted}</div>',
            unsafe_allow_html=True,
        )
    else:
        st.info("✅ No suspicious keywords detected.")

st.divider()
st.markdown("### 📥 Export the library")

export_rows = []
for category, (risk, phrases) in SUSPICIOUS_KEYWORDS.items():
    for phrase in phrases:
        export_rows.append({"category": category, "risk_level": risk, "phrase": phrase})

export_df = pd.DataFrame(export_rows)
csv = export_df.to_csv(index=False).encode("utf-8")

col_csv, col_preview = st.columns([1, 3])
with col_csv:
    st.download_button(
        "📄 Download as CSV", data=csv,
        file_name="legalguard_keyword_library.csv",
        mime="text/csv", use_container_width=True,
    )
with col_preview:
    st.dataframe(export_df, use_container_width=True, height=250, hide_index=True)
