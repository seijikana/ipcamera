import io
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

WIDTH, HEIGHT, FRAMERATE = 1280, 720, 15
BOUNDARY = b'FRAME'

latest_frame = None
frame_lock = threading.Lock()
frame_event = threading.Event()

def capture_loop():
    global latest_frame
    cmd = [
        'rpicam-vid', '-t', '0', '--codec', 'mjpeg',
        '--rotation', '180',
        '--width', str(WIDTH), '--height', str(HEIGHT),
        '--framerate', str(FRAMERATE), '-o', '-',
        '--nopreview',
    ]
    while True:
        try:
            proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, bufsize=0)
            buf = b''
            while True:
                chunk = proc.stdout.read(4096)
                if not chunk:
                    break
                buf += chunk
                while True:
                    start = buf.find(b'\xff\xd8')
                    end = buf.find(b'\xff\xd9')
                    if start != -1 and end != -1 and end > start:
                        jpg = buf[start:end+2]
                        buf = buf[end+2:]
                        with frame_lock:
                            latest_frame = jpg
                        frame_event.set()
                        frame_event.clear()
                    else:
                        break
        except Exception as e:
            print('capture error:', e)
        time.sleep(2)

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path in ('/', '/index.html'):
            html = (
                b'<!DOCTYPE html><html>'
                b'<head><meta name="viewport" content="width=device-width, initial-scale=1">'
                b'<title>IP Camera</title>'
                b'<style>body{margin:0;background:#111;display:flex;justify-content:center;'
                b'align-items:center;height:100vh;}img{max-width:100%;max-height:100vh;}</style>'
                b'</head><body><img src="/stream.mjpg"></body></html>'
            )
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(html)))
            self.end_headers()
            self.wfile.write(html)
            return
        if self.path == '/stream.mjpg':
            self.send_response(200)
            self.send_header('Content-Type', f'multipart/x-mixed-replace; boundary={BOUNDARY.decode()}')
            self.end_headers()
            try:
                while True:
                    frame_event.wait(timeout=2)
                    with frame_lock:
                        frame = latest_frame
                    if frame is None:
                        time.sleep(0.1)
                        continue
                    self.wfile.write(b'--' + BOUNDARY + b'\r\n')
                    self.wfile.write(b'Content-Type: image/jpeg\r\n')
                    self.wfile.write(f'Content-Length: {len(frame)}\r\n\r\n'.encode())
                    self.wfile.write(frame)
                    self.wfile.write(b'\r\n')
            except (BrokenPipeError, ConnectionResetError):
                pass
            return
        self.send_response(404)
        self.end_headers()

    def log_message(self, fmt, *args):
        pass

if __name__ == '__main__':
    t = threading.Thread(target=capture_loop, daemon=True)
    t.start()
    server = ThreadingHTTPServer(('0.0.0.0', 8081), Handler)
    print(f'Streaming at http://0.0.0.0:8081/')
    server.serve_forever()
