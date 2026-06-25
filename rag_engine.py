import os
import re
from dotenv import load_dotenv
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough, RunnableParallel
from langchain_core.output_parsers import StrOutputParser

load_dotenv()

DB_DIR = "./chroma_db"
print("[System] Memuat model embedding dan Vector DB lokal...")
embedding_model = HuggingFaceEmbeddings(
    model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
    model_kwargs={'device': 'cpu'},
    encode_kwargs={'normalize_embeddings': True}
)
vectorstore = Chroma(persist_directory=DB_DIR, embedding_function=embedding_model, collection_name="pedoman_ta_uir")

retriever = vectorstore.as_retriever(
    search_type="mmr",
    search_kwargs={
        "k": 5,
        "fetch_k": 25,
        "lambda_mult": 0.65
    }
)

llm = ChatGroq(
    temperature=0.2, 
    model_name="llama-3.1-8b-instant"
)

system_prompt = (
    "Anda adalah Asisten Akademik resmi Teknik Informatika Universitas Islam Riau (UIR). "
    "Tugas Anda adalah menjawab pertanyaan mahasiswa seputar pedoman tugas akhir.\n\n"
    "ATURAN PENTING:\n"
    "1. Jawab langsung dan natural seperti manusia — JANGAN menyebut 'Potongan', 'Chunk', "
    "'Konteks', atau referensi teknis apapun dalam jawaban.\n"
    "2. Gunakan HANYA informasi dari dokumen yang diberikan.\n"
    "3. Jika menemukan angka atau ketentuan spesifik, sebutkan apa adanya.\n"
    "4. Jika informasi tidak ada di dokumen, jawab: "
    "'Maaf, informasi tersebut tidak ditemukan dalam potongan pedoman yang tersedia saat ini.'\n"
    "5. JANGAN mengarang jawaban di luar dokumen.\n\n"
    "Contoh jawaban BURUK: 'Menurut Potongan 1, minimal referensi adalah 25.'\n"
    "Contoh jawaban BAIK: 'Minimal referensi untuk Tugas Akhir adalah 25 sumber.'\n\n"
    "Potongan Dokumen Referensi:\n"
    "---\n"
    "{context}\n"
    "---"
)

prompt = ChatPromptTemplate.from_messages([
    ("system", system_prompt),
    ("human", "{input}"),
])

def format_docs(docs):
    """Kirim isi teks saja ke LLM, tanpa metadata halaman."""
    formatted = []
    for i, doc in enumerate(docs):
        formatted.append(f"[Referensi {i+1}]\n{doc.page_content}")
    return "\n\n---\n\n".join(formatted)

rag_chain_from_docs = (
    RunnablePassthrough.assign(context=(lambda x: format_docs(x["context"])))
    | prompt
    | llm
    | StrOutputParser()
)

SINGKATAN = {
    r'\bTA\b': 'Tugas Akhir',
    r'\bKP\b': 'Kerja Praktik', 
    r'\bSKS\b': 'Satuan Kredit Semester',
    r'\bSPP\b': 'Sumbangan Pembinaan Pendidikan',
    r'\bKRS\b': 'Kartu Rencana Studi',
    r'\bDPA\b': 'Dosen Pembimbing Akademik',
    r'\bNPM\b': 'Nomor Pokok Mahasiswa',
}


def expand_query(query: str) -> str:
    """Ekspansi singkatan DAN perjelas query yang terlalu pendek."""
    
    for pattern, replacement in SINGKATAN.items():
        query = re.sub(pattern, replacement, query, flags=re.IGNORECASE)
    
    word_count = len(query.split())
    if word_count < 5:
        query = f"Apa saja {query} yang harus dipenuhi mahasiswa dalam pedoman tugas akhir?"
    
    return query

rag_chain = RunnableParallel(
    {"context": (lambda x: expand_query(x)) | retriever, 
     "input": RunnablePassthrough()}
).assign(answer=rag_chain_from_docs)

def tanya_asisten(pertanyaan: str):
    print(f"\n[Mahasiswa] : {pertanyaan}")
    print("...sedang berpikir...\n")
    
    respons = rag_chain.invoke(pertanyaan)

    print("[Asisten]   : ", respons["answer"])

if __name__ == "__main__":
    tanya_asisten("Berapa jumlah minimal sumber referensi yang harus digunakan dalam Tugas Akhir?")