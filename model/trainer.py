import torch
import torch.nn as nn
from torch.utils.data import DataLoader
from transformers import AutoTokenizer, get_linear_schedule_with_warmup
from sklearn.metrics import classification_report
from tqdm import tqdm
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config import BATCH_SIZE, EPOCHS, LEARNING_RATE, DEVICE, MODEL_SAVE_PATH, BASE_MODEL
from model.classifier import build_model
from model.dataset import LegalClauseDataset

def compute_combined_loss(risk_logits, cat_logits, risk_labels, cat_labels, risk_weight=0.7):
    ce = nn.CrossEntropyLoss()
    return risk_weight * ce(risk_logits, risk_labels) + (1 - risk_weight) * ce(cat_logits, cat_labels)

def train_epoch(model, loader, optimizer, scheduler, device):
    model.train()
    total_loss = 0.0
    for batch in tqdm(loader, desc="  Training", leave=False):
        input_ids      = batch["input_ids"].to(device)
        attention_mask = batch["attention_mask"].to(device)
        risk_labels    = batch["risk_label"].to(device)
        cat_labels     = batch["cat_label"].to(device)
        optimizer.zero_grad()
        risk_logits, cat_logits = model(input_ids, attention_mask)
        loss = compute_combined_loss(risk_logits, cat_logits, risk_labels, cat_labels)
        loss.backward()
        nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
        optimizer.step()
        scheduler.step()
        total_loss += loss.item()
    return total_loss / len(loader)

@torch.no_grad()
def evaluate(model, loader, device):
    model.eval()
    total_loss, all_preds, all_labels = 0.0, [], []
    for batch in tqdm(loader, desc="  Evaluating", leave=False):
        input_ids      = batch["input_ids"].to(device)
        attention_mask = batch["attention_mask"].to(device)
        risk_labels    = batch["risk_label"].to(device)
        cat_labels     = batch["cat_label"].to(device)
        risk_logits, cat_logits = model(input_ids, attention_mask)
        total_loss += compute_combined_loss(risk_logits, cat_logits, risk_labels, cat_labels).item()
        all_preds.extend(risk_logits.argmax(dim=-1).cpu().tolist())
        all_labels.extend(risk_labels.cpu().tolist())
    report = classification_report(all_labels, all_preds, target_names=["good", "neutral", "blocker"], output_dict=True)
    return total_loss / len(loader), report

def train(train_df, val_df):
    device    = torch.device(DEVICE if torch.cuda.is_available() else "cpu")
    tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL)
    train_loader = DataLoader(LegalClauseDataset(train_df, tokenizer), batch_size=BATCH_SIZE, shuffle=True)
    val_loader   = DataLoader(LegalClauseDataset(val_df,   tokenizer), batch_size=BATCH_SIZE)
    model     = build_model().to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=LEARNING_RATE, weight_decay=0.01)
    total_steps = len(train_loader) * EPOCHS
    scheduler   = get_linear_schedule_with_warmup(optimizer, num_warmup_steps=int(0.1 * total_steps), num_training_steps=total_steps)
    best_val_loss = float("inf")
    for epoch in range(1, EPOCHS + 1):
        print(f"\nEpoch {epoch}/{EPOCHS}")
        train_loss       = train_epoch(model, train_loader, optimizer, scheduler, device)
        val_loss, report = evaluate(model, val_loader, device)
        print(f"  Train Loss: {train_loss:.4f} | Val Loss: {val_loss:.4f}")
        print(f"  Val F1 (weighted): {report['weighted avg']['f1-score']:.4f}")
        if val_loss < best_val_loss:
            best_val_loss = val_loss
            torch.save(model.state_dict(), MODEL_SAVE_PATH)
            print(f"  Saved best model -> {MODEL_SAVE_PATH}")
    return model

if __name__ == "__main__":
    from data.loader import load_tosdr_dataset, split_dataset
    df = load_tosdr_dataset()
    train_df, val_df, _ = split_dataset(df)
    train(train_df, val_df)
