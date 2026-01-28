import os
from dotenv import load_dotenv
from langchain_community.document_loaders import YoutubeLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_chroma import Chroma

load_dotenv()

# List your Strategy Videos here
VIDEO_URLS = [
    "https://www.youtube.com/watch?v=YOUR_VIDEO_ID_HERE", 
    # Add as many as you want
]

DB_PATH = "vectorstore/"

def ingest_videos():
    print(f"🎥 Processing {len(VIDEO_URLS)} videos...")
    
    all_docs = []
    
    for url in VIDEO_URLS:
        print(f"Downloading transcript for: {url}")
        try:
            # This pulls the text directly from YouTube's captions
            loader = YoutubeLoader.from_youtube_url(
                url, 
                add_video_info=True,
                language=["en", "en-US"]
            )
            docs = loader.load()
            all_docs.extend(docs)
        except Exception as e:
            print(f"❌ Failed to load {url}: {e}")

    if not all_docs:
        print("No video data found.")
        return

    # Split Text (Video transcripts are long streams of text)
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=1500, chunk_overlap=200)
    chunks = text_splitter.split_documents(all_docs)

    # Embed and Save
    print("🧠 updating AI Brain with video insights...")
    embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
    
    Chroma.from_documents(
        documents=chunks, 
        embedding=embeddings, 
        persist_directory=DB_PATH
    )
    print("✅ Success! Your AI has watched the videos.")

if __name__ == "__main__":
    ingest_videos()