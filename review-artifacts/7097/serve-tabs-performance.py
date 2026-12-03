import http.server
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent / 'outputs' / 'tabs-performance'

class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def do_POST(self):
        if not re.fullmatch(r'/__trace/[a-z0-9-]+\.json', self.path):
            self.send_error(404)
            return
        target = ROOT / 'traces' / self.path.rsplit('/', 1)[1]
        target.parent.mkdir(exist_ok=True)
        target.write_bytes(self.rfile.read(int(self.headers['Content-Length'])))
        self.send_response(201)
        self.end_headers()
        self.wfile.write(b'ok')

http.server.ThreadingHTTPServer(('127.0.0.1', 5174), Handler).serve_forever()
