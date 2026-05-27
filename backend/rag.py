import os

# ✅ UPDATED IMPORTS (IMPORTANT)
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import CharacterTextSplitter
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS


def load_documents():
    docs = []
    folder = "../docs"

    for file in os.listdir(folder):
        if file.endswith(".pdf"):
            path = os.path.join(folder, file)
            loader = PyPDFLoader(path)
            docs.extend(loader.load())

    return docs


def create_vector_db():
    print("Loading documents...")
    documents = load_documents()

    print("Splitting documents...")
    splitter = CharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50
    )
    chunks = splitter.split_documents(documents)

    print("Loading embeddings model...")
    embeddings = HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2"
    )

    print("Creating FAISS DB...")
    db = FAISS.from_documents(chunks, embeddings)

    print("Done!")

    return db