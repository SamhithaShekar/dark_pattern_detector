"""Streamlit UI smoke test: python test_app.py"""
from streamlit.testing.v1 import AppTest
at = AppTest.from_file("app.py", default_timeout=60).run()
assert not at.exception, at.exception
for p in ["Website Scanner", "Detection Results", "Home"]:
    at.session_state["page"] = p; at.run(); assert not at.exception, (p, at.exception)
at.session_state["page"] = "Website Scanner"; at.run()
[b for b in at.button if b.label == "Analyse sample page"][0].click().run(); assert not at.exception
at.text_input[0].set_value("not a url").run()
[b for b in at.button if b.label == "Analyse URL"][0].click().run(); print("invalid URL msg:", [e.value for e in at.error])
for p in ["Detection Results", "Risk Analysis", "ML Predictions", "Download Reports", "About"]:
    at.session_state["page"] = p; at.run(); assert not at.exception, (p, at.exception); print("OK", p)
