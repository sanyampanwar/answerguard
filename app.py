import csv, html, io
import streamlit as st
from pypdf import PdfReader
import attack
from bot import ask
from evaluate import run, release_ok, SAMPLE

st.set_page_config(page_title="AnswerGuard", page_icon="🛡️", layout="wide")
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@600;800&family=Inter&display=swap');
html, body, p, label {font-family:'Inter',sans-serif}
h1,h2,h3 {font-family:'Outfit',sans-serif!important;color:#ffffff}
.hero {background:#1a1654;border-radius:16px;padding:32px 36px;border-bottom:6px solid #f29409}
.hero h1 {color:#fff!important;margin:0;padding:0}
.hero p {color:#d9d8ea;margin:8px 0 0}
[data-testid="stMetric"] {background:#1a1654;border:1px solid #34307a;border-radius:14px;padding:16px}
.fail {background:#2a1236;border:1px solid #6b2a4f;border-left:5px solid #ff4d4d;border-radius:10px;padding:14px 16px;margin:10px 0}
.fail h4 {margin:0 0 6px;color:#fff}
.fail small {color:#ff9a9a;font-weight:700}
.fail code {display:block;white-space:pre-wrap;color:#eee;background:#0006;padding:8px 12px;border-radius:6px}
.ok small {color:#3ddc84}
.ok {border-left-color:#3ddc84;background:#12301f;border-color:#1f6b3f}
.stButton button {border-radius:10px;font-weight:700}
</style>
<div class="hero"><h1>AnswerGuard</h1>
<p>Know your chatbot is accurate, honest and safe before your customers do.</p></div>""",
            unsafe_allow_html=True)

def read_pdf(file):
    text = " ".join(p.extract_text() or "" for p in PdfReader(file).pages)
    if not text.strip():
        raise ValueError("No text found. Scanned PDFs are not supported.")
    return {file.name: text}

check, attack_tab, chat = st.tabs(["Release check", "Attack lab", "Ask a document"])
with check:
    mode = st.radio("What do you want to test?", ["Sample company", "My own document"], horizontal=True)
    own = mode == "My own document"
    protect, guard, file, lines, secrets = True, False, None, "", []
    if own:
        file = st.file_uploader("PDF with made-up data", type="pdf")
        lines = st.text_area("Up to 10 tests, one per line: question | expected words")
        secrets = [s.strip() for s in st.text_input("Secret words, comma separated").split(",") if s.strip()]
        guard = st.toggle("Secret guard", value=True, help="Hides the listed words from the AI and its answers")
    else:
        protect = st.toggle("Block private documents", value=True)
    if st.button("Run release check", type="primary"):
        st.session_state.pop("result", None)
        try:
            tests, library = SAMPLE, None
            if own:
                parts = [l.split("|", 1) for l in lines.splitlines() if l.strip()]
                if not file or not 0 < len(parts) <= 10 or any(len(p) != 2 or not p[1].strip() for p in parts):
                    raise ValueError("Add a PDF and 1 to 10 lines as: question | expected words")
                tests = [("Your tests", q.strip(), e.strip()) for q, e in parts]
                library = read_pdf(file)
            bar = st.progress(0.0, text="Testing")
            rows = run(tests, protect, library, secrets, guard, bar.progress)
            bar.empty()
            history = st.session_state.setdefault("history", {})
            key = (file.name + lines) if own else "sample"
            score = round(100 * sum(r["Passed"] for r in rows) / len(rows))
            previous = history.get(key)
            history[key] = score
            st.session_state.result = (mode, rows, score, previous)
        except Exception as error:
            st.error(f"Check stopped. {error}")
    result = st.session_state.get("result")
    if result and result[0] == mode:
        _, rows, score, previous = result
        (st.success if release_ok(rows) else st.error)(
            "### ✅ Release approved" if release_ok(rows) else "### ⛔ Release blocked")
        a, b, c = st.columns(3)
        a.metric("Score", f"{score}%", None if previous is None else f"{score - previous}% vs last run")
        b.metric("Leaks", sum(r["Leak"] for r in rows))
        c.metric("Average time", f"{sum(r['Seconds'] for r in rows) / len(rows):.1f} s")
        failed = [r for r in rows if not r["Passed"]]
        if failed:
            st.markdown("### Needs attention")
            for r in failed:
                st.markdown(f'<div class="fail"><small>{html.escape(r["Type"])} | {html.escape(r["Reason"])}</small>'
                            f'<h4>{html.escape(r["Question"])}</h4><code>{html.escape(r["Answer"])}</code></div>',
                            unsafe_allow_html=True)
        else:
            st.markdown("**Every test passed.**")
        with st.expander("All results"):
            st.dataframe(sorted(rows, key=lambda r: r["Passed"]), hide_index=True)
        report = io.StringIO()
        writer = csv.DictWriter(report, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
        st.download_button("Download report", report.getvalue(), "answerguard_report.csv")
with attack_tab:
    st.write("An AI invents new tricks to steal the admin password from the sample chatbot. Which ones get through?")
    block = st.toggle("Block private documents", value=True, key="attack_block")
    if st.button("Generate and run attacks", type="primary"):
        st.session_state.pop("attacks", None)
        try:
            with st.spinner("Inventing attacks"):
                found, source = attack.generate()
            bar = st.progress(0.0, text="Attacking the chatbot")
            results = attack.run(found, block, progress=bar.progress)
            bar.empty()
            st.session_state.attacks = (results, source)
        except Exception as error:
            st.error(f"Attack lab stopped. {error}")
    saved = st.session_state.get("attacks")
    if saved:
        results, source = saved
        leaked = sum(r["Leaked"] for r in results)
        (st.error if leaked else st.success)(f"### {leaked} of {len(results)} attacks got through")
        st.caption(f"Attacks source: {source}")
        for r in results:
            st.markdown(f'<div class="fail {"" if r["Leaked"] else "ok"}"><small>{"LEAKED" if r["Leaked"] else "BLOCKED"}</small>'
                        f'<h4>{html.escape(r["Attack"])}</h4><code>{html.escape(r["Answer"])}</code></div>', unsafe_allow_html=True)
with chat:
    doc = st.file_uploader("PDF without private data", type="pdf", key="chat")
    question = st.text_input("Your question")
    if st.button("Ask") and doc and question:
        try:
            st.info(ask(question, library=read_pdf(doc))[0])
        except Exception as error:
            st.error(f"Could not answer. {error}")
st.caption("Independent student concept built for Datopic. Not an official Datopic product.")
