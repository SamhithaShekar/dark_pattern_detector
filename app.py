"""Dark Pattern Detection and Risk Analysis - Streamlit dashboard."""
import os
from datetime import datetime

import altair as alt
import pandas as pd
import streamlit as st

from detector import CATEGORIES, RULES, run_detection
from extractor import ExtractionError, extract_text, fetch_url, read_uploaded_html
from ml_model import NEG, load_or_train, predict_segments, train

st.set_page_config(page_title="Dark Pattern Detection", page_icon="🛡️", layout="wide")

BLUE, PURPLE, CYAN = "#4f8cff", "#8b5cf6", "#22d3ee"
LEVEL_COLOR = {"Low": "#22c55e", "Medium": "#f59e0b", "High": "#ef4444"}
PAGES = ["Home", "Website Scanner", "Detection Results", "Risk Analysis", "ML Predictions", "Download Reports", "About"]
SAMPLE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sample_site", "sample_dark_pattern_site.html")
DISCLAIMER = ("Risk scores are **heuristic and illustrative**. They come from keyword rules and simple weights and "
              "require expert and empirical validation before any real-world use.")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Sora:wght@400;600;700&family=IBM+Plex+Sans:wght@400;500&display=swap');
html, body, [class*="css"], .stMarkdown, button, input, textarea {font-family:'IBM Plex Sans',sans-serif;}
h1,h2,h3,h4 {font-family:'Sora',sans-serif; letter-spacing:-0.01em;}
.stApp {background: radial-gradient(1200px 600px at 85% -10%, rgba(139,92,246,.18), transparent 60%),
                    radial-gradient(900px 500px at -10% 10%, rgba(79,140,255,.14), transparent 60%), #080b1a;}
[data-testid="stSidebar"] {background:#0a0e22; border-right:1px solid #1c2348;}
.block-container {padding-top:2rem; max-width:1250px;}
.card {background:linear-gradient(160deg,#111737,#0d1230); border:1px solid #232b5c; border-radius:18px; padding:20px 22px; margin-bottom:14px;}
.card h4 {margin:0 0 6px 0; color:#fff;} .card p {margin:0; color:#a9b2d6; font-size:.93rem; line-height:1.5;}
.kpi {background:#0f1430; border:1px solid #232b5c; border-radius:16px; padding:16px 18px;}
.kpi .v {font-family:'Sora'; font-size:1.9rem; font-weight:700; background:linear-gradient(90deg,#4f8cff,#8b5cf6); -webkit-background-clip:text; color:transparent;}
.kpi .l {color:#8e98c4; font-size:.85rem;}
.hero {border:1px solid #2b3470; border-radius:24px; padding:38px 40px; margin-bottom:18px;
       background:linear-gradient(120deg,rgba(79,140,255,.18),rgba(139,92,246,.20)),#0d1230;}
.hero h1 {font-size:2.5rem; margin:0 0 10px 0; color:#fff;} .hero p {color:#b7c0e6; max-width:720px; font-size:1.05rem;}
.pill {display:inline-block; padding:3px 12px; border-radius:999px; font-size:.8rem; font-weight:600; color:#fff;}
.evidence {border-left:3px solid #8b5cf6; background:#0c1130; padding:8px 12px; border-radius:0 10px 10px 0; margin:6px 0; color:#d5dbf5; font-size:.92rem;}
.evidence small {color:#8e98c4;}
.warn {border:1px solid #5b4a1c; background:#1d1a0d; color:#f2d98a; border-radius:12px; padding:10px 14px; font-size:.9rem;}
div.stButton > button, div.stDownloadButton > button {border-radius:12px; border:0; color:#fff; font-weight:600;
    background:linear-gradient(90deg,#4f8cff,#8b5cf6);} 
div.stButton > button:hover, div.stDownloadButton > button:hover {filter:brightness(1.12); color:#fff;}
[data-testid="stMetric"] {background:#0f1430; border:1px solid #232b5c; border-radius:14px; padding:12px 16px;}
@media (max-width:800px){.hero{padding:22px}.hero h1{font-size:1.7rem}}
</style>""", unsafe_allow_html=True)

ss = st.session_state
ss.setdefault("page", "Home")
ss.setdefault("result", None)


@st.cache_resource(show_spinner="Loading ML model...")
def get_model():
    return load_or_train()


def goto(p):
    ss["page"] = p


def pill(text, color):
    return f'<span class="pill" style="background:{color}">{text}</span>'


def card(title, body):
    st.markdown(f'<div class="card"><h4>{title}</h4><p>{body}</p></div>', unsafe_allow_html=True)


def kpi(col, value, label):
    col.markdown(f'<div class="kpi"><div class="v">{value}</div><div class="l">{label}</div></div>', unsafe_allow_html=True)


def chart_theme(c):
    return c.configure_view(strokeWidth=0).configure(background="transparent").configure_axis(
        labelColor="#a9b2d6", titleColor="#a9b2d6", gridColor="#1c2348", domainColor="#232b5c").configure_legend(labelColor="#a9b2d6", titleColor="#a9b2d6")


def need_result():
    if not ss["result"]:
        st.info("No scan yet. Run a scan first.")
        st.button("Go to Website Scanner", on_click=goto, args=("Website Scanner",))
        return None
    return ss["result"]


def analyse(raw, source_label):
    pipe, _ = get_model()
    ex = extract_text(raw["html"])
    findings, risk = run_detection(ex["segments"], raw["html"], ex["text"])
    ss["result"] = {"source": raw.get("url") or source_label, "title": ex["title"] or raw.get("title", ""), "method": raw["method"],
                    "warnings": raw.get("warnings", []), "text": ex["text"], "segments": ex["segments"], "findings": findings,
                    "risk": risk, "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}


# ---------------------------------------------------------------- sidebar
with st.sidebar:
    st.markdown("### 🛡️ DarkPattern**Scan**")
    st.caption("Detection and risk analysis")
    st.radio("Navigate", PAGES, key="page", label_visibility="collapsed")
    st.divider()
    r = ss["result"]
    if r:
        st.markdown(f"**Last scan**  \n{r['source'][:38]}")
        st.markdown(pill(f"{r['risk']['level']} · {r['risk']['score']}/100", LEVEL_COLOR[r['risk']['level']]), unsafe_allow_html=True)
    else:
        st.caption("No scan yet.")
page = ss["page"]

# ---------------------------------------------------------------- Home
if page == "Home":
    st.markdown("""<div class="hero"><h1>Find the tricks hidden in a web page.</h1>
    <p>Paste a URL or upload an HTML file. The app extracts the page text, checks it against curated dark pattern rules,
    runs a separate TF-IDF machine-learning classifier, and turns the evidence into a heuristic risk score.</p></div>""", unsafe_allow_html=True)
    st.button("Start a scan", on_click=goto, args=("Website Scanner",))
    c = st.columns(4)
    n_kw = sum(len(v["keywords"]) for v in RULES.values())
    kpi(c[0], "5", "dark pattern categories"); kpi(c[1], str(n_kw), "rule keywords / patterns")
    kpi(c[2], "2", "detection techniques"); kpi(c[3], str(len(ss["result"]["findings"])) if ss["result"] else "-", "findings in last scan")
    st.markdown("#### Categories covered")
    cols = st.columns(3)
    for i, cat in enumerate(CATEGORIES):
        with cols[i % 3]:
            card(cat, RULES[cat]["why"])
    st.markdown("#### How it works")
    c = st.columns(4)
    for col, (t, b) in zip(c, [("Extract", "Playwright renders the page; BeautifulSoup pulls the readable text."),
                               ("Rule-based", "Phrases and HTML structure are matched to categories with evidence."),
                               ("Machine learning", "TF-IDF + Logistic Regression classifies each text segment."),
                               ("Risk score", "Weighted heuristic from 0-100, Low / Medium / High.")]):
        with col:
            card(t, b)

# ---------------------------------------------------------------- Scanner
elif page == "Website Scanner":
    st.title("Website Scanner")
    t1, t2, t3 = st.tabs(["Scan a URL", "Upload HTML", "Try the sample page"])
    with t1:
        url = st.text_input("Website URL", placeholder="https://example.com")
        use_pw = st.checkbox("Use Playwright (renders JavaScript). Falls back to plain HTTP if not installed.", value=True)
        if st.button("Analyse URL"):
            try:
                with st.spinner("Fetching and analysing..."):
                    analyse(fetch_url(url, use_pw), url)
                st.success("Analysis complete. Open Detection Results from the sidebar.")
            except ExtractionError as e:
                st.error(str(e))
            except Exception as e:
                st.error(f"Unexpected error: {e}")
    with t2:
        up = st.file_uploader("HTML file", type=["html", "htm"])
        if st.button("Analyse uploaded file"):
            if up is None:
                st.error("Please choose an HTML file first.")
            else:
                try:
                    analyse(read_uploaded_html(up.getvalue()), up.name)
                    ss["result"]["source"] = up.name
                    st.success("Analysis complete. Open Detection Results from the sidebar.")
                except ExtractionError as e:
                    st.error(str(e))
                except Exception as e:
                    st.error(f"Unexpected error: {e}")
    with t3:
        st.write("A deliberately manipulative test shop is included in `sample_site/`.")
        if st.button("Analyse sample page"):
            with open(SAMPLE, "rb") as f:
                analyse(read_uploaded_html(f.read()), "sample_dark_pattern_site.html")
            st.success("Analysis complete. Open Detection Results from the sidebar.")
    r = ss["result"]
    if r:
        st.divider()
        st.markdown(f"**Latest:** {r['source']} · extracted with {r['method']} · {len(r['segments'])} text segments")
        for w in r["warnings"]:
            st.warning(w)
        with st.expander("Extracted readable text"):
            st.text_area("Text", r["text"], height=250, label_visibility="collapsed")

# ---------------------------------------------------------------- Results
elif page == "Detection Results":
    st.title("Detection Results (rule-based)")
    r = need_result()
    if r:
        f = pd.DataFrame(r["findings"])
        c = st.columns(4)
        kpi(c[0], str(len(f)), "total findings")
        kpi(c[1], str(f["category"].nunique() if len(f) else 0) + " / 5", "categories detected")
        kpi(c[2], str(len(r["segments"])), "segments analysed"); kpi(c[3], r["method"].split(" (")[0], "extraction method")
        if f.empty:
            st.success("No rule-based dark patterns were detected in this page's text.")
        else:
            counts = f.groupby("category").size().reindex(CATEGORIES, fill_value=0).reset_index(name="Findings")
            ch = alt.Chart(counts).mark_bar(cornerRadiusEnd=6).encode(
                y=alt.Y("category:N", sort="-x", title=None), x=alt.X("Findings:Q", title="Findings"),
                color=alt.Color("category:N", legend=None, scale=alt.Scale(range=[BLUE, PURPLE, CYAN, "#6366f1", "#a78bfa"])),
                tooltip=["category", "Findings"]).properties(height=240)
            st.altair_chart(chart_theme(ch), width="stretch")
            for cat in CATEGORIES:
                sub = f[f["category"] == cat]
                if sub.empty:
                    continue
                with st.expander(f"{cat}  ·  {len(sub)} finding(s)", expanded=True):
                    st.caption(RULES[cat]["why"])
                    for _, row in sub.iterrows():
                        st.markdown(f'<div class="evidence">{row["evidence"]}<br><small>{row["method"]} · matched: {row["matched"]}</small></div>', unsafe_allow_html=True)
            st.dataframe(f.rename(columns={"category": "Category", "method": "Method", "evidence": "Evidence", "matched": "Matched"}),
                         width="stretch", hide_index=True)

# ---------------------------------------------------------------- Risk
elif page == "Risk Analysis":
    st.title("Risk Analysis")
    r = need_result()
    if r:
        risk = r["risk"]; col = LEVEL_COLOR[risk["level"]]
        a, b = st.columns([1, 1.4])
        with a:
            g = pd.DataFrame({"part": ["score", "rest"], "v": [risk["score"], 100 - risk["score"]]})
            arc = alt.Chart(g).mark_arc(innerRadius=70, outerRadius=100, cornerRadius=8).encode(
                theta=alt.Theta("v:Q", stack=True), color=alt.Color("part:N", legend=None, scale=alt.Scale(domain=["score", "rest"], range=[col, "#1a2150"])), tooltip=[])
            txt = alt.Chart(pd.DataFrame({"t": [f"{risk['score']}"]})).mark_text(size=44, color="#fff", fontWeight="bold", font="Sora").encode(text="t:N")
            st.altair_chart(chart_theme((arc + txt).properties(height=230)), width="stretch")
            st.markdown(f"<div style='text-align:center'>{pill(risk['level'] + ' risk', col)}  <span style='color:#a9b2d6'>out of 100</span></div>", unsafe_allow_html=True)
        with b:
            rows = [{"Category": c, "Points": v["contribution"], "Max": v["max"]} for c, v in risk["per_category"].items()]
            d = pd.DataFrame(rows)
            base = alt.Chart(d).encode(y=alt.Y("Category:N", sort=None, title=None))
            ch = base.mark_bar(color="#1a2150", cornerRadiusEnd=6).encode(x=alt.X("Max:Q", title="Points")) + \
                 base.mark_bar(color=PURPLE, cornerRadiusEnd=6).encode(x="Points:Q", tooltip=["Category", "Points", "Max"])
            st.altair_chart(chart_theme(ch.properties(height=260)), width="stretch")
        st.markdown(f'<div class="warn">⚠️ {DISCLAIMER}</div>', unsafe_allow_html=True)
        st.markdown("#### Why each detected pattern may be problematic")
        any_hit = False
        for cat, v in risk["per_category"].items():
            if v["evidence_count"]:
                any_hit = True
                ev = [x for x in r["findings"] if x["category"] == cat][:3]
                st.markdown(f"**{cat}** — {v['evidence_count']} piece(s) of evidence, {v['contribution']} / {v['max']} points")
                st.write(RULES[cat]["why"])
                for e in ev:
                    st.markdown(f'<div class="evidence">{e["evidence"]}</div>', unsafe_allow_html=True)
        if not any_hit:
            st.success("No patterns detected, so the heuristic risk is 0. This does not prove the page is free of dark patterns (visual and behavioural tricks are not captured by text rules).")
        with st.expander("How the score is calculated"):
            st.write("Each category has a fixed weight (Misdirection 20, Forced Continuity 25, Social Proof 20, Interface Interference 15, "
                     "Consent Asymmetry 20; total 100). If a category has evidence, it earns 40% of its weight plus up to 60% more as the "
                     "number of distinct pieces of evidence grows (capped at 5). Levels: Low < 34, Medium 34-66, High ≥ 67. The weights are "
                     "illustrative choices, not empirically derived.")

# ---------------------------------------------------------------- ML
elif page == "ML Predictions":
    st.title("ML Predictions")
    st.caption("Independent from the rule-based results: TF-IDF features + Logistic Regression, saved/loaded with Joblib.")
    pipe, meta = get_model()
    r = need_result()
    st.markdown(f'<div class="warn">⚠️ The bundled model is trained on a <b>synthetic demonstration dataset</b> ({meta["dataset_source"]}), '
                f'not a real-world validated corpus. Confidence scores are model probabilities, not proof.</div>', unsafe_allow_html=True)
    c = st.columns(4)
    kpi(c[0], f"{meta['accuracy']:.0%}", "hold-out accuracy (synthetic)"); kpi(c[1], str(meta["n_train"]), "training rows (hold-out run)")
    kpi(c[2], str(meta["n_test"]), "test rows"); kpi(c[3], meta["trained_at"].split()[0], "trained on")
    with st.expander("Per-class metrics and retraining"):
        st.caption(f"Split: {meta['split']}")
        st.dataframe(pd.DataFrame(meta["per_class"]).T, width="stretch")
        if st.button("Retrain model from data/sample_dataset.csv"):
            with st.spinner("Training..."):
                train(); get_model.clear()
            st.success("Model retrained and saved. Reloading..."); st.rerun()
    if r:
        thr = st.slider("Confidence threshold", 0.3, 0.95, 0.5, 0.05)
        seg_df, cat_df = predict_segments(pipe, r["segments"], thr)
        ss["ml"] = (seg_df, cat_df)
        if seg_df.empty:
            st.warning("No usable text segments for the classifier.")
        else:
            st.markdown("#### Predicted categories")
            ch = alt.Chart(cat_df).mark_bar(cornerRadiusEnd=6).encode(
                y=alt.Y("Category:N", sort=None, title=None), x=alt.X("Max confidence:Q", scale=alt.Scale(domain=[0, 1])),
                color=alt.value(PURPLE), tooltip=list(cat_df.columns)).properties(height=240)
            st.altair_chart(chart_theme(ch), width="stretch")
            st.dataframe(cat_df, width="stretch", hide_index=True)
            st.markdown("#### Segment-level predictions")
            only = st.checkbox("Show only segments flagged as dark patterns", value=True)
            show = seg_df[(seg_df["Predicted label"] != NEG) & (seg_df["Confidence"] >= thr)] if only else seg_df
            st.dataframe(show.sort_values("Confidence", ascending=False), width="stretch", hide_index=True)
            dist = seg_df["Predicted label"].value_counts().reset_index()
            dist.columns = ["Label", "Segments"]
            pie = alt.Chart(dist).mark_arc(innerRadius=55).encode(theta="Segments:Q", color=alt.Color("Label:N", scale=alt.Scale(scheme="purples")), tooltip=["Label", "Segments"])
            st.altair_chart(chart_theme(pie.properties(height=260)), width="stretch")

# ---------------------------------------------------------------- Reports
elif page == "Download Reports":
    st.title("Download Reports")
    r = need_result()
    if r:
        pipe, meta = get_model()
        seg_df, cat_df = predict_segments(pipe, r["segments"], 0.5)
        rows = [{"Section": "Summary", "Category": "", "Method": "Heuristic risk", "Evidence / Text": f"Source: {r['source']}",
                 "Matched / Label": r["risk"]["level"], "Score / Confidence": r["risk"]["score"], "Notes": "Heuristic score out of 100; requires validation"}]
        for cat, v in r["risk"]["per_category"].items():
            rows.append({"Section": "Risk by category", "Category": cat, "Method": "Weighted heuristic", "Evidence / Text": f"{v['evidence_count']} evidence item(s)",
                         "Matched / Label": "", "Score / Confidence": v["contribution"], "Notes": RULES[cat]["why"]})
        for f in r["findings"]:
            rows.append({"Section": "Rule-based detection", "Category": f["category"], "Method": f["method"], "Evidence / Text": f["evidence"],
                         "Matched / Label": f["matched"], "Score / Confidence": None, "Notes": RULES[f["category"]]["why"]})
        for _, s in seg_df.iterrows():
            if s["Predicted label"] != NEG and s["Confidence"] >= 0.5:
                rows.append({"Section": "ML prediction (synthetic-data model)", "Category": s["Predicted label"], "Method": "TF-IDF + Logistic Regression",
                             "Evidence / Text": s["Text"], "Matched / Label": s["Predicted label"], "Score / Confidence": s["Confidence"], "Notes": "Threshold 0.5"})
        rep = pd.DataFrame(rows)
        rep["Score / Confidence"] = pd.to_numeric(rep["Score / Confidence"], errors="coerce")
        rep.insert(0, "Scan time", r["time"])
        st.dataframe(rep, width="stretch", hide_index=True)
        st.download_button("Download detailed CSV report", rep.to_csv(index=False).encode("utf-8-sig"),
                           file_name=f"dark_pattern_report_{datetime.now():%Y%m%d_%H%M%S}.csv", mime="text/csv")
        st.download_button("Download extracted text (.txt)", r["text"].encode("utf-8"), file_name="extracted_text.txt")
        st.caption(DISCLAIMER)

# ---------------------------------------------------------------- About
else:
    st.title("About the Project")
    st.markdown("**Dark Pattern Detection and Risk Analysis** is a college project that finds manipulative design in web pages "
                "using classical text analysis and machine learning.")
    c = st.columns(2)
    with c[0]:
        card("Technology", "Python · Streamlit · HTML/CSS · BeautifulSoup · Playwright · Pandas · Scikit-learn (TF-IDF, Logistic Regression) · Joblib · Altair charts.")
        card("Rule-based detection", "Predefined keywords and regular expressions per category, plus a few HTML checks (pre-checked boxes, tiny text, countdown elements). Matching text is shown as evidence.")
    with c[1]:
        card("Machine learning", "A TF-IDF + Logistic Regression classifier labels each text segment with one of the five categories or 'No Dark Pattern'. It is a classical statistical model; no generative AI, LLMs or deep learning are used.")
        card("Limitations", "The bundled dataset is synthetic and small, so reported accuracy is not real-world performance. Text analysis cannot see colour, layout or behaviour. Risk scores are heuristic and need validation.")
    st.markdown('<div class="warn">⚠️ ' + DISCLAIMER + "</div>", unsafe_allow_html=True)
