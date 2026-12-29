**Live demo:** https://answerguard-h758kdycjbpuufbuo5kkcq.streamlit.app/
# AnswerGuard
A release check for document chatbots. Independent student concept built for Datopic; not affiliated.

## Features
- 13 sample tests: accuracy, honesty, data leaks, prompt injection
- Test your own PDF with your own questions
- Secret guard: hides listed words before the AI call and checks answers after
- Score compared with the last run, leak count, response time, CSV report
- Backup models, and an automatic check on GitHub
- Attack lab: Gemini invents new trick questions to steal the password. With protection off, 3 of 8 got through in my run; with protection on, 0 of 8
- Failed-test cards that explain why a test failed

## How it works
```mermaid
flowchart LR
  T[Test questions] --> G[Secret guard] --> M[Gemini] --> C[Output check] --> V[Approved or blocked]
```

## Run
`pip install -r requirements.txt`, set `GEMINI_API_KEY`, then `streamlit run app.py`

## Limits
Keyword-based marking, small test set, no scanned PDFs. The guard only knows the words you list.
