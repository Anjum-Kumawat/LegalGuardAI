import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import streamlit as st
import pandas as pd
import plotly.graph_objects as pgo

from inference.pipeline import generate_health_report
from data.regional_logic import REGION_NAMES, list_available_regions
from ui_common import apply_shared_styles, render_sidebar_nav

st.set_page_config(page_title="Compare Sites · LegalGuard AI", page_icon="📊", layout="wide")

apply_shared_styles()
render_sidebar_nav()

# Custom CSS for compare page
st.markdown("""
<style>
    .compare-card {
        background: rgba(30,41,59,0.6); backdrop-filter: blur(10px);
        border: 1px solid rgba(148,163,184,0.15);
        border-radius: 14px; padding: 1.5rem; margin-bottom: 1rem;
    }
    .compare-grade { font-size: 3.5rem; font-weight: 900; line-height: 1; margin: 0; }
    .compare-site {
        color: #cbd5e1; font-size: 0.9rem;
        overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
    }
    .compare-stats { color: #94a3b8; font-size: 0.85rem; margin-top: 0.5rem; }
</style>
""", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════
# SESSION STATE
# ═══════════════════════════════════════════════════════════
if "comparison_results" not in st.session_state:
    st.session_state.comparison_results = []

# ═══════════════════════════════════════════════════════════
# HERO
# ═══════════════════════════════════════════════════════════
st.markdown("""
<div class="hero">
    <h1>📊 Compare Sites</h1>
    <p>Audit multiple websites side-by-side to see who has the worst privacy policy</p>
</div>
""", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════
# SIDEBAR
# ═══════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("#### 🌍 Region")
    region = st.selectbox(
        "Select region",
        options=list_available_regions(),
        format_func=lambda r: REGION_NAMES[r],
        label_visibility="collapsed",
        key="compare_region",
    )

    st.divider()
    st.markdown("#### 💡 Tips")
    st.markdown("""
- All sites compared in **same jurisdiction**
- Works best with 3-5 sites
- Use the quick-add buttons →
    """)

    st.divider()
    if st.session_state.comparison_results:
        if st.button("🗑️ Clear Comparison", use_container_width=True):
            st.session_state.comparison_results = []
            st.rerun()

# ═══════════════════════════════════════════════════════════
# ADD SITE
# ═══════════════════════════════════════════════════════════
st.markdown("### ➕ Add sites to compare")
col_input, col_btn = st.columns([5, 1])

with col_input:
    new_url = st.text_input(
        "URL",
        placeholder="🔗  Paste a website URL",
        label_visibility="collapsed",
        key="compare_url_input",
    )
with col_btn:
    add_btn = st.button(
        "➕ Add",
        type="primary",
        use_container_width=True,
        disabled=(len(st.session_state.comparison_results) >= 5),
    )

st.caption("**Quick add:**")
quick_sites = ["https://www.netflix.com", "https://www.spotify.com", "https://www.linkedin.com",
               "https://www.facebook.com", "https://policies.google.com/privacy"]
quick_cols = st.columns(len(quick_sites))
for i, quick_url in enumerate(quick_sites):
    with quick_cols[i]:
        display_name = quick_url.replace("https://www.", "").replace("https://", "").split("/")[0]
        if st.button(f"+ {display_name}", key=f"quick_{i}", use_container_width=True,
                     disabled=(len(st.session_state.comparison_results) >= 5
                              or any(r["url"] == quick_url for r in st.session_state.comparison_results))):
            new_url = quick_url
            add_btn = True

if add_btn and new_url:
    url_clean = new_url.strip()
    if any(r["url"] == url_clean for r in st.session_state.comparison_results):
        st.warning(f"⚠️ {url_clean} is already in the comparison.")
    elif len(st.session_state.comparison_results) >= 5:
        st.warning("⚠️ Maximum of 5 sites reached. Remove one to add another.")
    else:
        with st.spinner(f"🔍 Auditing {url_clean}..."):
            report = generate_health_report(url_clean, region)

        if "error" in report:
            st.error(f"❌ Could not audit {url_clean}: {report['error']}")
        else:
            st.session_state.comparison_results.append({
                "url":         url_clean,
                "display":     url_clean.replace("https://www.", "").replace("https://", "").split("/")[0],
                "score":       report["score"],
                "summary":     report["summary"],
                "total":       report["total_clauses"],
                "lang":        report["lang_name"],
                "translated":  report["was_translated"],
                "policy_url":  report["policy_url"],
                "keywords":    report["keyword_triggered"],
                "region":      region,
            })
            st.success(f"✅ Added {url_clean}")
            st.rerun()

st.divider()

# ═══════════════════════════════════════════════════════════
# COMPARISON
# ═══════════════════════════════════════════════════════════
results = st.session_state.comparison_results

if not results:
    st.info("👆 Add at least 2 sites above to start comparing.")
    st.markdown("### 🎯 What you'll see")
    col1, col2, col3 = st.columns(3)
    col1.markdown("#### 🏆 Letter-grade ranking")
    col1.caption("See which site protects users best at a glance")
    col2.markdown("#### 📊 Side-by-side charts")
    col2.caption("Compare violation/caution/compliant visually")
    col3.markdown("#### 🔎 Category breakdown")
    col3.caption("Identify which sites have the most of each issue")
    st.stop()

st.markdown(f"### 🏆 {len(results)} site(s) compared · {REGION_NAMES[region]}")

cols = st.columns(min(len(results), 5))
for i, r in enumerate(results):
    with cols[i]:
        color = r["score"]["color"]
        st.markdown(f"""
<div class="compare-card">
    <div style="text-align:center">
        <div class="compare-grade" style="color:{color}">{r['score']['grade']}</div>
        <div style="color:{color};font-size:0.85rem;font-weight:600">{r['score']['score']}/100</div>
        <div class="compare-site" title="{r['url']}"><b>{r['display']}</b></div>
        <div class="compare-stats">
            {r['total']} clauses<br>
            🔴 {r['summary']['violation']} · 🟡 {r['summary']['caution']} · 🟢 {r['summary']['compliant']}
        </div>
    </div>
</div>
""", unsafe_allow_html=True)
        if st.button("✕ Remove", key=f"rm_{i}", use_container_width=True):
            st.session_state.comparison_results.pop(i)
            st.rerun()

st.divider()

if len(results) >= 2:
    st.markdown("### 📊 Overall Score Ranking")
    score_df = pd.DataFrame([
        {"Site": r["display"], "Score": r["score"]["score"], "Grade": r["score"]["grade"], "Color": r["score"]["color"]}
        for r in sorted(results, key=lambda x: -x["score"]["score"])
    ])

    fig_rank = pgo.Figure(data=[pgo.Bar(
        x=score_df["Site"], y=score_df["Score"],
        marker=dict(color=score_df["Color"]),
        text=[f"{g}<br>{s}/100" for g, s in zip(score_df["Grade"], score_df["Score"])],
        textposition="outside", textfont=dict(color="white", size=12),
        hovertemplate="<b>%{x}</b><br>Score: %{y}/100<extra></extra>",
    )])
    fig_rank.update_layout(
        title=dict(text="Privacy Score by Site (higher = better)", font=dict(size=16, color="white")),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="white"),
        yaxis=dict(range=[0, 110], gridcolor="rgba(148,163,184,0.1)", title="Score"),
        xaxis=dict(title=""), height=420,
        margin=dict(l=20, r=20, t=60, b=20),
    )
    st.plotly_chart(fig_rank, use_container_width=True)

    st.markdown("### 🎯 Breakdown by Confidence Tier")

    sites = [r["display"] for r in results]
    violations = [r["summary"]["violation"] for r in results]
    cautions   = [r["summary"]["caution"]   for r in results]
    compliants = [r["summary"]["compliant"] for r in results]

    fig_stack = pgo.Figure(data=[
        pgo.Bar(name="🔴 Violations", x=sites, y=violations, marker_color="#ef4444"),
        pgo.Bar(name="🟡 Caution",    x=sites, y=cautions,   marker_color="#f59e0b"),
        pgo.Bar(name="🟢 Compliant",  x=sites, y=compliants, marker_color="#22c55e"),
    ])
    fig_stack.update_layout(
        barmode="stack",
        title=dict(text="Clause Counts by Tier", font=dict(size=16, color="white")),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="white"),
        yaxis=dict(gridcolor="rgba(148,163,184,0.1)", title="Number of Clauses"),
        xaxis=dict(title=""), height=420,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(l=20, r=20, t=60, b=20),
    )
    st.plotly_chart(fig_stack, use_container_width=True)

    st.markdown("### 📈 Percentage Distribution")

    pct_violations = [100 * r["summary"]["violation"] / max(r["total"], 1) for r in results]
    pct_cautions   = [100 * r["summary"]["caution"]   / max(r["total"], 1) for r in results]
    pct_compliants = [100 * r["summary"]["compliant"] / max(r["total"], 1) for r in results]

    fig_pct = pgo.Figure(data=[
        pgo.Bar(name="🔴 Violations %", x=sites, y=pct_violations, marker_color="#ef4444",
                text=[f"{p:.0f}%" for p in pct_violations], textposition="inside"),
        pgo.Bar(name="🟡 Caution %",    x=sites, y=pct_cautions,   marker_color="#f59e0b",
                text=[f"{p:.0f}%" for p in pct_cautions],   textposition="inside"),
        pgo.Bar(name="🟢 Compliant %",  x=sites, y=pct_compliants, marker_color="#22c55e",
                text=[f"{p:.0f}%" for p in pct_compliants], textposition="inside"),
    ])
    fig_pct.update_layout(
        barmode="stack",
        title=dict(text="Percentage Breakdown (100% stacked)", font=dict(size=16, color="white")),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="white"),
        yaxis=dict(range=[0, 100], gridcolor="rgba(148,163,184,0.1)", title="Percentage"),
        xaxis=dict(title=""), height=420,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(l=20, r=20, t=60, b=20),
    )
    st.plotly_chart(fig_pct, use_container_width=True)

    st.markdown("### 📋 Detailed Comparison Table")

    table_df = pd.DataFrame([
        {
            "Rank": i + 1, "Site": r["display"],
            "Grade": f"{r['score']['emoji']} {r['score']['grade']}",
            "Score": f"{r['score']['score']}/100",
            "Violations": r["summary"]["violation"],
            "Caution": r["summary"]["caution"],
            "Compliant": r["summary"]["compliant"],
            "Total": r["total"], "Keywords": r["keywords"], "Language": r["lang"],
        }
        for i, r in enumerate(sorted(results, key=lambda x: -x["score"]["score"]))
    ])
    st.dataframe(table_df, use_container_width=True, hide_index=True)

    best = max(results, key=lambda r: r["score"]["score"])
    worst = min(results, key=lambda r: r["score"]["score"])
    if best["url"] != worst["url"]:
        col_best, col_worst = st.columns(2)
        with col_best:
            st.success(f"🏆 **Best**: {best['display']} — {best['score']['emoji']} {best['score']['grade']} ({best['score']['score']}/100)")
        with col_worst:
            st.error(f"🚨 **Worst**: {worst['display']} — {worst['score']['emoji']} {worst['score']['grade']} ({worst['score']['score']}/100)")

else:
    st.info("Add at least 2 sites to see comparison charts.")
