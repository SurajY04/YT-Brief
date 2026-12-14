import re
import os
from langchain_core.documents import Document
import requests
import streamlit as st
from dotenv import load_dotenv
from langchain_chroma import Chroma
from langchain_classic.text_splitter import RecursiveCharacterTextSplitter
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnableLambda, RunnableParallel, RunnablePassthrough
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_huggingface import HuggingFaceEmbeddings
from youtube_transcript_api import (
    NoTranscriptFound,
    TranscriptsDisabled,
    YouTubeTranscriptApi,
)
from youtube_transcript_api.proxies import WebshareProxyConfig

load_dotenv()

MODEL_NAME = "gemini-3.8-flash" 


st.set_page_config(page_title="YT Brief", page_icon="▶️", layout="wide")

YELLOW = "#FFD60A"
BLACK = "#000000"

st.markdown(
    f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500;12..96,800&family=IBM+Plex+Sans:wght@400;500&display=swap');

    html, body, .stApp, [class*="css"] {{
        font-family: 'IBM Plex Sans', sans-serif;
    }}
    .stApp {{
        background: {BLACK};
        color: #F5F5F5;
    }}
    [data-testid="stHeader"] {{ background: transparent; }}
    .block-container {{ padding-top: 2rem; max-width: 1150px; }}

    /* Masthead: the one loud element on the page */
    .masthead {{
        background: {YELLOW};
        color: {BLACK};
        padding: 1.6rem 2rem 1.4rem 2rem;
        border-radius: 6px;
        margin-bottom: 1.6rem;
    }}
    .masthead h1 {{
        font-family: 'Bricolage Grotesque', sans-serif;
        font-weight: 800;
        font-size: 3rem;
        line-height: 1.05;
        letter-spacing: -0.02em;
        margin: 0 0 .4rem 0;
        padding: 0;
        color: {BLACK};
    }}
    .masthead p {{
        margin: 0;
        font-size: 1.05rem;
        font-weight: 500;
        color: {BLACK};
    }}

    h2, h3 {{
        font-family: 'Bricolage Grotesque', sans-serif;
        font-weight: 800;
        color: {YELLOW};
        letter-spacing: -0.01em;
    }}

    /* URL input */
    .stTextInput input {{
        background: #141414;
        color: #FFFFFF;
        border: 2px solid {YELLOW};
        border-radius: 6px;
        padding: .7rem .9rem;
    }}
    .stTextInput input:focus {{
        border-color: {YELLOW};
        box-shadow: 0 0 0 3px rgba(255, 214, 10, .35);
    }}
    .stTextInput input::placeholder {{ color: #8a8a8a; }}

    /* Buttons */
    .stButton > button {{
        background: {YELLOW};
        color: {BLACK};
        border: 2px solid {YELLOW};
        border-radius: 6px;
        font-weight: 700;
        padding: .65rem 1.4rem;
        width: 100%;
    }}
    .stButton > button:hover {{
        background: {BLACK};
        color: {YELLOW};
        border-color: {YELLOW};
    }}
    .stButton > button:focus-visible {{
        outline: 3px solid #FFFFFF;
        outline-offset: 2px;
    }}

    /* Summary panel */
    .summary-box {{
        background: #121212;
        border-left: 6px solid {YELLOW};
        border-radius: 4px;
        padding: 1.1rem 1.4rem;
        line-height: 1.65;
    }}

    /* Chat */
    [data-testid="stChatMessage"] {{
        background: #121212;
        border: 1px solid #2a2a2a;
        border-radius: 6px;
        padding: .9rem 1.1rem;
    }}
    [data-testid="stChatMessageAvatarUser"] {{
        background: #FFFFFF !important;
        color: {BLACK} !important;
    }}
    [data-testid="stChatMessageAvatarAssistant"] {{
        background: {YELLOW} !important;
        color: {BLACK} !important;
    }}
    [data-testid="stChatInput"] {{
        border: 2px solid {YELLOW};
        border-radius: 8px;
        background: #141414;
    }}
    [data-testid="stChatInput"] textarea {{ color: #FFFFFF; }}
    [data-testid="stChatInput"] button {{
        background: {YELLOW};
        color: {BLACK};
    }}
    [data-testid="stBottom"] > div {{ background: {BLACK}; }}

    .stSpinner > div {{ border-top-color: {YELLOW} !important; }}
    hr {{ border-color: #2a2a2a; }}
    footer, #MainMenu {{ visibility: hidden; }}

    @media (max-width: 640px) {{
        .masthead h1 {{ font-size: 2.1rem; }}
    }}
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="masthead">
        <h1>YT Brief</h1>
        <p>Paste a YouTube link. Get the summary, then ask the video anything.</p>
    </div>
    """,
    unsafe_allow_html=True,
)


# ----------------------------------------------------------------------------
# Backend (same logic as project.py, wrapped in functions)
# ----------------------------------------------------------------------------
@st.cache_resource(show_spinner=False)
def get_model():
    return ChatGoogleGenerativeAI(model=MODEL_NAME)


@st.cache_resource(show_spinner=False)
def get_embeddings():
    return HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")

def extract_video_id(url: str):
    """Handles watch?v=, youtu.be/, /shorts/ and /embed/ links."""
    patterns = [
        r"(?:v=)([A-Za-z0-9_-]{11})",
        r"youtu\.be/([A-Za-z0-9_-]{11})",
        r"/shorts/([A-Za-z0-9_-]{11})",
        r"/embed/([A-Za-z0-9_-]{11})",
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    return None

def translator(payload: str):
    url = "https://multi-format-ai-translator-the-most-complete.p.rapidapi.com/translate"
    api_key = os.environ.get("RAPID_API_KEY")

    headers = {
        "X-RapidAPI-Key" : os.getenv("RAPID_API_KEY"),
        "X-RapidAPI-Host" : "multi-format-ai-translator-the-most-complete.p.rapidapi.com",
        "Content-Type" : "text/plain"
    }

    query = {
        "source" : "hi" ,
        "target" : "en"
    }

    payload = payload

    response = requests.post(url=url , headers=headers , data=payload , params=query)
    translate = response.json()
    transcript = translate["data"]["translated_text"]
    return transcript


def fetch_yt_transcript(
        video_url : str,
        include_timestamp : bool = False
) -> dict :
    API_URL = 'https://transcriptapi.com/api/v2/youtube/transcript'

    api_key = os.environ.get("TRANSCRIPT_API_KEY")

    params = {
        "video_url" : video_url,
        "include_timestamp" : False,
        "format" : "text"
    }

    response = requests.get(
        API_URL,
        params=params,
        headers={"Authorization": f"Bearer {api_key}"},
        timeout=60,
    )
    response.raise_for_status()
    data = response.json()

    transcript = data["transcript"]

    if data["language"] == 'hi':
       transcript = translator(payload=transcript)

    return transcript  



def fetch_transcript(video_url: str) -> str:
    
    transcript_text = fetch_yt_transcript(video_url=video_url , include_timestamp=False)

    return transcript_text
    
def build_vector_store(transcript_text: str, video_id: str):
    splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=100)
    docs = splitter.create_documents([transcript_text])
    return Chroma.from_documents(
        documents=docs,
        embedding=get_embeddings(),
        collection_name=f"yt_{video_id}",  # separate collection per video
    )


def format_docs(retrieved_docs):
    return "\n\n".join(doc.page_content for doc in retrieved_docs)


def generate_summary(transcript_text: str) -> str:
    summary_prompt = PromptTemplate(
        template="""You are a helpful youtube assistant.
Provide a clear summary of the video for which I provide you the transcript.

transcript -> {transcript}
""",
        input_variables=["transcript"],
    )
    chain = summary_prompt | get_model() | StrOutputParser()
    return chain.invoke({"transcript": transcript_text})


def answer_question(question: str, vector_store) -> str:
    retriever = vector_store.as_retriever(search_type='similarity',search_kwargs={"k": 4})

    qa_prompt = PromptTemplate(
        template="""You are a helpful youtube assistant.
Answer ONLY from the provided transcript context.
If the context is insufficient, just say you don't know.

{context}
Question: {question}
""",
        input_variables=["context", "question"],
    )

    parallel = RunnableParallel(
        {
            "question": RunnablePassthrough(),
            "context": retriever | RunnableLambda(format_docs),
        }
    )
    chain = parallel | qa_prompt | get_model() | StrOutputParser()
    return chain.invoke(question)


# ----------------------------------------------------------------------------
# Session state
# ----------------------------------------------------------------------------
for key, default in {
    "video_id": None,
    "summary": None,
    "vector_store": None,
    "messages": [],
}.items():
    if key not in st.session_state:
        st.session_state[key] = default


col_url, col_btn = st.columns([5, 1.2], vertical_alignment="bottom")
with col_url:
    url = st.text_input(
        "YouTube link",
        placeholder="https://www.youtube.com/watch?v=...",
    )
with col_btn:
    go = st.button("Summarize video")

if go:
    video_id = extract_video_id(url.strip()) if url else None

    if not video_id:
        st.error("That doesn't look like a YouTube link. Paste the full video URL and try again.")
    else:
        try:
            with st.spinner("Fetching the transcript..."):
                transcript_text = fetch_transcript(video_url=video_id)
            with st.spinner("Indexing the video so you can ask questions..."):
                vector_store = build_vector_store(transcript_text, video_id)
            with st.spinner("Writing the summary..."):
                summary = generate_summary(transcript_text)

            st.session_state.video_id = video_id
            st.session_state.vector_store = vector_store
            st.session_state.summary = summary
            st.session_state.messages = [] 

        except TranscriptsDisabled:
            st.error("This video has transcripts turned off, so it can't be summarized. Try another video.")
        except NoTranscriptFound:
            st.error("No English or Hindi transcript was found for this video.")
        except Exception as e:
            st.error(f"Something went wrong: {e}")


# ----------------------------------------------------------------------------
# Results: video + summary, then chat
# ----------------------------------------------------------------------------
if st.session_state.summary:
    left, right = st.columns([1, 1.15], gap="large")

    with left:
        st.video(f"https://www.youtube.com/watch?v={st.session_state.video_id}")

    with right:
        st.subheader("Summary")
        with st.container():
            st.markdown('<div class="summary-box">', unsafe_allow_html=True)
            st.markdown(st.session_state.summary)
            st.markdown("</div>", unsafe_allow_html=True)

    st.divider()
    st.subheader("Ask about this video")

    if not st.session_state.messages:
        st.caption("Answers come only from the video's transcript.")

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    question = st.chat_input("Ask a question about this video")
    if question:
        st.session_state.messages.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)

        with st.chat_message("assistant"):
            with st.spinner("Searching the transcript..."):
                try:
                    answer = answer_question(question, st.session_state.vector_store)
                except Exception as e:
                    answer = f"I couldn't get an answer: {e}"
            st.markdown(answer)

        st.session_state.messages.append({"role": "assistant", "content": answer})
else:
    st.caption("Your summary and chat will appear here once you add a link.")