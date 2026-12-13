from langchain_google_genai import ChatGoogleGenerativeAI , GoogleGenerativeAIEmbeddings
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from langchain_classic.text_splitter import RecursiveCharacterTextSplitter
from dotenv import load_dotenv
from youtube_transcript_api import YouTubeTranscriptApi , TranscriptsDisabled
from langchain_core.runnables import RunnableParallel , RunnablePassthrough , RunnableLambda
from langchain_core.messages import HumanMessage , AIMessage

load_dotenv()

model = ChatGoogleGenerativeAI(model='gemini-3.8-flash')
parser = StrOutputParser()

url = input("Enter youtube video url : ")
video_id = url.split('=')[-1]


try:
    yt_api = YouTubeTranscriptApi()
    yt_transcript = yt_api.fetch(
        video_id= video_id,
        languages=['en' , 'hi']
    )

    yt_text = " ".join(chunk.text for chunk in yt_transcript)

except TranscriptsDisabled:
    print("Transcript not available")

text_splitter = RecursiveCharacterTextSplitter(chunk_size=700 , chunk_overlap=100)

docs = text_splitter.create_documents([yt_text])

vector_store = Chroma.from_documents(
    documents=docs,
    embedding=HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
)

retriever_1 = vector_store.as_retriever(search_kwargs={'k':4})
retriever_2 = vector_store.as_retriever(search_kwargs={'k':1})

prompt = PromptTemplate(
    template="""You are a helpful youtube assistent'
     Answer ONLY from the provided transcript context.
      If the context is insufficient, just say you don't know.

      {context}
      Question: {question}
""",
    input_variables=['context' , 'question']
)

prompt_2 = PromptTemplate(
    template=f"""You are a helpful youtube assistent'
     Provide a summary of the video for which I provide you the transcripts of 
     that video.

      transcripts->{yt_text}
"""
)


def format_docs(retrieve_docs):
    context_para = "\n\n".join(doc.page_content for doc in retrieve_docs)

    return context_para

summary = prompt_2 | model | parser


result = summary.invoke({})

print(result)


while True:
    User = input("Ask your relevent ques from this video :  ")

    if User == "exit":
        break

    chain1 = RunnableParallel({
        "question" : RunnablePassthrough(),
        "context" : retriever_1 | RunnableLambda(format_docs)
    })

    chain2 = prompt | model | parser

    chain = chain1 | chain2

    print(chain.invoke(User))
    







