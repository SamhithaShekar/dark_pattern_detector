"""Rule-based dark pattern detection and heuristic risk scoring."""
import re
from bs4 import BeautifulSoup

CATEGORIES = ["Misdirection", "Forced Continuity / Roach Motel", "Social Proof Manipulation",
              "Interface Interference", "Consent Asymmetry"]

RULES = {
    "Misdirection": {
        "weight": 20,
        "why": "Wording or layout steers users toward the option that benefits the business, often by shaming the alternative or pre-selecting a paid choice.",
        "keywords": ["no thanks, i don't want", "i don't want to save", "i hate saving", "skip and pay full price",
                     "pay full price", "pre-selected", "preselected", "recommended for you", "most popular plan",
                     "continue with the premium", "decline offer", "lose your discount", "lose your exclusive",
                     "i prefer to pay more", "continue without protection", "no, i'll pay more", "i like paying more"],
    },
    "Forced Continuity / Roach Motel": {
        "weight": 25,
        "why": "Signing up is easy but leaving is hard: trials convert silently into paid plans and cancelling needs extra effort.",
        "keywords": ["free trial", "auto-renew", "automatically renew", "renews automatically", "will be charged",
                     "call to cancel", "cancel by calling", "call our support", "cancellation fee", "no refunds",
                     "non-refundable", "credit card required", "billing starts", "until you cancel",
                     "are you sure you want to leave", "lose all your", "cancellation requires", "written request",
                     "subscription will continue", "contact customer care to cancel"],
    },
    "Social Proof Manipulation": {
        "weight": 20,
        "why": "Urgency, scarcity or crowd claims pressure users into quick decisions, and may be fabricated or unverifiable.",
        "keywords": [r"only \d+ (left|remaining)", r"\d+ (people|others|customers|shoppers|users) (are )?(viewing|watching|looking)",
                     "selling fast", "almost sold out", "hurry", "limited time", "offer ends", r"ends in \d+",
                     r"(just|recently) (purchased|bought)", "in the last hour", "best seller", "trending now",
                     "don't miss out", "last chance", r"\d+ sold", "countdown"],
    },
    "Interface Interference": {
        "weight": 15,
        "why": "Visual design hides, disguises or de-emphasises important choices, so users click things they did not intend to.",
        "keywords": ["sponsored", "advertisement", "close ad", "click the x", "allow notifications", "share your contacts",
                     "pre-checked", "handling fee", "service fee", "convenience fee", "added at the last step",
                     "fees apply at checkout", "download now", "small grey text", "tiny text"],
    },
    "Consent Asymmetry": {
        "weight": 20,
        "why": "Agreeing is made far easier than refusing, so consent to data collection or marketing is not freely given.",
        "keywords": ["accept all", "agree to all", "by continuing you agree", "by using this site you", "you consent",
                     "share your data", "our partners", "personalised ads", "personalized ads", "sell your data",
                     "third-party", "third party", "opt out", "opting out", "reject all", "marketing emails",
                     "legitimate interest", "no other option"],
    },
}

_COMPILED = {c: [(k, re.compile(k if any(ch in k for ch in "\\[(") else re.escape(k), re.I))
                 for k in v["keywords"]] for c, v in RULES.items()}


def _finding(cat, method, evidence, matched):
    return {"category": cat, "method": method, "evidence": evidence[:300], "matched": matched}


def detect_text(segments, full_text=""):
    findings = []
    for seg in segments:
        for cat, pats in _COMPILED.items():
            hits = []
            for kw, rx in pats:
                m = rx.search(seg)
                if m:
                    hits.append(m.group(0))
            if hits:
                findings.append(_finding(cat, "Keyword match", seg, ", ".join(sorted(set(h.lower() for h in hits)))))
    low = (full_text or " ".join(segments)).lower()
    if "accept all" in low and not re.search(r"(reject|decline|refuse|deny) all", low):
        findings.append(_finding("Consent Asymmetry", "Absence check", "'Accept all' offered but no equally prominent 'Reject all' option found in text.", "accept all / no reject all"))
    return findings


def detect_html(html):
    """Structural checks on the raw HTML (things plain text cannot show)."""
    soup = BeautifulSoup(html, "html.parser")
    out = []
    for cb in soup.find_all("input", {"type": "checkbox"}):
        if cb.has_attr("checked"):
            label = ""
            if cb.get("id"):
                lb = soup.find("label", {"for": cb["id"]})
                label = lb.get_text(" ", strip=True) if lb else ""
            label = label or (cb.parent.get_text(" ", strip=True) if cb.parent else "")
            if re.search(r"newsletter|marketing|offers|insurance|protection|donat|partner|subscribe|warranty", label, re.I):
                out.append(_finding("Interface Interference", "HTML structure", f"Pre-checked option: '{label[:150]}'", "checkbox[checked]"))
    for el in soup.find_all(style=True):
        m = re.search(r"font-size\s*:\s*(\d+(?:\.\d+)?)px", el["style"])
        txt = el.get_text(" ", strip=True)
        if m and float(m.group(1)) <= 10 and txt:
            out.append(_finding("Interface Interference", "HTML structure", f"Very small text ({m.group(1)}px): '{txt[:150]}'", "font-size<=10px"))
    for el in soup.find_all(attrs={"class": re.compile(r"countdown|timer", re.I)}):
        out.append(_finding("Social Proof Manipulation", "HTML structure", f"Countdown/timer element: '{el.get_text(' ', strip=True)[:100] or el.name}'", "countdown/timer element"))
    for el in soup.find_all(attrs={"id": re.compile(r"countdown|timer", re.I)}):
        out.append(_finding("Social Proof Manipulation", "HTML structure", f"Countdown/timer element (id={el.get('id')})", "countdown/timer element"))
    return out


def calculate_risk(findings):
    """Illustrative heuristic: weighted by category, scaled by number of distinct pieces of evidence."""
    per_cat, total = {}, 0.0
    for cat in CATEGORIES:
        n = len({f["evidence"] for f in findings if f["category"] == cat})
        contrib = RULES[cat]["weight"] * (0.4 + 0.6 * min(n, 5) / 5) if n else 0.0
        per_cat[cat] = {"evidence_count": n, "contribution": round(contrib, 1), "max": RULES[cat]["weight"]}
        total += contrib
    score = int(round(min(total, 100)))
    level = "Low" if score < 34 else "Medium" if score < 67 else "High"
    return {"score": score, "level": level, "per_category": per_cat}


def run_detection(segments, html, full_text):
    findings = detect_text(segments, full_text) + detect_html(html)
    return findings, calculate_risk(findings)
