import re

def clean_text(text: str) -> str:
    text = text.strip()
    text = re.sub(r'\s+', ' ', text)
    text = re.sub(r'[^\x00-\x7F]+', ' ', text)
    return text

def chunk_text(text: str, max_words: int = 80) -> list:
    raw_sentences = re.split(r'(?<=[.!?])\s+', text)
    chunks = []
    for sent in raw_sentences:
        words = sent.split()
        if len(words) <= max_words:
            chunks.append(clean_text(sent))
        else:
            sub_parts = re.split(r';\s*', sent)
            for part in sub_parts:
                if part.strip():
                    chunks.append(clean_text(part))
    chunks = [c for c in chunks if len(c.split()) >= 5]
    return chunks
