import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import streamlit as st
import pandas as pd
import plotly.graph_objects as pgo
from inference.pipeline import generate_health_report
from data.benchmark_data import (
    get_benchmark_sites, get_benchmark_result,
    save_benchmark_result, clear_benchmark_cache,
)
from data.regional_logic import REGION_NAMES, list_available_regions
from ui_common import apply_shared_styles, render_sidebar_nav

st.set_page_config(page_title="Benchmark · LegalGuard AI", page_icon="🏆", layout="wide")

apply_shared_styles()
render_sidebar_nav()

# Page-specific CSS
st.markdown("""
<style>
    .bench-row {
        background: rgba(30,41,59,0.6);
        border: 1px solid rgba(148,163,184,0.15);
        border-radius: 12px;
        padding: 1rem 1.25rem;
        margin-bottom: 0.75rem;
    }
    .bench-row-agree   { border-left: 4px solid #22c55e; }
    .bench-row-disagree { border-left: 4px solid #f59e0b; }
    .bench-row-pending  { border-left: 4px solid #64748b; opacity: 0.6; }

    .grade-box {
        display: inline-block;
        font-size: 1.5rem; font-weight: 800;
        padding: 0.2rem 0.6rem;
        border-radius: 8px;
        margin: 0 0.3rem;
        min-width: 50px;
        text-align: center;
    }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
    <h1>🏆 Benchmark</h1>
    <p>How well does LegalGuard match expert judgment? Test against 10 well-known sites.</p>
</div>
""", unsafe_allow_html=True)

# Sidebar
with st.sidebar:
    st.markdown("#### 🌍 Region")
    region = st.selectbox(
        "Region",
        options=list_available_regions(),
        format_func=lambda r: REGION_NAMES[r],
        label_visibility="collapsed",
        key="bench_region",
    )

    st.divider()
    st.markdown("#### 📊 Expected grades come from:")
    st.caption("""
- ToS;DR (Terms of Service; Didn't Read) community ratings
- Privacy Badger evaluations
- Academic privacy research
- Known brand reputation
    """)

    st.divider()
    if st.button("🗑️ Clear Cache", use_container_width=True,
                 help="Delete cached benchmark results to re-run fresh."):
        clear_benchmark_cache()
        st.success("Cache cleared. Re-run to audit fresh.")
        st.rerun()

# ═══════════════════════════════════════════════════════════
# LOAD BENCHMARK LIST
# ═══════════════════════════════════════════════════════════
sites = get_benchmark_sites()

# Check how many are already cached
cached_count = sum(1 for s in sites if get_benchmark_result(s["url"], region) is not None)

col_info, col_run = st.columns([3, 1])
with col_info:
    st.markdown(f"### 📋 {len(sites)} sites · {REGION_NAMES[region]}")
    st.caption(f"💾 {cached_count}/{len(sites)} cached · "
               f"First run will audit all sites sequentially (~3–5 min).")
with col_run:
    run_all = st.button(
        "▶️ Run Full Benchmark",
        type="primary",
        use_container_width=True,
        help="Audit all uncached sites. Cached results are instant.",
    )

st.divider()

# ═══════════════════════════════════════════════════════════
# RUN BENCHMARK IF REQUESTED
# ═══════════════════════════════════════════════════════════
if run_all:
    progress = st.progress(0.0, text="Starting benchmark...")
    status = st.empty()

    for i, site in enumerate(sites):
        cached = get_benchmark_result(site["url"], region)
        if cached:
            progress.progress((i + 1) / len(sites), text=f"✓ {site['display']} (cached)")
            continue

        status.info(f"🔍 Auditing {site['display']} ({i+1}/{len(sites)})...")
        try:
            report = generate_health_report(site["url"], region)
            if "error" not in report:
                save_benchmark_result(
                    site["url"], region,
                    report["score"], report["summary"], report["total_clauses"],
                )
            else:
                # Store a failure marker
                save_benchmark_result(
                    site["url"], region,
                    {"grade": "ERR", "score": 0, "emoji": "❌", "color": "#64748b"},
                    {"violation": 0, "caution": 0, "compliant": 0}, 0,
                )
        except Exception as e:
            print(f"[benchmark] Error auditing {site['url']}: {e}")
            save_benchmark_result(
                site["url"], region,
                {"grade": "ERR", "score": 0, "emoji": "❌", "color": "#64748b"},
                {"violation": 0, "caution": 0, "compliant": 0}, 0,
            )

        progress.progress((i + 1) / len(sites),
                         text=f"✓ {site['display']} ({i+1}/{len(sites)})")

    progress.empty()
    status.success("✅ Benchmark complete!")
    st.rerun()

# ═══════════════════════════════════════════════════════════
# SHOW RESULTS
# ═══════════════════════════════════════════════════════════
results = []
for site in sites:
    cached = get_benchmark_result(site["url"], region)
    if cached:
        # Check if grade is in expected range
        expected_range = site["expected_range"]
        actual_grade = cached["grade"]
        agrees = actual_grade in expected_range

        results.append({
            **site,
            "actual_grade": actual_grade,
            "actual_score": cached["score"],
            "actual_emoji": cached["emoji"],
            "actual_color": cached["color"],
            "summary":       cached["summary"],
            "total":         cached["total"],
            "agrees":        agrees,
            "audited":       True,
        })
    else:
        results.append({**site, "audited": False, "agrees": None})

# ═══════════════════════════════════════════════════════════
# AGREEMENT STATS
# ═══════════════════════════════════════════════════════════
audited = [r for r in results if r["audited"] and r.get("actual_grade") != "ERR"]
if audited:
    agree_count = sum(1 for r in audited if r["agrees"])
    agreement_pct = 100 * agree_count / len(audited)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("🎯 Agreement Rate", f"{agreement_pct:.0f}%",
              f"{agree_count}/{len(audited)} match expert expectations")
    c2.metric("✅ Sites Audited",   len(audited), f"of {len(sites)}")

    # Best-performing prediction category
    privacy_first = [r for r in audited if r["reputation"] == "privacy-first"]
    bad_actor     = [r for r in audited if r["reputation"] == "bad-actor"]

    if privacy_first:
        pf_avg = sum(r["actual_score"] for r in privacy_first) / len(privacy_first)
        c3.metric("🔒 Privacy-first avg", f"{pf_avg:.1f}/100",
                  "Higher = better (expected)")
    if bad_actor:
        ba_avg = sum(r["actual_score"] for r in bad_actor) / len(bad_actor)
        c4.metric("🚨 Bad-actor avg", f"{ba_avg:.1f}/100",
                  "Lower = better (expected)")

    st.divider()

# ═══════════════════════════════════════════════════════════
# RESULTS TABLE
# ═══════════════════════════════════════════════════════════
st.markdown("### 📊 Site-by-site comparison")

for r in results:
    if not r["audited"]:
        st.markdown(f"""
<div class="bench-row bench-row-pending">
    <b>{r['display']}</b> — not yet audited<br>
    <small>{r['url']} · Expected: {r['expected']} ({', '.join(r['expected_range'])})</small>
</div>
        """, unsafe_allow_html=True)
        continue

    if r.get("actual_grade") == "ERR":
        st.markdown(f"""
<div class="bench-row bench-row-disagree">
    <b>{r['display']}</b> — ❌ audit failed (site blocked scraping)<br>
    <small>{r['url']} · Expected: {r['expected']}</small>
</div>
        """, unsafe_allow_html=True)
        continue

    agree_class = "bench-row-agree" if r["agrees"] else "bench-row-disagree"
    agree_badge = "✅ Matches expert" if r["agrees"] else "⚠️ Doesn't match expert"
    agree_color = "#22c55e" if r["agrees"] else "#f59e0b"

    st.markdown(f"""
<div class="bench-row {agree_class}">
    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:1rem">
        <div>
            <b style="font-size:1.1rem">{r['display']}</b>
            <span style="color:#94a3b8; margin-left:0.5rem">· {r['reputation']}</span><br>
            <small style="color:#94a3b8">{r['notes']}</small>
        </div>
        <div style="text-align:right">
            <span style="color:#94a3b8">Expected:</span>
            <span class="grade-box" style="background:rgba(99,102,241,0.2);color:#a5b4fc">
                {r['expected']}
            </span>
            <span style="color:#94a3b8">→ Got:</span>
            <span class="grade-box" style="background:{r['actual_color']}30;color:{r['actual_color']}">
                {r['actual_emoji']} {r['actual_grade']}
            </span>
            <br>
            <small style="color:{agree_color}">{agree_badge}</small>
        </div>
    </div>
</div>
    """, unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════
# VISUAL COMPARISON
# ═══════════════════════════════════════════════════════════
if audited:
    st.divider()
    st.markdown("### 📈 Visual Comparison")

    # Bar chart: scores with expected ranges
    sites_labels = [r["display"] for r in audited]
    actual_scores = [r["actual_score"] for r in audited]
    actual_colors = [r["actual_color"] for r in audited]

    fig = pgo.Figure()
    fig.add_trace(pgo.Bar(
        x=sites_labels, y=actual_scores,
        marker=dict(color=actual_colors),
        text=[f"{r['actual_emoji']} {r['actual_grade']}" for r in audited],
        textposition="outside", textfont=dict(color="white", size=11),
        hovertemplate="<b>%{x}</b><br>Score: %{y}/100<extra></extra>",
        name="Actual Score",
    ))
    fig.update_layout(
        title=dict(text="LegalGuard Scores by Site (higher = better privacy)",
                   font=dict(size=16, color="white")),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="white"),
        yaxis=dict(range=[0, 110], gridcolor="rgba(148,163,184,0.1)", title="Score"),
        xaxis=dict(title=""), height=450,
        showlegend=False,
        margin=dict(l=20, r=20, t=60, b=60),
    )
    st.plotly_chart(fig, use_container_width=True)

# ═══════════════════════════════════════════════════════════
# EXPLANATION
# ═══════════════════════════════════════════════════════════
st.divider()
st.markdown("### 💡 About this benchmark")
st.markdown("""
**Purpose:** This page validates that LegalGuard's grades align with independent privacy expert judgment.

**Methodology:**
- 10 well-known sites are pre-classified by reputation (privacy-first, non-profit, major brand, streaming, social, bad actor)
- Expected grade ranges come from sources like **ToS;DR**, **Privacy Badger**, and academic research
- LegalGuard audits each site and the grade is checked against the expected range
- The **agreement rate** measures real-world accuracy

**What good agreement (80%+) means:**
- LegalGuard catches known-bad sites (Facebook, TikTok) with low grades
- LegalGuard rewards known-good sites (DuckDuckGo, Signal) with high grades
- The system isn't just randomly flagging things — it aligns with expert consensus

**What disagreements can mean:**
- The scraper couldn't access the full policy (JS-rendered, paywall)
- The site has changed since expert evaluation
- Our model missed subtle language cues (a real limitation to report in defense)

**For your defense:** This is a **validation metric** — concrete evidence your system works.
""")
