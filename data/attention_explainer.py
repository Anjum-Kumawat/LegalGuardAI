# data/attention_explainer.py — Extract per-word attention weights from Legal-BERT
#
# This gives a visual explanation of WHICH words the model focused on
# when classifying a clause. Uses the CLS token's attention to all other tokens
# in the final encoder layer (the layer that directly feeds the classifier).

import torch
from transformers import AutoTokenizer
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config import BASE_MODEL, MAX_SEQ_LEN, DEVICE

_TOKENIZER = None


def _get_tokenizer():
    global _TOKENIZER
    if _TOKENIZER is None:
        _TOKENIZER = AutoTokenizer.from_pretrained(BASE_MODEL)
    return _TOKENIZER


@torch.no_grad()
def extract_token_attention(text: str, model) -> list:
    """
    Runs the model on `text` with attention output enabled and returns
    a list of (token_word, importance_score) tuples.

    Importance scores are normalized to [0, 1] and aggregated from subword pieces
    back to whole words (so "data" isn't split into "da" + "ta").
    """
    tokenizer = _get_tokenizer()
    device = torch.device(DEVICE if torch.cuda.is_available() else "cpu")

    # Tokenize with offset mapping to know which subwords belong to which word
    enc = tokenizer(
        text,
        max_length=MAX_SEQ_LEN,
        padding="max_length",
        truncation=True,
        return_tensors="pt",
        return_offsets_mapping=True,
    )
    input_ids      = enc["input_ids"].to(device)
    attention_mask = enc["attention_mask"].to(device)
    offsets        = enc["offset_mapping"][0].tolist()

    # Forward pass with attention output
    outputs = model.bert(
        input_ids=input_ids,
        attention_mask=attention_mask,
        output_attentions=True,
    )

    # attentions: tuple of 12 tensors, one per layer, shape [1, 12 heads, seq_len, seq_len]
    # We take the LAST layer, average across heads, look at row 0 (CLS token's attention to others)
    last_layer_attn = outputs.attentions[-1]           # [1, 12, seq_len, seq_len]
    cls_attn = last_layer_attn[0, :, 0, :].mean(dim=0) # [seq_len]  — average over heads
    cls_attn = cls_attn.cpu().numpy()

    # Convert token IDs back to readable tokens
    tokens = tokenizer.convert_ids_to_tokens(input_ids[0].cpu().tolist())

    # Aggregate subwords back to full words using offset mapping
    word_scores = []
    current_word = ""
    current_score = 0.0
    current_count = 0
    last_end = 0

    for i, (token, (start, end)) in enumerate(zip(tokens, offsets)):
        # Skip special tokens and padding
        if start == 0 and end == 0:
            continue

        # Remove wordpiece prefix
        clean_token = token.replace("##", "")

        if token.startswith("##") and current_word:
            # Continuation of previous word
            current_word += clean_token
            current_score += cls_attn[i]
            current_count += 1
        else:
            # New word — flush previous
            if current_word and current_count > 0:
                word_scores.append((current_word, current_score / current_count))
            current_word = clean_token
            current_score = cls_attn[i]
            current_count = 1

    # Flush last word
    if current_word and current_count > 0:
        word_scores.append((current_word, current_score / current_count))

    # Normalize scores to [0, 1]
    if not word_scores:
        return []
    max_score = max(s for _, s in word_scores)
    min_score = min(s for _, s in word_scores)
    score_range = max_score - min_score if max_score > min_score else 1.0

    normalized = [
        (word, (score - min_score) / score_range)
        for word, score in word_scores
    ]

    return normalized


def score_to_html_span(word: str, score: float) -> str:
    """
    Converts a (word, score) pair into a colored HTML span.
    Higher score = darker red background.
    """
    import html as html_lib
    safe_word = html_lib.escape(word)

    # Only highlight above a threshold to reduce visual noise
    if score < 0.3:
        return safe_word

    # Map score to opacity
    opacity = min(1.0, max(0.15, score))
    return (
        f'<span style="background:rgba(239,68,68,{opacity:.2f});'
        f'padding:1px 3px;border-radius:3px;margin:0 1px;'
        f'color:#1e293b;font-weight:{600 if score > 0.6 else 500}">'
        f'{safe_word}</span>'
    )


def render_attention_html(text: str, model) -> str:
    """
    Top-level: takes a clause text and returns HTML with attention-based highlighting.
    """
    try:
        word_scores = extract_token_attention(text, model)
        if not word_scores:
            import html as html_lib
            return html_lib.escape(text)

        html_parts = [score_to_html_span(w, s) for w, s in word_scores]
        return " ".join(html_parts)
    except Exception as e:
        print(f"[attention] Error: {e}")
        import html as html_lib
        return html_lib.escape(text)
