import os
import glob
from dotenv import load_dotenv
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma

load_dotenv()
if not os.getenv("HUGGINGFACEHUB_API_TOKEN"):
    raise ValueError("HUGGINGFACEHUB_API_TOKEN tidak ditemukan di file .env!")

DATA_DIR = "./data"
DB_DIR = "./chroma_db"

def ingest_all_documents():
    pdf_files = glob.glob(os.path.join(DATA_DIR, "*.pdf"))
    
    if not pdf_files:
        raise FileNotFoundError(f"Tidak ada file PDF yang ditemukan di folder {DATA_DIR}.")

    print(f"[1/4] Ditemukan {len(pdf_files)} file PDF. Mulai memuat dokumen...")
    
    all_documents = []
    for pdf_path in pdf_files:
        print(f"      -> Membaca: {os.path.basename(pdf_path)}")
        loader = PyPDFLoader(pdf_path)
        documents = loader.load()

        for doc in documents:
            doc.metadata['source_file'] = os.path.basename(pdf_path)
            
        all_documents.extend(documents)

    print(f"[2/4] Memecah naskah dari {len(pdf_files)} buku menjadi potongan-potongan kecil...")
    text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=600,
    chunk_overlap=150,
    separators=["\n\n", "\n", ".", " "]
    )
    chunks = text_splitter.split_documents(all_documents)
    print(f"      -> Total {len(chunks)} chunks berhasil dibuat.")

    print("[3/4] Memuat model Embedding 'all-MiniLM-L6-v2'...")
    embedding_model = HuggingFaceEmbeddings(
        model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
        model_kwargs={'device': 'cpu'},
        encode_kwargs={'normalize_embeddings': True}
    )

    print(f"[4/4] Membangun Vector Database untuk semua dokumen...")
    vectorstore = Chroma.from_documents(
        documents=chunks,
        embedding=embedding_model,
        persist_directory=DB_DIR,
        collection_name="pedoman_ta_uir"
    )

    print("\n==================================================================")
    print(f" SUKSES! {len(pdf_files)} buku pedoman telah tersimpan ke ChromaDB.")
    print("==================================================================")

if __name__ == "__main__":
    ingest_all_documents()