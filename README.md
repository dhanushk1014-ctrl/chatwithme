# 📄 ChatWithMe

Upload any PDF and ask questions about it. Answers come **only from your document**. If the answer isn't in the PDF, the app says **"Not in your notes."**

🔗 **Live app:** [https://chatwithme-dhanu.streamlit.app/]

## How it works (RAG)

**Read → Cut → Store → Search → Ask**

1. **Read** – the text is extracted from the uploaded PDF with `pypdf`
2. **Cut** – the text is split into 1000-character chunks with 200 overlap
3. **Store** – each chunk is turned into an embedding and saved in `ChromaDB`
4. **Search** – the 3 chunks closest in meaning to your question are found
5. **Ask** – only those chunks plus your question go to the LLM (Groq), which answers from them

## Features

- Upload any text-based PDF (up to 200 MB)
- Chat with follow-up questions
- Sources shown under every answer
- Each PDF is processed once, so later questions are fast
- Clear message for scanned PDFs that have no text

## Tech stack

Python · Streamlit · pypdf · ChromaDB · Groq (`openai/gpt-oss-20b`)

## Run it locally

```bash
git clone https://github.com/YOUR_USERNAME/YOUR_REPO.git
cd YOUR_REPO
pip install -r requirements.txt
streamlit run chatwithme.py
```

On Windows you can use `py -3.12 -m pip install -r requirements.txt` and `py -3.12 -m streamlit run chatwithme.py`.

## Groq API key

Get a free key from [console.groq.com](https://console.groq.com) and paste it into `GROQ_API_KEY` near the top of `chatwithme.py`.
Never commit your real key to a public repo.

## Project files

| File | Purpose |
|------|---------|
| `chatwithme.py` | The Streamlit app |
| `requirements.txt` | Packages to install |
| `README.md` | This file |

## Author

**Dhanush** · [GitHub](https://github.com/dhanushk1014-ctrl)
