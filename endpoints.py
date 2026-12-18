import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class HealthHandler(BaseHTTPRequestHandler):

    def do_GET(self):
        if self.path == '/orders' and os.path.exists('/tmp/orders_down'):
            self.send_response(503)

        elif self.path in ['/api', '/orders', '/search']:
            self.send_response(200)

        else:
            self.send_response(404)

        self.end_headers()


server = ThreadingHTTPServer(('127.0.0.1', 8000), HealthHandler)
server.serve_forever()
