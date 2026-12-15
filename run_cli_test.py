"""Headless check of the whole pipeline (no browser UI): python run_cli_test.py"""
import os
from extractor import read_uploaded_html, extract_text
from detector import run_detection
from ml_model import find_file, load_or_train, predict_segments
pipe, meta = load_or_train()
for f in ("sample_dark_pattern_site.html", "clean_site.html"):
    d = read_uploaded_html(open(find_file(f, "sample_site"), "rb").read())
    t = extract_text(d["html"])
    findings, risk = run_detection(t["segments"], d["html"], t["text"])
    seg, cat = predict_segments(pipe, t["segments"], 0.5)
    print(f, "| segments:", len(t["segments"]), "| rule findings:", len(findings), "| risk:", risk["score"], risk["level"],
          "| ML flagged:", int(cat["Flagged segments"].sum()))
