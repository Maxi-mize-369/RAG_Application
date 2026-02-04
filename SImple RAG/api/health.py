import json
from http.server import BaseHTTPRequestHandler

# Import shared state
try:
    from upload import current_chain
except ImportError:
    current_chain = None

class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        
        response_data = {
            'status': 'healthy',
            'pdf_loaded': current_chain is not None
        }
        
        self.wfile.write(json.dumps(response_data).encode('utf-8'))