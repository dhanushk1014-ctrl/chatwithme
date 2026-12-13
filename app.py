import hashlib
import io
import streamlit as st
from pypdf import PdfReader
import chromadb
from groq import Groq

# ---------- Paste your Groq key here ----------


st.set_page_config(page_title="ChatWithMe", page_icon="📄", layout="centered")

# ---------- Look and feel ----------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
.stApp { background: #F7F8F6; }
.stApp, .stApp p, .stApp label, .stApp li, .stApp button, .stApp textarea {
    font-family: 'Inter', sans-serif !important; color: #14211E;
}
#MainMenu, footer, [data-testid="stToolbar"] { display: none !important; }
header[data-testid="stHeader"] { background: transparent; }
.block-container { max-width: 760px; padding-top: 3rem; padding-bottom: 6rem; }

.hero { text-align: center; margin-bottom: 1.5rem; }
.hero h1 { font-size: 42px; font-weight: 700; color: #0F2E2A; margin: 0 0 8px; padding: 0; }
.hero p { font-size: 16px; color: #5B6864; margin: 0; }

[data-testid="stFileUploaderDropzone"] {
    background: #FFFFFF; border: 1.5px dashed #BFD9CB; border-radius: 16px;
}
[data-testid="stChatMessage"] {
    background: #FFFFFF; border: 1px solid #E6EAE7; border-radius: 16px;
    box-shadow: 0 2px 8px rgba(16, 40, 34, 0.05);
}
[data-testid="stChatInput"] > div {
    background: #FFFFFF !important; border: 1px solid #DDE3DF !important; border-radius: 16px !important;
}
[data-testid="stBottom"] > div { background: #F7F8F6; }
.chip {
    display: inline-block; font-size: 13px; font-weight: 500; color: #0B6B3B;
    background: #DDF5E7; border: 1px solid #BFEBD2; padding: 5px 12px;
    border-radius: 999px; margin: 8px 6px 14px 0;
}
</style>
""", unsafe_allow_html=True)


# ---------- Steps 3, 4, 5: read, cut, store (once per PDF, then cached) ----------
@st.cache_resource(show_spinner=False)
def prepare(_pdf_bytes, file_id):
    # READ the PDF
    reader = PdfReader(io.BytesIO(_pdf_bytes))
    text = ""
    for page in reader.pages:
        text += page.extract_text() or ""

    # CUT into chunks (1000 characters, 200 overlap)
    chunks = []
    for i in range(0, len(text), 800):
        chunks.append(text[i:i + 1000])

    # STORE (ChromaDB makes the embeddings). Big PDFs go in small batches.
    client = chromadb.Client()
    collection = client.get_or_create_collection(f"notes_{file_id}")
    for i in range(0, len(chunks), 500):
        batch = chunks[i:i + 500]
        collection.upsert(
            documents=batch,
            ids=[str(i + j) for j in range(len(batch))]
        )
    return len(reader.pages), len(text), collection


# ---------- Steps 6 and 7: search, then ask ----------
def ask(question, collection):
    # SEARCH: closest 3 chunks
    results = collection.query(query_texts=[question], n_results=min(3, collection.count()))
    picked = results["documents"][0]

    # ASK: send only those chunks + the question to the LLM
    notes = "\n\n".join(picked)
    prompt = f"""Answer ONLY using these notes.
If the answer is not in the notes, say "Not in your notes."

Notes:
{notes}

Question: {question}"""
    try:
        ai = Groq(api_key=st.secrets["GROQ_API_KEY"])
        response = ai.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=[{"role": "user", "content": prompt}]
        )
        answer = response.choices[0].message.content
    except Exception:
        answer = "Couldn't reach the AI. Check that your Groq API key is pasted correctly at the top of the file."
    return answer, picked


# ---------- Page ----------
st.markdown("""
<div class="hero">
    <h1>📄 ChatWithMe</h1>
    <p>Upload a PDF and ask questions. Answers come only from your document.</p>
</div>
""", unsafe_allow_html=True)

uploaded = st.file_uploader("Upload your PDF (up to 200 MB)", type="pdf")

if "messages" not in st.session_state:
    st.session_state.messages = []

if uploaded is None:
    st.session_state.messages = []
    st.session_state.file_id = None
    st.info("Upload a PDF above to get started.")
    st.stop()

pdf_bytes = uploaded.getvalue()
file_id = hashlib.md5(pdf_bytes).hexdigest()[:16]

if st.session_state.get("file_id") != file_id:
    st.session_state.file_id = file_id
    st.session_state.messages = []  # new PDF, fresh chat

with st.spinner("Reading your PDF..."):
    pages, characters, collection = prepare(pdf_bytes, file_id)

if characters == 0:
    st.warning("No text found. This looks like a scanned PDF. Try a PDF with real, selectable text.")
    st.stop()

st.markdown(
    f'<span class="chip">📄 {pages} pages</span>'
    f'<span class="chip">🔤 {characters:,} characters</span>'
    f'<span class="chip">🧩 {collection.count()} chunks</span>',
    unsafe_allow_html=True,
)

# Show the chat so far
for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.write(m["content"])
        if m["role"] == "assistant":
            with st.expander("Sources"):
                for s in m["sources"]:
                    st.caption(s)

# New question
question = st.chat_input("Ask a question about your PDF...")
if question:
    st.session_state.messages.append({"role": "user", "content": question})
    with st.spinner("Reading your notes..."):
        answer, sources = ask(question, collection)
    st.session_state.messages.append({"role": "assistant", "content": answer, "sources": sources})
    st.rerun()
