from datasets import load_dataset
import pandas as pd

def load_tosdr_dataset():
    # UNFAIR-ToS: 50 real ToS from YouTube, Facebook, Ebay, etc.
    # Labels = multi-label list of unfair clause types (0-7); empty list = fair
    dataset = load_dataset("coastalcph/lex_glue", "unfair_tos", split="train")
    df = pd.DataFrame(dataset)

    # Map multi-label list to 3-level risk
    def label_to_risk(labels):
        n = len(labels)
        if n == 0: return "good"
        if n <= 2:  return "neutral"
        return "blocker"

    df["risk_level"] = df["labels"].apply(label_to_risk)

    print(f"[loader] Loaded {len(df)} clauses.")
    print(df["risk_level"].value_counts())
    return df

def split_dataset(df, test_size=0.15):
    from sklearn.model_selection import train_test_split
    train_df, temp = train_test_split(df, test_size=test_size*2, stratify=df["risk_level"], random_state=42)
    val_df, test_df = train_test_split(temp, test_size=0.5, stratify=temp["risk_level"], random_state=42)
    print(f"[split] Train={len(train_df)} | Val={len(val_df)} | Test={len(test_df)}")
    return train_df, val_df, test_df

if __name__ == "__main__":
    df = load_tosdr_dataset()
    print(df.head())
