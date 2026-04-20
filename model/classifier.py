import torch
import torch.nn as nn
from transformers import AutoModel
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config import BASE_MODEL, CATEGORY_LABELS

NUM_RISK_CLASSES = 3
NUM_CAT_CLASSES  = len(CATEGORY_LABELS)

class LegalGuardClassifier(nn.Module):
    def __init__(self, freeze_bert: bool = False):
        super().__init__()
        self.bert = AutoModel.from_pretrained(BASE_MODEL)
        if freeze_bert:
            for param in self.bert.parameters():
                param.requires_grad = False
        hidden_size = self.bert.config.hidden_size
        self.risk_head = nn.Sequential(nn.Dropout(0.3), nn.Linear(hidden_size, 256), nn.ReLU(), nn.Dropout(0.2), nn.Linear(256, NUM_RISK_CLASSES))
        self.cat_head  = nn.Sequential(nn.Dropout(0.3), nn.Linear(hidden_size, 256), nn.ReLU(), nn.Dropout(0.2), nn.Linear(256, NUM_CAT_CLASSES))

    def forward(self, input_ids, attention_mask):
        outputs = self.bert(input_ids=input_ids, attention_mask=attention_mask)
        cls = outputs.last_hidden_state[:, 0, :]
        return self.risk_head(cls), self.cat_head(cls)

def build_model(freeze_bert: bool = False):
    model = LegalGuardClassifier(freeze_bert=freeze_bert)
    total = sum(p.numel() for p in model.parameters() if p.requires_grad)
    print(f"[model] Trainable parameters: {total:,}")
    return model
