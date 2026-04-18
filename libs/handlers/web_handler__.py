import cv2
import time
import random
import threading
from flask import Flask, Response, render_template_string
from flask_cors import CORS
from .base_handler import BaseHandler

# Global dictionary to store the latest encoded frame for each pipeline
# { 'pipe_name': b'jpeg_data' }
latest_frames = {}
frame_lock = threading.Lock()

app = Flask(__name__)
CORS(app)

# HTML template for a simple dashboard showing all streams
INDEX_HTML = """
<html>
    <head>
        <title>Multi-Webcam Monitoring</title>
        <style>
            .stream-container { display: flex; flex-wrap: wrap; gap: 20px; padding: 20px; }
            .stream-box { border: 2px solid #333; padding: 10px; border-radius: 8px; }
            h2 { margin-top: 0; }
        </style>
    </head>
    <body>
        <h1>Multi-Webcam Monitoring Dashboard</h1>
        <div class="stream-container">
            {% for pipe_name in pipe_names %}
            <div class="stream-box">
                <h2>{{ pipe_name }}</h2>
                <img src="/video_feed/{{ pipe_name }}" width="480">
            </div>
            {% endfor %}
        </div>
    </body>
</html>
"""

@app.route('/')
def index():
    with frame_lock:
        pipe_names = list(latest_frames.keys())
    return render_template_string(INDEX_HTML, pipe_names=pipe_names)

@app.route('/api/cameras')
def get_cameras():
    with frame_lock:
        # Return currently active pipeline names
        return {"cameras": list(latest_frames.keys())}

def generate_frames(pipe_name):
    while True:
        with frame_lock:
            frame = latest_frames.get(pipe_name)
        
        if frame is None:
            time.sleep(0.1)
            continue
        
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')
        time.sleep(0.04) # ~25 FPS

@app.route('/video_feed/<pipe_name>')
def video_feed(pipe_name):
    return Response(generate_frames(pipe_name),
                    mimetype='multipart/x-mixed-replace; boundary=frame')

class WebHandler__(BaseHandler):
    _server_started = False
    _server_lock = threading.Lock()

    def __init__(self, config):
        super().__init__(config)
        self.port = config.get('port', 5000)
        self.view_w = config.get('view_width', 640)
        self.view_h = config.get('view_height', 480)
        self.show_info = config.get('show_info', True)
        self.draw_dets = config.get('draw_detections', True)
        self.draw_tracks = config.get('draw_tracks', True)
        
        # Start server only once
        with WebHandler__._server_lock:
            if not WebHandler__._server_started:
                threading.Thread(target=self._run_server, daemon=True).start()
                WebHandler__._server_started = True

    def _run_server(self):
        import logging
        log = logging.getLogger('werkzeug')
        log.setLevel(logging.ERROR)
        print(f"[WebHandler__] Dashboard available at http://localhost:{self.port}/")
        app.run(host='0.0.0.0', port=self.port, threaded=True, use_reloader=False)

    def handle(self, data, shm_reader):
        original_img = shm_reader.get(data['shm_meta'])
        pipe_name = data.get('pipe_name', 'Unknown')

        h_orig, w_orig = original_img.shape[:2]
        if self.view_w != w_orig or self.view_h != h_orig:
            frame = cv2.resize(original_img, (self.view_w, self.view_h))
        else:
            frame = original_img.copy()

        # Drawing logic (same as original)
        if self.show_info:
            cv2.putText(frame, f"{pipe_name} | F:{data.get('frame_id', 0)}", (20, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

        if self.draw_dets:
            for det in data.get('detections', []):
                x1, y1, x2, y2 = self._to_pixel(det[:4])
                cv2.rectangle(frame, (x1, y1), (x2, y2), (255, 0, 0), 2)

        if self.draw_tracks:
            for trk in data.get('tracks', []):
                x1, y1, x2, y2 = self._to_pixel(trk[:4])
                tid = int(trk[4])
                cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 255), 2)
                cv2.putText(frame, f"ID:{tid}", (x1, y1-10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)

        # Encode and store in the global dictionary
        ret, buffer = cv2.imencode('.jpg', frame)
        if ret:
            with frame_lock:
                latest_frames[pipe_name] = buffer.tobytes()

    def _to_pixel(self, bbox_norm):
        x1 = int(bbox_norm[0] * self.view_w)
        y1 = int(bbox_norm[1] * self.view_h)
        x2 = int(bbox_norm[2] * self.view_w)
        y2 = int(bbox_norm[3] * self.view_h)
        return x1, y1, x2, y2

    def release(self):
        pass
