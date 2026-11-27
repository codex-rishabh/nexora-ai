from http.server import BaseHTTPRequestHandler
import json
import sys
import os

class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        
        info = {
            "status": "online",
            "message": "Vercel Python Function Handler is Working!",
            "python": sys.version,
            "cwd": os.getcwd(),
            "files": os.listdir(".")[:10]
        }
        self.wfile.write(json.dumps(info).encode('utf-8'))
        return
