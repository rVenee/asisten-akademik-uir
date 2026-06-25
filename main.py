import os
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
import uvicorn

from rag_engine import rag_chain

app = FastAPI(title="API Asisten Akademik UIR")

class ChatRequest(BaseModel):
    pertanyaan: str

SCORE_THRESHOLD = 0.3

@app.post("/api/chat")
async def chat_endpoint(request: ChatRequest):
    respons = rag_chain.invoke(request.pertanyaan)
    jawaban = respons["answer"]
    
    if "tidak ditemukan" in jawaban.lower() or "maaf" in jawaban.lower():
        return {"jawaban": jawaban, "sumber": []}

    seen = set()
    sumber_lengkap = []
    
    for doc in respons["context"]:
        path_asli = doc.metadata.get("source", "")
        nama_file = os.path.basename(path_asli) if path_asli else "Buku Pedoman"
        halaman = doc.metadata.get("page", 0) + 1
        
        key = (nama_file, halaman)
        if key not in seen:
            seen.add(key)
            sumber_lengkap.append({
                "file": nama_file,
                "page": halaman,
            })

    return {"jawaban": jawaban, "sumber": sumber_lengkap[:3]}

app.mount("/static", StaticFiles(directory="static"), name="static")
app.mount("/data", StaticFiles(directory="data"), name="data")

@app.get("/")
async def serve_frontend():
    return FileResponse("static/index.html")

if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)