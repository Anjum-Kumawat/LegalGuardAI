import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import re
import html
import streamlit as st
import pandas as pd
import plotly.graph_objects as pgo
from datetime import datetime

from inference.pipeline import generate_health_report, load_model_and_tokenizer
from data.pdf_report import generate_pdf_report
from data.history import get_recent_audits, delete_all_audits
from data.regional_logic import REGION_NAMES, list_available_regions
from data.qr_generator import generate_qr_png
from data.attention_explainer import render_attention_html
from data.email_report import generate_eml, build_eml_filename

sys.path.insert(0, os.path.dirname(__file__))
from ui_common import apply_shared_styles, render_sidebar_nav

st.set_page_config(page_title="LegalGuard AI", page_icon="⚖️", layout="wide", initial_sidebar_state="expanded")

apply_shared_styles()
render_sidebar_nav()

def highlight_text(text: str, keywords: list, search_term: str = "") -> str:
    safe = html.escape(text)
    for kw in sorted(keywords or [], key=len, reverse=True):
        if not kw:
            continue
        pattern = re.compile(re.escape(kw), re.IGNORECASE)
        safe = pattern.sub(lambda m: f'<span class="citation-highlight">{m.group(0)}</span>', safe)

    if search_term and len(search_term.strip()) >= 2:
        pattern = re.compile(re.escape(search_term.strip()), re.IGNORECASE)
        safe = pattern.sub(lambda m: f'<span class="citation-highlight-search">{m.group(0)}</span>', safe)

    return safe


def filter_clauses(clauses: list, search: str) -> list:
    if not search or not search.strip():
        return clauses
    s = search.lower().strip()
    return [
        c for c in clauses
        if s in c["text"].lower()
        or s in c.get("category", "").lower()
        or any(s in p.lower() for p in c.get("matched_phrases", []))
    ]


# Session state
if "last_report" not in st.session_state:
    st.session_state.last_report = None
if "last_url" not in st.session_state:
    st.session_state.last_url = None
if "last_region" not in st.session_state:
    st.session_state.last_region = None
if "attention_cache" not in st.session_state:
    st.session_state.attention_cache = {}

with st.sidebar:
    st.markdown("#### 🌍 Your Region")
    region = st.selectbox(
        "Select jurisdiction",
        options=list_available_regions(),
        format_func=lambda r: REGION_NAMES[r],
        label_visibility="collapsed",
    )

    st.divider()
    st.markdown("#### 🎯 Confidence Tiers")
    st.markdown("""
- 🟢 **≥ 95%** → Compliant
- 🟡 **73–95%** → Caution
- 🔴 **< 73%** → Violation
- 🚨 Keyword match → Violation
    """)

    st.divider()

    st.markdown("#### 🕒 Recent Audits")
    recent = get_recent_audits(limit=8)
    if recent:
        for audit in recent:
            ts = datetime.fromisoformat(audit["timestamp"]).strftime("%b %d, %H:%M")
            grade_color = {
                "A+":"#10b981","A":"#22c55e","B+":"#84cc16","B":"#a3e635",
                "C+":"#eab308","C":"#f59e0b","D":"#f97316","F":"#ef4444",
            }.get(audit["grade"], "#64748b")
            st.markdown(
                f"""<div class="history-item">
                <b style="color:{grade_color}">{audit['grade']}</b> · {audit['url'][:30]}...<br>
                <span style="color:#94a3b8;font-size:0.75rem">
                {audit['region']} · {audit['total_clauses']} clauses · {ts}
                </span>
                </div>""",
                unsafe_allow_html=True,
            )
        if st.button("🗑️ Clear History", use_container_width=True):
            delete_all_audits()
            st.rerun()
    else:
        st.caption("No audits yet.")

    st.divider()
    st.caption("Built with PyTorch • HuggingFace • Streamlit")

# Hero
st.markdown("""
<div class="hero" style="padding: 2.5rem 2rem;">
    <h1 style="font-size: 3rem;">⚖️ LegalGuard AI</h1>
    <p style="font-size: 1.1rem;">Hybrid AI + rule-based auditor — compliance in seconds across 6 jurisdictions</p>
</div>
""", unsafe_allow_html=True)

col1, col2 = st.columns([5, 1])
with col1:
    url = st.text_input("URL",
        placeholder="🔗  Paste a website URL  —  e.g. https://www.facebook.com",
        label_visibility="collapsed")
with col2:
    go_btn = st.button("🔍 Audit", type="primary", use_container_width=True)

if go_btn and url:
    with st.spinner("🔍 Scraping → 🌐 Translating → 🤖 Batch classifying → 🔎 Keyword scan..."):
        report = generate_health_report(url.strip(), region)

    if "error" in report:
        st.error(f"❌ {report['error']}")
        st.stop()

    st.session_state.last_report = report
    st.session_state.last_url = url.strip()
    st.session_state.last_region = region
    st.session_state.attention_cache = {}

if st.session_state.last_report is not None:
    report = st.session_state.last_report
    url = st.session_state.last_url
    region = st.session_state.last_region

    if report["was_translated"]:
        st.info(f"🌐 Detected **{report['lang_name']}** — automatically translated to English.")
    else:
        st.success(f"🌐 Policy language: **{report['lang_name']}** — no translation needed.")

    col_stats1, col_stats2 = st.columns(2)
    with col_stats1:
        st.info(f"🔎 **{report['keyword_triggered']}** clauses matched suspicious keywords")
    with col_stats2:
        st.warning(f"🎯 Tiers: ≥{report['high_cutoff']}% Compliant · {report['low_cutoff']}–{report['high_cutoff']}% Caution · <{report['low_cutoff']}% Violation")

    st.markdown(f"📄 **Source:** [{report['policy_url']}]({report['policy_url']})  ·  🌍 **Region:** {REGION_NAMES[region]}")
    st.divider()

    score = report["score"]
    st.markdown(
        f'''<div class="score-card">
            <div class="score-grade" style="color:{score["color"]}">{score["emoji"]} {score["grade"]}</div>
            <div class="score-number">Score: {score["score"]}/100</div>
            <div class="score-desc">{score["description"]}</div>
        </div>''',
        unsafe_allow_html=True,
    )

    # ═══ EXPORT BUTTONS ROW ═══
    export_col1, export_col2, qr_col = st.columns([2, 2, 1])

    # Generate PDF once (reuse for email too)
    try:
        pdf_bytes = generate_pdf_report(report, score, url, region)
        safe_filename = re.sub(r'[^a-zA-Z0-9]+', '_', url.replace('https://','').replace('http://','')[:40])
        pdf_filename = f"LegalGuard_{safe_filename}_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf"
    except Exception as e:
        pdf_bytes = None
        pdf_filename = None
        st.warning(f"⚠️ PDF generation error: {e}")

    with export_col1:
        if pdf_bytes:
            st.download_button(
                label="📄 Download PDF Report",
                data=pdf_bytes,
                file_name=pdf_filename,
                mime="application/pdf",
                use_container_width=True,
            )

    with export_col2:
        # ═══ NEW: EMAIL BUTTON (.eml download) ═══
        if pdf_bytes:
            with st.expander("📧 Email Report", expanded=False):
                st.caption("Generate a ready-to-send email file with the PDF attached.")
                eml_col1, eml_col2 = st.columns(2)
                with eml_col1:
                    recipient = st.text_input("To:", value="recipient@example.com", key="email_to")
                with eml_col2:
                    sender = st.text_input("From:", value="you@example.com", key="email_from")

                try:
                    eml_bytes = generate_eml(
                        to_email=recipient,
                        from_email=sender,
                        site_url=url,
                        region=REGION_NAMES[region],
                        score_info=score,
                        summary=report["summary"],
                        total_clauses=report["total_clauses"],
                        policy_url=report["policy_url"],
                        pdf_bytes=pdf_bytes,
                        pdf_filename=pdf_filename,
                    )
                    st.download_button(
                        label="📧 Download .eml (opens in any mail app)",
                        data=eml_bytes,
                        file_name=build_eml_filename(url),
                        mime="message/rfc822",
                        use_container_width=True,
                    )
                    st.caption("💡 Open the .eml file in Outlook, Apple Mail, or Thunderbird — the PDF is already attached.")
                except Exception as e:
                    st.error(f"Email generation failed: {e}")

    with qr_col:
        try:
            qr_bytes = generate_qr_png(report["policy_url"] or url, box_size=4)
            st.image(qr_bytes, caption="📱 Scan policy", width=120)
        except Exception:
            pass

    st.divider()

    st.markdown('<div class="section-title">📊 Confidence Overview</div>', unsafe_allow_html=True)

    total = report["total_clauses"] or 1
    red_pct    = 100 * report["summary"]["violation"] / total
    yellow_pct = 100 * report["summary"]["caution"]   / total
    green_pct  = 100 * report["summary"]["compliant"] / total

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("🔴 Violations",    report["summary"]["violation"], f"{red_pct:.1f}%")
    c2.metric("🟡 Caution",       report["summary"]["caution"],   f"{yellow_pct:.1f}%")
    c3.metric("🟢 Compliant",     report["summary"]["compliant"], f"{green_pct:.1f}%")
    c4.metric("📋 Total Clauses", total)

    col_a, col_b = st.columns([1, 1])
    with col_a:
        fig = pgo.Figure(data=[pgo.Pie(
            labels=["Violations", "Caution", "Compliant"],
            values=[report["summary"]["violation"], report["summary"]["caution"], report["summary"]["compliant"]],
            hole=0.6,
            marker=dict(colors=["#ef4444", "#f59e0b", "#22c55e"], line=dict(color="#0f172a", width=3)),
            textfont=dict(size=14, color="white"),
        )])
        fig.update_layout(
            title=dict(text="Distribution by Confidence Tier", font=dict(size=16, color="white")),
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="white"), height=400, showlegend=True,
            legend=dict(orientation="h", yanchor="bottom", y=-0.1, xanchor="center", x=0.5),
        )
        st.plotly_chart(fig, use_container_width=True)

    with col_b:
        cat_counts = {}
        for item in report["flagged"]:
            cat_counts[item["category"]] = cat_counts.get(item["category"], 0) + 1
        if cat_counts:
            cat_df = pd.DataFrame({"Category": list(cat_counts.keys()), "Count": list(cat_counts.values())}).sort_values("Count", ascending=True)
            fig2 = pgo.Figure(data=[pgo.Bar(
                y=cat_df["Category"], x=cat_df["Count"], orientation="h",
                marker=dict(color=cat_df["Count"], colorscale="Viridis", showscale=False),
                text=cat_df["Count"], textposition="outside", textfont=dict(color="white"),
            )])
            fig2.update_layout(
                title=dict(text="Clauses by Category", font=dict(size=16, color="white")),
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                font=dict(color="white"),
                xaxis=dict(gridcolor="rgba(148,163,184,0.1)"),
                yaxis=dict(gridcolor="rgba(148,163,184,0.1)"),
                height=400, margin=dict(l=0, r=40, t=50, b=0),
            )
            st.plotly_chart(fig2, use_container_width=True)

    st.markdown('<div class="section-title">📋 Flagged Clauses</div>', unsafe_allow_html=True)

    search_col1, search_col2 = st.columns([4, 1])
    with search_col1:
        search_term = st.text_input(
            "Search within clauses",
            placeholder="🔎 Search by keyword, phrase, or category",
            label_visibility="collapsed",
        )
    with search_col2:
        st.caption("Tip: yellow = search · red underline = keyword")

    all_clauses = filter_clauses(report["flagged"], search_term)
    violations  = [c for c in all_clauses if c["confidence_tab"] == "violation"]
    cautions    = [c for c in all_clauses if c["confidence_tab"] == "caution"]
    compliants  = [c for c in all_clauses if c["confidence_tab"] == "compliant"]

    if search_term and len(search_term.strip()) >= 2:
        st.caption(f"🔎 Showing **{len(all_clauses)}** of {total} clauses matching *'{search_term}'*")

    tab_all, tab_red, tab_yellow, tab_green = st.tabs([
        f"All ({len(all_clauses)})",
        f"🔴 Violations ({len(violations)})",
        f"🟡 Caution ({len(cautions)})",
        f"🟢 Compliant ({len(compliants)})",
    ])

    def render_clause(item, region, search="", key_prefix=""):
        tab_to_pill = {"violation": "pill-red", "caution": "pill-yellow", "compliant": "pill-green"}
        tab_to_emoji = {"violation": "🔴", "caution": "🟡", "compliant": "🟢"}
        tab_to_label = {"violation": "VIOLATION", "caution": "CAUTION", "compliant": "COMPLIANT"}

        tab = item["confidence_tab"]
        emoji = tab_to_emoji[tab]
        pill_class = tab_to_pill[tab]
        label = tab_to_label[tab]

        header = f"{emoji}  **{item['category']}**  —  {item['text'][:85]}..."
        with st.expander(header):
            st.markdown(
                f'<span class="pill {pill_class}">{label}</span>'
                f'<span class="pill pill-blue">AI Confidence: {int(item["ai_confidence"]*100)}%</span>'
                f'<span class="pill pill-purple">AI Verdict: {item["ai_risk"].upper()}</span>',
                unsafe_allow_html=True,
            )
            st.markdown("")
            st.caption(f"💬 {item['override_reason']}")

            if item["matched_phrases"]:
                st.markdown("**🔎 Suspicious phrases detected:**")
                keyword_html = " ".join([f'<span class="keyword-tag">{html.escape(p)}</span>' for p in item["matched_phrases"]])
                st.markdown(keyword_html, unsafe_allow_html=True)
                st.markdown("")

            st.markdown("**📜 Clause text:**")
            full_highlighted = highlight_text(item["text"], item.get("matched_phrases", []), search)
            st.markdown(f'<div class="clause-quote">{full_highlighted}</div>', unsafe_allow_html=True)

            clause_key = f"attn_{key_prefix}_{hash(item['text'][:100])}"
            if st.button("🧠 Show AI reasoning (attention heatmap)", key=clause_key, use_container_width=False):
                st.session_state.attention_cache[clause_key] = "pending"
                st.rerun()

            if st.session_state.attention_cache.get(clause_key) == "pending":
                with st.spinner("🧠 Computing BERT attention weights..."):
                    try:
                        model, _ = load_model_and_tokenizer()
                        attn_html = render_attention_html(item["text"], model)
                        st.session_state.attention_cache[clause_key] = attn_html
                    except Exception as e:
                        st.session_state.attention_cache[clause_key] = f"ERROR: {e}"
                    st.rerun()

            cached = st.session_state.attention_cache.get(clause_key)
            if cached and cached != "pending":
                if cached.startswith("ERROR:"):
                    st.warning(cached)
                else:
                    st.markdown("**🧠 AI attention heatmap** — darker red = BERT focused more on that word:")
                    st.markdown(
                        f'<div style="background:rgba(254,252,232,0.95);padding:1rem;'
                        f'border-radius:8px;line-height:2;border:1px solid rgba(148,163,184,0.2)">'
                        f'{cached}</div>',
                        unsafe_allow_html=True,
                    )

            st.markdown(f"**⚖️ {REGION_NAMES[region]} Regulation:** `{item['regulation']}`")
            st.info(f"💡 **Why it matters:** {item['explanation']}")

    with tab_all:
        if all_clauses:
            for i, item in enumerate(all_clauses): render_clause(item, region, search_term, key_prefix=f"all{i}")
        else:
            st.info("No clauses match your search.")
    with tab_red:
        if violations:
            for i, item in enumerate(violations): render_clause(item, region, search_term, key_prefix=f"red{i}")
        else:
            st.success("🎉 No violations detected!" if not search_term else "No violations match your search.")
    with tab_yellow:
        if cautions:
            for i, item in enumerate(cautions): render_clause(item, region, search_term, key_prefix=f"yel{i}")
        else:
            st.info("No caution-level clauses.")
    with tab_green:
        if compliants:
            for i, item in enumerate(compliants): render_clause(item, region, search_term, key_prefix=f"grn{i}")
        else:
            st.info("No high-confidence compliant clauses.")

elif go_btn:
    st.warning("⚠️ Please enter a URL first.")
else:
    st.markdown("### 🚀 How it works")
    c1, c2, c3, c4 = st.columns(4)
    c1.markdown("#### 1️⃣ Scrape")
    c1.caption("Auto-finds the Privacy Policy on the URL you give it.")
    c2.markdown("#### 2️⃣ Translate")
    c2.caption("Detects the language and translates to English if needed.")
    c3.markdown("#### 3️⃣ Classify")
    c3.caption("Fine-tuned Legal-BERT + keyword red-flag scanner.")
    c4.markdown("#### 4️⃣ Audit")
    c4.caption("Maps every clause against your region's privacy law.")

    st.divider()
    st.markdown("### 🌍 Supported Jurisdictions")
    for region_code, region_name in REGION_NAMES.items():
        st.markdown(f"- {region_name}")
