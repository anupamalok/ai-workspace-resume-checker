from ingest import load_resume
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
import os

def build_index(resume_folder="resumes"):
    emb = HuggingFaceEmbeddings(model_name="sentence-transformers/all-mpnet-base-v2")

    # Optimized chunking for resumes: larger chunks to keep related info together
    # chunk_size=1000 keeps skills, experience, and education together better
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,      # Increased from 500 to keep resume sections together
        chunk_overlap=200,     # Increased overlap to maintain context between chunks
        separators=["\n\n", "\n", ". ", " ", ""]  # Split on paragraphs first, then sentences
    )

    texts = []
    metadata = []

    for fname in os.listdir(resume_folder):
        file_path = os.path.join(resume_folder, fname)
        resume_text = load_resume(file_path)
        chunks = splitter.split_text(resume_text)

        texts.extend(chunks)
        metadata.extend([{"source": fname}] * len(chunks))

    vectorstore = FAISS.from_texts(texts, embedding=emb, metadatas=metadata)
    vectorstore.save_local("faiss_resume_index")

if __name__ == "__main__":
    build_index()
