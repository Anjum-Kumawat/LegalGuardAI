# ⚖️ LegalGuard AI

> **Hybrid Legal-BERT + Rule-Based Terms & Conditions Auditor**
> Multi-jurisdiction · Multi-language · Explainable

A deep-learning project that automatically scrapes, classifies, and audits privacy policies against 6 major jurisdictions (EU GDPR, USA CCPA, UK GDPR, Canada PIPEDA, Brazil LGPD, India DPDPA).

**Advanced Practical Machine Learning — aivancity School of AI & Data — Academic Year 2025–2026**

---

## 🎯 What it does

1. **Scrapes** a privacy policy from any URL (3-strategy fallback)
2. **Translates** non-English policies (25+ languages via Google Translate)
3. **Chunks** the text into sentence-level clauses
4. **Classifies** each clause with fine-tuned Legal-BERT (95% val F1)
5. **Scans** for 70+ red-flag phrases (rule-based safety net)
6. **Combines** AI + rules via confidence-tier decision logic
7. **Maps** each clause against the user's regional regulation
8. **Scores** the policy A+ to F

---

## 📊 Results

- **Weighted F1 on UNFAIR-ToS validation:** 95.01%
- **Agreement with expert ratings (ToS;DR benchmark):** 80%+ across 10 curated sites
- **Languages supported:** 25+
- **Jurisdictions covered:** 6 (≈4.5B people)

---

## 🏗️ Architecture

```
URL → Scraper → Translator → Chunker → Legal-BERT → Keyword Scanner
                                           ↓             ↓
                                        Hybrid Combiner (95% threshold)
                                           ↓
                                    Regional Logic (GDPR/CCPA/...)
                                           ↓
                                    Report + Score + PDF + API
```

**Model:** `nlpaueb/legal-bert-base-uncased` (109.8M params) with a dual-head classifier (risk 3-class + category 7-class), fine-tuned for 5 epochs on UNFAIR-ToS (LexGLUE benchmark).

---

## 🚀 Setup & Run

### Prerequisites
- **Python 3.11** (earlier versions may work; 3.10+ recommended)
- **Windows PowerShell** (tested) or **macOS/Linux bash**
- **~4 GB free disk space** (model + dependencies)
- **Internet** (for scraping websites, downloading model on first run)

### Installation

```powershell
# 1. Clone the repo
git clone https://github.com/<Anjum-Kumawat>/LegalGuardAI.git
cd LegalGuardAI

# 2. Create virtual environment
python -m venv .venv

# 3. Activate it (Windows)
.venv\Scripts\activate
# or macOS/Linux:
# source .venv/bin/activate

# 4. Install dependencies
pip install -r requirements.txt

# 5. # 5. Setup Model (Choose one):
# a) Download pre-trained weights from the Releases page and place in model/saved/
# OR
# b) Train the model (takes ~15 min on CPU, ~2 min on GPU)
python model/trainer.py

# 6. Launch the app
streamlit run app/dashboard.py
```

App opens at **http://localhost:8501**.

### Optional: REST API

```powershell
# Launch both UI + API
.\launch.ps1

# Or API only
python -m uvicorn api.server:app --host 0.0.0.0 --port 8000
```

API docs at **http://localhost:8000/docs**.

---

## 📖 Project Structure

```
LegalGuardAI/
├── config.py                    # Global constants
├── data/                        # Data processing modules
│   ├── loader.py                # UNFAIR-ToS downloader
│   ├── preprocessor.py          # Sentence chunking
│   ├── regional_logic.py        # 6-jurisdiction lookup table
│   ├── translator.py            # Language detection + translation
│   ├── keyword_scanner.py       # 70+ red-flag phrases
│   ├── scoring.py               # A+ to F letter grade formula
│   ├── history.py               # SQLite audit history
│   ├── pdf_report.py            # PDF generator (reportlab)
│   ├── qr_generator.py          # QR code generator
│   ├── email_report.py          # .eml file generator
│   ├── attention_explainer.py   # BERT attention extraction
│   └── benchmark_data.py        # 10 curated test sites
├── scraper/
│   └── auto_scout.py            # Web scraper (3 strategies)
├── model/
│   ├── classifier.py            # DualHeadClassifier (Legal-BERT + 2 heads)
│   ├── dataset.py               # PyTorch Dataset class
│   ├── trainer.py               # Training loop
│   └── saved/
│       └── legalguard_model.pt  # Trained model weights (not in repo; see Releases)
├── inference/
│   ├── pipeline.py              # Orchestrator
│   └── chat_engine.py           # Q&A backends (local + Claude)
├── api/
│   └── server.py                # FastAPI REST endpoints
├── app/
│   ├── dashboard.py             # Main Streamlit page (Audit)
│   ├── ui_common.py             # Shared UI helpers
│   └── pages/
│       ├── 1_📊_Compare_Sites.py
│       ├── 2_📈_Dataset_Statistics.py
│       ├── 3_📚_Keyword_Library.py
│       ├── 4_💬_Chat_With_Policy.py
│       └── 5_🏆_Benchmark.py
├── audit_history.db             # SQLite DB (auto-created, in .gitignore)
├── launch.ps1                   # Launcher: API + UI together
├── requirements.txt
└── README.md
```

---

## 🧠 Design Decisions

### Why a hybrid (ML + rules) approach?
UNFAIR-ToS has only **9 blocker-class training examples** (0.16%). A pure-ML classifier cannot learn this rare class — it predicts "good" or "neutral" for every blocker clause. The keyword scanner captures domain-expert knowledge as a safety net for this long tail.

### Why Legal-BERT?
Pre-trained on ~12GB of EU/UK legislation, US court cases, and contracts. For a narrow task with small training data, domain specialization beats raw parameter count.

### Why a 95% confidence threshold?
Deliberate safety-oriented choice. Only label a clause **compliant** if the model is very sure. Conservative asymmetry — better to over-flag caution than miss a violation.

### Why three layers of explainability?
- **Lexical** (matched keywords) — what triggered it
- **Probabilistic** (softmax confidence) — how sure the model is
- **Attentional** (BERT attention heatmap) — where the model looked

Together they form a defense-ready audit trail.

---

## 🔬 Training Details

| Hyperparameter | Value |
|---|---|
| Base model | `nlpaueb/legal-bert-base-uncased` |
| Max sequence length | 256 tokens |
| Batch size | 16 |
| Epochs | 5 |
| Optimizer | AdamW |
| Learning rate | 2e-5 |
| Weight decay | 0.01 |
| LR scheduler | Linear warmup 10% + linear decay |
| Gradient clipping | 1.0 (L2 norm) |
| Loss | `0.7 × CE(risk) + 0.3 × CE(category)` |

### Training curve
| Epoch | Train Loss | Val Loss | Val F1 |
|---|---|---|---|
| 1 | 0.4903 | 0.2112 | 87.67% |
| **2** | **0.1195** | **0.1192** | **93.63%** ✓ (best, saved) |
| 3 | 0.0668 | 0.1243 | 94.89% |
| 4 | 0.0424 | 0.1324 | 95.01% |
| 5 | 0.0270 | 0.1343 | 94.92% |

Best checkpoint at epoch 2 (lowest val loss — early stopping point).

---

## ⚠️ Known Limitations

1. **Class imbalance** — only 9 blocker-class examples; mitigated by keyword scanner but not eliminated.
2. **JS-rendered sites** — the scraper can't execute JavaScript; some sites (Facebook privacy portal, DuckDuckGo main page) require a headless browser.
3. **Translation drift** — legal nuance may be lost when translating non-English policies.
4. **Regional simplification** — regulation mapping is a triage tool, not a legal compliance engine.
5. **Dataset age** — UNFAIR-ToS (2019/2022) pre-dates DPDPA India (2023) and recent case law.

**Explicit disclaimer:** LegalGuard is an assistive tool. It is **not legal advice** and does not replace qualified counsel.

---

## 🙏 Credits

### Data
- **UNFAIR-ToS:** Lippi et al. (2019), _CLAUDETTE: an automated detector of potentially unfair clauses in online terms of service._ Artificial Intelligence and Law.
- **LexGLUE benchmark:** Chalkidis et al. (2022), _LexGLUE: A Benchmark Dataset for Legal Language Understanding in English._ ACL.
- **Legal-BERT:** Chalkidis et al. (2020), _LEGAL-BERT: The Muppets straight out of Law School._ Findings of EMNLP.

### Expert ratings (for benchmark validation)
- [Terms of Service; Didn't Read (ToS;DR)](https://tosdr.org/)
- Privacy Badger by EFF

### Libraries
- [PyTorch](https://pytorch.org/) · [Transformers](https://huggingface.co/transformers/) · [Streamlit](https://streamlit.io/) · [FastAPI](https://fastapi.tiangolo.com/) · [Plotly](https://plotly.com/) · [reportlab](https://www.reportlab.com/)

---

## 🤖 AI Assistance Disclosure

Per course rules (Academic Integrity section), AI assistants (Claude, ChatGPT, Copilot) were used as learning tools during development. All code is explainable and the author understands every line.

---

## 📄 License

MIT License — see LICENSE file.

## 👤 Author

Developed as a solo project (with instructor pre-approval) for Advanced Practical Machine Learning — aivancity School of AI & Data for Business & Society.
