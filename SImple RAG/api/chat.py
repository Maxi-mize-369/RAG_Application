import os
import json
import traceback
from http.server import BaseHTTPRequestHandler

# Import shared state from upload module
current_chain = None
current_vectorstore = None
conversation_history = []

# Try to import from upload module
try:
    from upload import current_chain as upload_chain, conversation_history as upload_history
    current_chain = upload_chain
    conversation_history = upload_history
except ImportError:
    # If upload module hasn't been loaded yet, initialize empty
    conversation_history = []

class handler(BaseHTTPRequestHandler):
    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
    
    def do_POST(self):
        try:
            content_length = int(self.headers.get('Content-Length', 0))
            if content_length == 0:
                self.send_response(400)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(json.dumps({'error': 'No data provided'}).encode('utf-8'))
                return
            
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            
            if 'message' not in data:
                self.send_response(400)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(json.dumps({'error': 'No message provided'}).encode('utf-8'))
                return
            
            if current_chain is None:
                self.send_response(400)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(json.dumps({'error': 'Please upload a PDF first'}).encode('utf-8'))
                return
            
            user_message = data['message']
            
            # Get response from chain
            response = current_chain.invoke({
                "question": user_message,
                "chat_history": conversation_history
            })
            
            answer = response['answer']
            source_documents = response.get('source_documents', [])
            
            # Store conversation
            conversation_history.append({
                'user': user_message,
                'assistant': answer
            })
            
            # Prepare source information
            sources = []
            for doc in source_documents:
                sources.append({
                    'page': doc.metadata.get('page', 0) + 1,
                    'content': doc.page_content[:200] + '...' if len(doc.page_content) > 200 else doc.page_content
                })
            
            response_data = {
                'response': answer,
                'sources': sources
            }
            
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps(response_data).encode('utf-8'))
            
        except Exception as e:
            print(f"Chat error: {str(e)}")
            print(traceback.format_exc())
            
            self.send_response(500)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps({'error': f'Chat error: {str(e)}'}).encode('utf-8'))