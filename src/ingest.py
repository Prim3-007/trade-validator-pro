import os
from dotenv import load_dotenv
from langchain_community.document_loaders import DirectoryLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_chroma import Chroma

# Load environment variables
load_dotenv()

# Define paths
DATA_PATH = "data/"
DB_PATH = "vectorstore/"

def create_vector_db():
    print(f"Checking for documents in {DATA_PATH}...")
    
    # CHANGED: Now using TextLoader for .txt files
    loader = DirectoryLoader(DATA_PATH, glob="*.txt", loader_cls=TextLoader)
    documents = loader.load()
    
    if not documents:
        print("No text files found in data/. Make sure strategy.txt is there.")
        return

    print(f"Loaded {len(documents)} documents.")

    # Split Text
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=100)
    chunks = text_splitter.split_documents(documents)
    print(f"Split into {len(chunks)} chunks.")

    # Create Vector Store
    print("Creating Vector Store... this might take a minute.")
    embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
    
    # Save to disk
    Chroma.from_documents(
        documents=chunks, 
        embedding=embeddings, 
        persist_directory=DB_PATH
    )
    print("Success! Knowledge base created in 'vectorstore/'.")

if __name__ == "__main__":
    create_vector_db()