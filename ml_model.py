"""TF-IDF + Logistic Regression text classifier (Scikit-learn), persisted with Joblib."""
import os
from datetime import datetime

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report
from sklearn.model_selection import GroupShuffleSplit, train_test_split
from sklearn.pipeline import Pipeline

from detector import CATEGORIES

BASE = os.path.dirname(os.path.abspath(__file__))


def find_file(name, default_dir=""):
    """Find a project file whether it sits in the project root or in its usual sub-folder."""
    for d in ("", "data", "models", "sample_site", ".streamlit"):
        p = os.path.join(BASE, d, name)
        if os.path.exists(p):
            return p
    return os.path.join(BASE, default_dir, name)


DATASET = find_file("sample_dataset.csv", "data")
MODEL_PATH = find_file("dark_pattern_model.joblib", "models")
NEG = "No Dark Pattern"


def build_pipeline():
    return Pipeline([("tfidf", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, lowercase=True, min_df=1)),
                     ("clf", LogisticRegression(max_iter=2000, C=5.0, class_weight="balanced"))])


def train(dataset_path=DATASET, model_path=MODEL_PATH):
    df = pd.read_csv(dataset_path).dropna(subset=["text", "label"])
    if df.empty:
        raise ValueError("Dataset is empty.")
    X, y = df["text"].astype(str), df["label"].astype(str)
    if "group" in df.columns:  # keep paraphrases of the same base phrase on one side of the split
        tr, te = next(GroupShuffleSplit(n_splits=1, test_size=0.25, random_state=42).split(X, y, df["group"]))
        Xtr, Xte, ytr, yte = X.iloc[tr], X.iloc[te], y.iloc[tr], y.iloc[te]
        split = "grouped hold-out (unseen base phrases)"
    else:
        Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.25, stratify=y, random_state=42)
        split = "stratified hold-out"
    pipe = build_pipeline().fit(Xtr, ytr)
    pred = pipe.predict(Xte)
    report = classification_report(yte, pred, output_dict=True, zero_division=0)
    meta = {"accuracy": round(accuracy_score(yte, pred), 3), "n_train": len(Xtr), "n_test": len(Xte), "split": split,
            "per_class": {k: {m: round(v[m], 3) for m in ("precision", "recall", "f1-score")} for k, v in report.items() if k in set(y)},
            "trained_at": datetime.now().strftime("%Y-%m-%d %H:%M"), "dataset": os.path.basename(dataset_path),
            "dataset_source": ", ".join(sorted(df["source"].unique())) if "source" in df.columns else "unknown"}
    final = build_pipeline().fit(X, y)  # final model uses all rows
    os.makedirs(os.path.dirname(model_path), exist_ok=True)
    joblib.dump({"pipeline": final, "meta": meta}, model_path)
    return final, meta


def load_or_train():
    if os.path.exists(MODEL_PATH):
        try:
            d = joblib.load(MODEL_PATH)
            return d["pipeline"], d["meta"]
        except Exception:
            pass
    return train()


def predict_segments(pipe, segments, threshold=0.5):
    """Return (segment_df, category_df). Only labels != 'No Dark Pattern' above threshold count as detections."""
    segs = [s for s in segments if 12 <= len(s) <= 400][:400]
    if not segs:
        return pd.DataFrame(columns=["Text", "Predicted label", "Confidence"]), pd.DataFrame()
    proba = pipe.predict_proba(segs)
    classes = list(pipe.classes_)
    rows = []
    for s, p in zip(segs, proba):
        i = p.argmax()
        rows.append({"Text": s, "Predicted label": classes[i], "Confidence": round(float(p[i]), 3)})
    seg_df = pd.DataFrame(rows)
    flagged = seg_df[(seg_df["Predicted label"] != NEG) & (seg_df["Confidence"] >= threshold)]
    cat_rows = []
    for c in CATEGORIES:
        f = flagged[flagged["Predicted label"] == c]
        cat_rows.append({"Category": c, "Flagged segments": len(f),
                         "Max confidence": float(f["Confidence"].max()) if len(f) else 0.0,
                         "Mean confidence": round(float(f["Confidence"].mean()), 3) if len(f) else 0.0})
    return seg_df, pd.DataFrame(cat_rows)
