import torch
from torch.utils.data import Dataset
from transformers import AutoTokenizer
import pandas as pd
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config import BASE_MODEL, MAX_SEQ_LEN, CATEGORY_LABELS

CATEGORY_TO_IDX = {v: k for k, v in CATEGORY_LABELS.items()}
RISK_TO_IDX = {"good": 0, "neutral": 1, "blocker": 2}

class LegalClauseDataset(Dataset):
    def __init__(self, df: pd.DataFrame, tokenizer):
        self.texts = df["text"].tolist()
        self.risk_labels = [RISK_TO_IDX[r] for r in df["risk_level"].tolist()]
        if "category" in df.columns:
            self.cat_labels = [CATEGORY_TO_IDX.get(c, CATEGORY_TO_IDX["Other"]) for c in df["category"].tolist()]
        else:
            self.cat_labels = [CATEGORY_TO_IDX["Other"]] * len(self.texts)
        self.tokenizer = tokenizer

    def __len__(self):
        return len(self.texts)

    def __getitem__(self, idx):
        encoding = self.tokenizer(self.texts[idx], max_length=MAX_SEQ_LEN, padding="max_length", truncation=True, return_tensors="pt")
        return {
            "input_ids":      encoding["input_ids"].squeeze(0),
            "attention_mask": encoding["attention_mask"].squeeze(0),
            "risk_label":     torch.tensor(self.risk_labels[idx], dtype=torch.long),
            "cat_label":      torch.tensor(self.cat_labels[idx],  dtype=torch.long),
        }
