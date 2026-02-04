// DOM Elements
const elements = {
    chatContainer: document.getElementById('chatContainer'),
    messageInput: document.getElementById('messageInput'),
    sendBtn: document.getElementById('sendBtn'),
    uploadBtn: document.getElementById('uploadBtn'),
    fileInput: document.getElementById('fileInput'),
    pdfFilename: document.getElementById('pdfFilename')
};

// State
let currentPDF = null;
let isProcessing = false;

// Configure marked
marked.setOptions({
    breaks: true,
    gfm: true,
    headerIds: false,
    mangle: false
});

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    elements.messageInput.focus();
    setupEventListeners();
    checkHealth();
});

// Event Listeners
function setupEventListeners() {
    elements.sendBtn.addEventListener('click', handleSendMessage);
    
    elements.messageInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            handleSendMessage();
        }
    });
    
    elements.uploadBtn.addEventListener('click', () => elements.fileInput.click());
    elements.fileInput.addEventListener('change', handleFileUpload);
}

// Health check
async function checkHealth() {
    try {
        const response = await fetch('/api/health');
        if (!response.ok) {
            console.warn('Health check failed');
        }
    } catch (error) {
        console.error('Health check error:', error);
    }
}

// File Upload Handler
async function handleFileUpload(e) {
    const file = e.target.files[0];
    if (!file) return;
    
    if (!file.name.toLowerCase().endsWith('.pdf')) {
        alert('Please upload a PDF file');
        return;
    }
    
    if (file.size > 16 * 1024 * 1024) {
        alert('File is too large. Maximum size is 16MB.');
        return;
    }
    
    // Show uploading status
    elements.pdfFilename.textContent = 'Uploading...';
    elements.pdfFilename.classList.remove('loaded');
    elements.uploadBtn.disabled = true;
    elements.uploadBtn.innerHTML = '<span>⏳</span>';
    
    try {
        const formData = new FormData();
        formData.append('pdf', file);
        
        const response = await fetch('/api/upload', {
            method: 'POST',
            body: formData
        });
        
        const data = await response.json();
        
        if (response.ok) {
            currentPDF = file;
            elements.pdfFilename.textContent = file.name;
            elements.pdfFilename.classList.add('loaded');
            addMessage(`PDF "${file.name}" loaded successfully! You can now ask questions.`, 'assistant');
        } else {
            throw new Error(data.error || 'Upload failed');
        }
    } catch (error) {
        console.error('Upload error:', error);
        alert(`Upload failed: ${error.message}`);
        elements.pdfFilename.textContent = 'No PDF loaded';
        elements.pdfFilename.classList.remove('loaded');
    } finally {
        elements.uploadBtn.disabled = false;
        elements.uploadBtn.innerHTML = '<span>+</span>';
        elements.fileInput.value = '';
    }
}

// Send Message Handler
async function handleSendMessage() {
    const message = elements.messageInput.value.trim();
    
    if (!message || isProcessing) return;
    
    if (!currentPDF) {
        alert('Please upload a PDF file first');
        return;
    }
    
    addMessage(message, 'user');
    elements.messageInput.value = '';
    
    isProcessing = true;
    elements.sendBtn.disabled = true;
    elements.messageInput.disabled = true;
    elements.sendBtn.innerHTML = '<span>⏳</span>';
    
    const loadingId = addMessage('Thinking...', 'assistant', true);
    
    try {
        const response = await fetch('/api/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message })
        });
        
        const data = await response.json();
        removeMessage(loadingId);
        
        if (response.ok) {
            addMessage(data.response, 'assistant');
        } else {
            throw new Error(data.error || 'Failed to get response');
        }
    } catch (error) {
        console.error('Error:', error);
        removeMessage(loadingId);
        addMessage(`Sorry, something went wrong: ${error.message}`, 'assistant');
    } finally {
        isProcessing = false;
        elements.sendBtn.disabled = false;
        elements.messageInput.disabled = false;
        elements.sendBtn.innerHTML = '<span>↑</span>';
        elements.messageInput.focus();
    }
}

// Message Functions
function addMessage(text, sender, isLoading = false) {
    const messageDiv = document.createElement('div');
    const messageId = 'msg-' + Date.now();
    
    messageDiv.className = `message ${sender}`;
    messageDiv.id = messageId;
    
    const label = document.createElement('div');
    label.className = 'message-label';
    label.textContent = sender === 'user' ? 'You' : 'Assistant';
    
    const content = document.createElement('div');
    content.className = 'message-content';
    
    if (isLoading) {
        content.classList.add('loading');
        content.textContent = text;
    } else if (sender === 'assistant') {
        content.innerHTML = DOMPurify.sanitize(marked.parse(text));
    } else {
        content.textContent = text;
    }
    
    messageDiv.appendChild(label);
    messageDiv.appendChild(content);
    elements.chatContainer.appendChild(messageDiv);
    
    elements.chatContainer.scrollTop = elements.chatContainer.scrollHeight;
    
    return messageId;
}

function removeMessage(messageId) {
    const message = document.getElementById(messageId);
    if (message) message.remove();
}