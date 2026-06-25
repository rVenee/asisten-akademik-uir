const chatBox = document.getElementById('chat-box');
const userInput = document.getElementById('user-input');
const btnSend = document.getElementById('btn-send');
const btnNewChat = document.getElementById('btn-new-chat');

function scrollToBottom() {
    chatBox.scrollTop = chatBox.scrollHeight;
}

async function sendMessage(text) {
    if (!text.trim()) return;

    const userMsgHTML = `
        <div class="message user-message">
            <div class="msg-label">Anda</div>
            <div class="bubble">${text}</div>
        </div>
    `;
    chatBox.insertAdjacentHTML('beforeend', userMsgHTML);
    userInput.value = '';
    scrollToBottom();

    const loadingId = 'loading-' + Date.now();
    const aiLoadingHTML = `
        <div id="${loadingId}" class="message ai-message">
            <div class="msg-label">Asisten</div>
            <div class="bubble">Sedang mencari di dokumen...</div>
        </div>
    `;
    chatBox.insertAdjacentHTML('beforeend', aiLoadingHTML);
    scrollToBottom();

    try {
        const response = await fetch('/api/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ pertanyaan: text })
        });
        
        const data = await response.json();

        let sourceHTML = '';
        if (data.sumber && data.sumber.length > 0) {
            const topSources = data.sumber.slice(0, 2);
            const sourceButtons = topSources.map(src => {
                const safeTitle = encodeURIComponent(src.file);
                return `<button class="source-btn" onclick="openViewer('${safeTitle}', '${src.page}')">
                    ◨ Hal ${src.page}
                </button>`;
            }).join(' ');

            sourceHTML = `<div class="source-btn">Sumber: ${sourceButtons}</div>`;
        }

        const aiResponseHTML = `
            <div class="msg-label">Asisten</div>
            <div class="bubble">${data.jawaban.replace(/\n/g, '<br>')}</div>
            ${sourceHTML}
        `;
        document.getElementById(loadingId).innerHTML = aiResponseHTML;

    } catch (error) {
        document.getElementById(loadingId).querySelector('.bubble').innerText = "Maaf, terjadi kesalahan koneksi ke server.";
    }
    scrollToBottom();
}

const docViewer = document.getElementById('doc-viewer');
const btnCloseViewer = document.getElementById('btn-close-viewer');
const vTitle = document.getElementById('viewer-doc-title');
const vPage = document.getElementById('viewer-page');
const pdfFrame = document.getElementById('pdf-frame');

let currentPdfFile = '';
let currentPage = 1;

function loadPdfFrame() {
    pdfFrame.src = 'about:blank';
    setTimeout(() => {
        const pdfUrl = `/data/${currentPdfFile}#page=${currentPage}&view=FitH&navpanes=0`;
        pdfFrame.src = pdfUrl;
    }, 50);
}

function openViewer(titleEnc, page) {
    currentPdfFile = decodeURIComponent(titleEnc);
    currentPage = parseInt(page);
    
    vTitle.innerText = currentPdfFile;
    vPage.innerText = currentPage;
    
    loadPdfFrame();
    docViewer.style.display = 'flex';
}

document.getElementById('btn-prev-page').addEventListener('click', () => {
    if (currentPage > 1) {
        currentPage--;
        vPage.innerText = currentPage;
        loadPdfFrame();
    }
});

document.getElementById('btn-next-page').addEventListener('click', () => {
    currentPage++;
    vPage.innerText = currentPage;
    loadPdfFrame();
});

btnCloseViewer.addEventListener('click', () => {
    docViewer.style.display = 'none';
    pdfFrame.src = "";
});

btnSend.addEventListener('click', () => sendMessage(userInput.value));
userInput.addEventListener('keypress', (e) => { if (e.key === 'Enter') sendMessage(userInput.value); });
btnNewChat.addEventListener('click', () => { location.reload(); });
function sendFAQ(pertanyaan) { sendMessage(pertanyaan); }

btnSend.addEventListener('click', () => sendMessage(userInput.value));

userInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter') sendMessage(userInput.value);
});

btnNewChat.addEventListener('click', () => {
    location.reload();
});

function sendFAQ(pertanyaan) {
    sendMessage(pertanyaan);
}

function toggleSource(btn) {
    const textElement = btn.nextElementSibling;
    textElement.style.display = textElement.style.display === 'block' ? 'none' : 'block';
}