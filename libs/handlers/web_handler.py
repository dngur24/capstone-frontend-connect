import cv2
import time
import random
import threading
from flask import Flask, Response
from flask_cors import CORS
from .base_handler import BaseHandler

# Global variable to store the latest encoded frame
latest_frame = None
frame_lock = threading.Lock()

app = Flask(__name__)
CORS(app)

def generate_frames():
    global latest_frame
    while True:
        with frame_lock:
            if latest_frame is None:
                time.sleep(0.01)
                continue
            frame = latest_frame
        
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')
        time.sleep(0.03)  # Roughly 30 FPS

@app.route('/video_feed')
def video_feed():
    return Response(generate_frames(),
                    mimetype='multipart/x-mixed-replace; boundary=frame')

class WebHandler(BaseHandler):
    def __init__(self, config):
        super().__init__(config)
        self.port = config.get('port', 5000)
        self.view_w = config.get('view_width', 1280)
        self.view_h = config.get('view_height', 720)
        self.show_info = config.get('show_info', True)
        self.draw_dets = config.get('draw_detections', True)
        self.draw_tracks = config.get('draw_tracks', True)
        
        # Start Flask server in a separate thread
        self.server_thread = threading.Thread(target=self._run_server, daemon=True)
        self.server_thread.start()
        print(f"[WebHandler] Server started on port {self.port}")

    def _run_server(self):
        # Disable Flask logging to keep console clean
        import logging
        log = logging.getLogger('werkzeug')
        log.setLevel(logging.ERROR)
        app.run(host='0.0.0.0', port=self.port, threaded=True)

    def handle(self, data, shm_reader):
        original_img = shm_reader.get(data['shm_meta'])

        h_orig, w_orig = original_img.shape[:2]
        if self.view_w != w_orig or self.view_h != h_orig:
            frame = cv2.resize(original_img, (self.view_w, self.view_h))
        else:
            frame = original_img.copy()

        pipe_name = data.get('pipe_name', 'Unknown')
        frame_id = data.get('frame_id', 0)
        detections = data.get('detections', [])
        tracks = data.get('tracks', [])

        if self.show_info:
            cv2.putText(frame, f"{pipe_name} | F:{frame_id}", (20, 40),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
            
            timing = data.get('shm_meta', {}).get('timing', {})
            if timing:
                y_offset = 70
                for key, val in timing.items():
                    cv2.putText(frame, f"{key}: {val*1000:.1f}ms", (20, y_offset),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
                    y_offset += 25
                total = sum(timing.values())
                cv2.putText(frame, f"total: {total*1000:.1f}ms", (20, y_offset),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 200, 255), 2)

        if self.draw_dets:
            for det in detections:
                x1, y1, x2, y2 = self._to_pixel(det[:4])
                cid = int(det[-1])
                color = self.class_color(cid)
                cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)

        if self.draw_tracks:
            for trk in tracks:
                x1, y1, x2, y2 = self._to_pixel(trk[:4])
                tid = int(trk[4])
                cid = int(trk[5])
                color = self.class_color(cid)
                cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
                cv2.putText(frame, f"ID:{tid}", (x1, y1-10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)

        # Encode frame as JPEG
        ret, buffer = cv2.imencode('.jpg', frame)
        if ret:
            global latest_frame
            with frame_lock:
                latest_frame = buffer.tobytes()

    def _to_pixel(self, bbox_norm, clip=True):
        x1 = int(bbox_norm[0] * self.view_w)
        y1 = int(bbox_norm[1] * self.view_h)
        x2 = int(bbox_norm[2] * self.view_w)
        y2 = int(bbox_norm[3] * self.view_h)

        if clip:
            x1 = max(0, min(x1, self.view_w))
            y1 = max(0, min(y1, self.view_h))
            x2 = max(0, min(x2, self.view_w))
            y2 = max(0, min(y2, self.view_h))
        return x1, y1, x2, y2

    def class_color(self, class_id):
        random.seed(class_id)
        return (random.randint(0, 255), random.randint(0, 255), random.randint(0, 255))

    def release(self):
        pass
