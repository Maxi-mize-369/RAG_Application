import os
import tempfile
import json
import traceback
from http.server import BaseHTTPRequestHandler

# LangChain imports
from langchain_groq import ChatGroq
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain.chains import ConversationalRetrievalChain
from langchain.memory import ConversationBufferMemory
from langchain_community.document_loaders import PyPDFLoader
from langchain.embeddings import FakeEmbeddings

# Global state (in-memory, resets on cold start)
current_chain = None
current_vectorstore = None
conversation_history = []

def get_llm():
    """Initialize Groq LLM"""
    api_key = os.environ.get('GROQ_API_KEY')
    if not api_key:
        raise ValueError("GROQ_API_KEY not found in environment variables")
    
    return ChatGroq(
        groq_api_key=api_key,
        model_name=os.environ.get('MODEL_NAME', 'openai/gpt-oss-120b'),
        temperature=float(os.environ.get('TEMPERATURE', 0.7)),
        max_tokens=int(os.environ.get('MAX_TOKENS', 1024))
    )

def get_embeddings():
    """Use FakeEmbeddings for simple RAG"""
    return FakeEmbeddings(size=384)

def process_pdf(file_path):
    """Process PDF and create FAISS vector store"""
    global current_vectorstore, current_chain, conversation_history
    
    try:
        # Load and split PDF
        loader = PyPDFLoader(file_path)
        documents = loader.load()
        
        if not documents:
            raise ValueError("No content found in PDF")
        
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            length_function=len
        )
        splits = text_splitter.split_documents(documents)
        
        # Create vector store
        embeddings = get_embeddings()
        current_vectorstore = FAISS.from_documents(splits, embeddings)
        
        # Create conversation chain
        memory = ConversationBufferMemory(
            memory_key="chat_history",
            return_messages=True,
            output_key="answer"
        )
        
        current_chain = ConversationalRetrievalChain.from_llm(
            llm=get_llm(),
            retriever=current_vectorstore.as_retriever(search_kwargs={"k": 3}),
            memory=memory,
            return_source_documents=True,
            verbose=False
        )
        
        conversation_history = []
        
        return True, f"PDF processed. Found {len(documents)} pages, {len(splits)} chunks."
    
    except Exception as e:
        return False, f"Error processing PDF: {str(e)}"

class handler(BaseHTTPRequestHandler):
    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
    
    def do_POST(self):
        try:
            content_type = self.headers.get('Content-Type', '')
            
            if 'multipart/form-data' in content_type:
                # Handle file upload
                import cgi
                import io
                
                # Parse multipart form data
                fs = cgi.FieldStorage(
                    fp=self.rfile,
                    headers=self.headers,
                    environ={'REQUEST_METHOD': 'POST',
                            'CONTENT_TYPE': content_type}
                )
                
                if 'pdf' not in fs:
                    self.send_response(400)
                    self.send_header('Content-Type', 'application/json')
                    self.send_header('Access-Control-Allow-Origin', '*')
                    self.end_headers()
                    self.wfile.write(json.dumps({'error': 'No PDF file provided'}).encode('utf-8'))
                    return
                
                file_item = fs['pdf']
                if not file_item.filename:
                    self.send_response(400)
                    self.send_header('Content-Type', 'application/json')
                    self.send_header('Access-Control-Allow-Origin', '*')
                    self.end_headers()
                    self.wfile.write(json.dumps({'error': 'No file selected'}).encode('utf-8'))
                    return
                
                if not file_item.filename.lower().endswith('.pdf'):
                    self.send_response(400)
                    self.send_header('Content-Type', 'application/json')
                    self.send_header('Access-Control-Allow-Origin', '*')
                    self.end_headers()
                    self.wfile.write(json.dumps({'error': 'Only PDF files are allowed'}).encode('utf-8'))
                    return
                
                # Save to temp file
                with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp_file:
                    file_data = file_item.file.read()
                    tmp_file.write(file_data)
                    tmp_path = tmp_file.name
                
                try:
                    # Process PDF
                    success, message = process_pdf(tmp_path)
                    
                    if success:
                        response_data = {
                            'message': message,
                            'filename': file_item.filename,
                            'file_size': len(file_data)
                        }
                        self.send_response(200)
                    else:
                        response_data = {'error': message}
                        self.send_response(500)
                finally:
                    # Clean up temp file
                    if os.path.exists(tmp_path):
                        os.remove(tmp_path)
                
                self.send_header('Content-Type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(json.dumps(response_data).encode('utf-8'))
                
            else:
                self.send_response(400)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(json.dumps({'error': 'Invalid content type'}).encode('utf-8'))
            
        except Exception as e:
            print(f"Upload error: {str(e)}")
            print(traceback.format_exc())
            
            self.send_response(500)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps({'error': f'Server error: {str(e)}'}).encode('utf-8'))