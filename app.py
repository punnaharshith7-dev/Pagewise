"""Single-user local server. Only fixed routes are available."""
from engine import Assistant, BASE
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json, sys, threading, webbrowser

HOST = '127.0.0.1:8766'
lock = threading.Lock()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send(self, body, mime):
        self.send_response(200)
        self.send_header('Content-Type', mime+'; charset=utf-8')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', "default-src 'self'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; frame-ancestors 'none'")
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.headers.get('Host') != HOST or self.path != '/':
            return self.send_error(404)
        self.send((BASE/'index.html').read_bytes(),'text/html')

    def do_POST(self):
        if (self.path!='/ask' or self.headers.get('Host')!=HOST or
            self.headers.get('Origin')!='http://'+HOST or self.headers.get_content_type()!='application/json'):
            return self.send_error(403)
        try:
            size=int(self.headers.get('Content-Length',0))
            if not 0<size<=4096:
                raise ValueError
            question=json.loads(self.rfile.read(size))['q']
            if not isinstance(question,str) or not 0<len(question.strip())<=320:
                raise ValueError
        except (TypeError,KeyError,ValueError):
            return self.send_error(400)
        with lock:
            answer=bot.ask(question)
        if answer['page']:
            answer['context']=' '.join(bot.pages[answer['page']])
            for item in answer.get('sources', []):
                item['context'] = ' '.join(bot.pages[item['page']])
        self.send(json.dumps(answer).encode(),'application/json')


if __name__=='__main__':
    bot=Assistant()
    server=ThreadingHTTPServer(('127.0.0.1',8766),Handler)
    print('Pagewise is ready at http://'+HOST+'   |   Ctrl+C to stop',flush=True)
    if '--no-browser' not in sys.argv:
        webbrowser.open('http://'+HOST)
    server.serve_forever()
