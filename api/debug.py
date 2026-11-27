from http.server import BaseHTTPRequestHandler
import json
import sys
import os
import traceback

class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()

        info = {
            "python_version": sys.version,
            "sys_path": sys.path,
            "cwd": os.getcwd(),
            "env_keys": [k for k in os.environ.keys() if "KEY" not in k and "SECRET" not in k and "PASS" not in k]
        }

        try:
            ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            if ROOT_DIR not in sys.path:
                sys.path.insert(0, ROOT_DIR)
            import backend.main
            info["import_backend_main"] = "SUCCESS"
        except BaseException as exc:
            info["import_backend_main"] = "FAILED"
            info["exception_type"] = type(exc).__name__
            info["error"] = str(exc)
            info["traceback"] = traceback.format_exc()

        self.wfile.write(json.dumps(info, indent=2).encode("utf-8"))
