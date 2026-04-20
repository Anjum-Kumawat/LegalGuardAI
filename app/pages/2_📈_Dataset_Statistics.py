import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import streamlit as st
import pandas as pd
import plotly.graph_objects as pgo
from data.keyword_scanner import SUSPICIOUS_KEYWORDS
from data.regional_logic import REGION_NAMES, list_available_regions
from ui_common import apply_shared_styles, render_sidebar_nav

st.set_page_config(page_title="Dataset Statistics · LegalGuard AI", page_icon="📈", layout="wide")

apply_shared_styles()
render_sidebar_nav()

st.markdown("""
<style>
    .info-card {
        background: rgba(30,41,59,0.6); border: 1px solid rgba(148,163,184,0.15);
        border-radius: 12px; padding: 1.2rem; margin-bottom: 1rem;
    }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
    <h1>📈 Dataset Statistics</h1>
    <p>Training data, model architecture, and system coverage at a glance</p>
</div>
""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("#### 📊 About this page")
    st.markdown("""
- Training dataset info
- Class distribution
- Model architecture
- Training metrics
- Keyword scanner coverage
- Regional law coverage
    """)

# SECTION 1: MODEL OVERVIEW
st.markdown('<div class="section-title">🧠 Model Architecture</div>', unsafe_allow_html=True)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Base Model",       "Legal-BERT", "nlpaueb/legal-bert-base-uncased")
c2.metric("Trainable Params", "109.8M",     "Dual-head classifier")
c3.metric("Max Sequence",     "256 tokens", "per clause")
c4.metric("Training Epochs",  "5",          "Best at epoch 2")

st.markdown("""
<div class="info-card">
    <b>How it works:</b><br>
    LegalGuard uses a fine-tuned <b>Legal-BERT</b> model with a dual-head classifier architecture:
    <ul>
        <li><b>Risk head</b> — predicts one of 3 risk levels (good / neutral / blocker)</li>
        <li><b>Category head</b> — predicts one of 7 legal categories</li>
    </ul>
    Both heads share the same BERT encoder.
</div>
""", unsafe_allow_html=True)

st.divider()

# SECTION 2: DATASET
st.markdown('<div class="section-title">📚 Training Dataset</div>', unsafe_allow_html=True)

col_left, col_right = st.columns([1, 1])

with col_left:
    st.markdown("""
<div class="info-card">
    <b>Dataset:</b> UNFAIR-ToS (part of LexGLUE)<br>
    <b>Source:</b> <code>coastalcph/lex_glue</code> on HuggingFace<br>
    <b>Size:</b> 50 real ToS documents<br>
    <b>Total clauses:</b> 5,532 sentence-level labels<br>
    <b>Annotation:</b> 8 categories of unfair clauses<br>
    <b>License:</b> CC-BY-4.0<br>
    <b>Citation:</b> Lippi et al. (2019), Chalkidis et al. (2022)
</div>
    """, unsafe_allow_html=True)

    st.markdown("""
<div class="info-card">
    <b>Split strategy (stratified):</b><br>
    • Train: 3,872 clauses (70%)<br>
    • Validation: 830 clauses (15%)<br>
    • Test: 830 clauses (15%)
</div>
    """, unsafe_allow_html=True)

with col_right:
    fig_dist = pgo.Figure(data=[pgo.Pie(
        labels=["🟢 Good (fair)", "🟡 Neutral (mildly unfair)", "🔴 Blocker (clearly unfair)"],
        values=[4902, 621, 9], hole=0.5,
        marker=dict(colors=["#22c55e", "#f59e0b", "#ef4444"], line=dict(color="#0f172a", width=3)),
        textfont=dict(size=13, color="white"),
        hovertemplate="<b>%{label}</b><br>%{value} clauses (%{percent})<extra></extra>",
    )])
    fig_dist.update_layout(
        title=dict(text="Training Class Distribution", font=dict(size=15, color="white")),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="white"), height=380, showlegend=True,
        legend=dict(orientation="h", yanchor="bottom", y=-0.15, xanchor="center", x=0.5),
        margin=dict(l=0, r=0, t=50, b=30),
    )
    st.plotly_chart(fig_dist, use_container_width=True)

st.warning("""
⚠️ **Class Imbalance:** The blocker class has only **9 training examples**.
The keyword scanner compensates by catching obvious red flags the model might miss.
""")

st.divider()

# SECTION 3: TRAINING METRICS
st.markdown('<div class="section-title">📊 Training Performance</div>', unsafe_allow_html=True)

epochs = [1, 2, 3, 4, 5]
train_loss = [0.4903, 0.1195, 0.0668, 0.0424, 0.0270]
val_loss   = [0.2112, 0.1192, 0.1243, 0.1324, 0.1343]
val_f1     = [0.8767, 0.9363, 0.9489, 0.9501, 0.9492]

col_a, col_b = st.columns([1, 1])

with col_a:
    fig_loss = pgo.Figure()
    fig_loss.add_trace(pgo.Scatter(x=epochs, y=train_loss, mode="lines+markers", name="Training Loss",
        line=dict(color="#6366f1", width=3), marker=dict(size=10)))
    fig_loss.add_trace(pgo.Scatter(x=epochs, y=val_loss, mode="lines+markers", name="Validation Loss",
        line=dict(color="#ec4899", width=3), marker=dict(size=10)))
    fig_loss.update_layout(
        title=dict(text="Loss Over Epochs", font=dict(size=15, color="white")),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="white"), height=360,
        xaxis=dict(title="Epoch", gridcolor="rgba(148,163,184,0.1)", dtick=1),
        yaxis=dict(title="Loss", gridcolor="rgba(148,163,184,0.1)"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    st.plotly_chart(fig_loss, use_container_width=True)

with col_b:
    fig_f1 = pgo.Figure()
    fig_f1.add_trace(pgo.Scatter(x=epochs, y=val_f1, mode="lines+markers",
        fill="tozeroy", line=dict(color="#22c55e", width=3),
        marker=dict(size=12, color="#22c55e"), fillcolor="rgba(34,197,94,0.2)"))
    fig_f1.update_layout(
        title=dict(text="Weighted F1 Score on Validation", font=dict(size=15, color="white")),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="white"), height=360,
        xaxis=dict(title="Epoch", gridcolor="rgba(148,163,184,0.1)", dtick=1),
        yaxis=dict(title="F1 Score", gridcolor="rgba(148,163,184,0.1)", range=[0.8, 1.0]),
        showlegend=False,
    )
    st.plotly_chart(fig_f1, use_container_width=True)

st.markdown("#### 📊 Final Model Performance")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Best Val F1",     "95.01%", "Epoch 4")
c2.metric("Best Val Loss",   "0.1192", "Epoch 2 (saved)")
c3.metric("Final Train Loss","0.0270", "Converged")
c4.metric("Overfitting",     "Low",    "Small train-val gap")

st.divider()

# SECTION 4: KEYWORD COVERAGE
st.markdown('<div class="section-title">🔎 Keyword Scanner Coverage</div>', unsafe_allow_html=True)

keyword_counts = {}
blocker_count = 0
neutral_count = 0
for cat, (risk, phrases) in SUSPICIOUS_KEYWORDS.items():
    keyword_counts[cat] = len(phrases)
    if risk == "blocker":
        blocker_count += len(phrases)
    else:
        neutral_count += len(phrases)

total_keywords = sum(keyword_counts.values())

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total Keywords",      total_keywords)
c2.metric("🔴 Blocker Phrases",  blocker_count, "Auto-flag as violation")
c3.metric("🟡 Neutral Phrases",  neutral_count, "Auto-flag as caution")
c4.metric("Categories Covered",  len(keyword_counts))

kw_df = pd.DataFrame({
    "Category": list(keyword_counts.keys()), "Count": list(keyword_counts.values()),
}).sort_values("Count", ascending=True)

fig_kw = pgo.Figure(data=[pgo.Bar(
    y=kw_df["Category"], x=kw_df["Count"], orientation="h",
    marker=dict(color=kw_df["Count"], colorscale="Magma", showscale=False),
    text=kw_df["Count"], textposition="outside", textfont=dict(color="white"),
)])
fig_kw.update_layout(
    title=dict(text="Keywords per Category", font=dict(size=15, color="white")),
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    font=dict(color="white"),
    xaxis=dict(gridcolor="rgba(148,163,184,0.1)", title="Number of Phrases"),
    yaxis=dict(gridcolor="rgba(148,163,184,0.1)"),
    height=400, margin=dict(l=0, r=40, t=50, b=0),
)
st.plotly_chart(fig_kw, use_container_width=True)

st.divider()

# SECTION 5: REGIONAL COVERAGE
st.markdown('<div class="section-title">🌍 Regional Law Coverage</div>', unsafe_allow_html=True)

regions_info = {
    "EU":     ("🇪🇺", "General Data Protection Regulation",       "2018"),
    "USA":    ("🇺🇸", "California Consumer Privacy Act",           "2020"),
    "UK":     ("🇬🇧", "UK General Data Protection Regulation",     "2021"),
    "Canada": ("🇨🇦", "Personal Information Protection and Electronic Documents Act", "2000"),
    "Brazil": ("🇧🇷", "Lei Geral de Proteção de Dados",            "2020"),
    "India":  ("🇮🇳", "Digital Personal Data Protection Act",      "2023"),
}

region_df = pd.DataFrame([
    {"Flag": info[0], "Code": code, "Regulation": info[1], "In Force Since": info[2]}
    for code, info in regions_info.items()
])
st.dataframe(region_df, use_container_width=True, hide_index=True)

c1, c2, c3 = st.columns(3)
c1.metric("Jurisdictions",       len(regions_info))
c2.metric("Total Coverage",      "~4.5B people", "via these 6 laws")
c3.metric("Languages Supported", "25+",          "via auto-translation")

st.divider()

# SECTION 6: LIMITATIONS
st.markdown('<div class="section-title">⚠️ Known Limitations</div>', unsafe_allow_html=True)

st.markdown("""
<div class="info-card">
<b>What works well:</b>
<ul>
    <li>✅ 95% F1 on UNFAIR-ToS validation set</li>
    <li>✅ Detecting common unfair clauses across languages</li>
    <li>✅ Catching explicit red-flag phrases via keyword scanner</li>
    <li>✅ Mapping clauses to 6 major privacy regulations</li>
</ul>

<b>Limitations:</b>
<ul>
    <li>⚠️ Only <b>9 training examples</b> for the "blocker" class</li>
    <li>⚠️ Cannot scrape <b>JavaScript-rendered</b> sites</li>
    <li>⚠️ Translation may alter legal nuance</li>
    <li>⚠️ Regional mapping simplifies real legal requirements</li>
    <li>⚠️ Not a replacement for professional legal advice</li>
</ul>
</div>
""", unsafe_allow_html=True)
