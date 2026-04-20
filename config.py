# config.py — Central configuration for LegalGuard AI

# ── Model ──────────────────────────────────────────────────────────────────
BASE_MODEL = "nlpaueb/legal-bert-base-uncased"   # Legal domain pre-trained BERT
MAX_SEQ_LEN = 256                                 # Token limit per clause chunk
BATCH_SIZE  = 16
EPOCHS      = 5
LEARNING_RATE = 2e-5
DEVICE = "cuda"   # Change to "cpu" if no GPU

# ── Paths ──────────────────────────────────────────────────────────────────
DATASET_CACHE_DIR = "data/cache/"
MODEL_SAVE_PATH   = "model/saved/legalguard_model.pt"

# ── Category Labels ────────────────────────────────────────────────────────
# Maps integer indices → human-readable clause categories
CATEGORY_LABELS = {
    0: "Data Collection",
    1: "Third-Party Sharing",
    2: "Data Retention",
    3: "User Rights",
    4: "Liability",
    5: "Arbitration",
    6: "Other",
}

# ── Risk Levels ────────────────────────────────────────────────────────────
RISK_LEVELS = {
    "good":    {"label": "✅ Good",    "color": "green"},
    "neutral": {"label": "⚠️ Neutral", "color": "orange"},
    "blocker": {"label": "🔴 Blocker", "color": "red"},
}
