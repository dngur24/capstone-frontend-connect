# 🚀 실시간 객체 추적 시스템 - 프론트엔드 연동 가이드

본 프로젝트는 Python 기반의 실시간 객체 탐지 및 추적(YOLO11 + ByteTracker) 결과를 React 웹 대시보드에 실시간으로 출력하기 위해 MJPEG 스트리밍 아키텍처를 도입했습니다.

## 1. 시스템 아키텍처
- **Backend (Python):** `OutputAggregator` 프로세스 내에서 `WebHandler`가 Flask 서버를 구동하여 가공된 프레임을 MJPEG 스트림으로 제공합니다.
- **Frontend (React):** 대시보드의 `<img>` 태그를 통해 백엔드의 스트리밍 엔드포인트(`:5000/video_feed`)에 직접 연결합니다.

## 2. 주요 구현 사항

### ✅ 백엔드: WebHandler (`libs/handlers/web_handler.py`)
- **기능:** 
    - OpenCV로 처리된 영상(BBox, ID, 성능 지표 포함)을 JPEG로 인코딩.
    - Flask 서버를 데몬 스레드로 실행하여 HTTP MJPEG 스트림 서비스.
    - `CORS` 설정을 통해 프론트엔드(Vite/React)의 접근 허용.
- **주요 엔드포인트:** `http://localhost:5000/video_feed`

### ✅ 설정: Config (`configs/webcam_yolo11_bytetracker.yaml`)
- `output.handlers` 섹션에 `WebHandler` 설정을 추가하여 시스템 시작 시 웹 서버가 자동으로 활성화되도록 구성했습니다.
```yaml
handlers:
  - type: "WebHandler"
    enable: true
    port: 5000
    view_width: 1280
    view_height: 720
```

### ✅ 프론트엔드: Dashboard (`frontend/src/pages/dashboard.jsx`)
- **실시간 연동:** 'CAM-A2' 카메라 소스를 백엔드 스트리밍 주소로 교체했습니다.
- **모달 뷰:** 개별 카메라 상세 보기(모달)에서도 동일한 실시간 스트림이 출력되도록 `img` 태그를 적용했습니다.

### ✅ 의존성: Requirements (`requirements.txt`)
- 웹 서버 구동을 위해 다음 패키지를 추가했습니다.
    - `flask`: 웹 서버 프레임워크
    - `flask-cors`: 교차 출처 리소스 공유 문제 해결

## 3. 실행 및 확인 방법

### Step 1: 백엔드 실행
환경을 업데이트한 후 객체 추적 시스템을 시작합니다.
```bash
pip install -r requirements.txt
python main.py -c configs/webcam_yolo11_bytetracker.yaml
```

### Step 2: 프론트엔드 실행
프론트엔드 개발 서버를 구동합니다.
```bash
cd frontend
npm install
npm run dev
```

### Step 3: 결과 확인
- 브라우저에서 `http://localhost:5173` 접속.
- 대시보드 중앙의 **CAM-A2** 화면에서 실시간 탐지 결과가 출력되는지 확인.

## 4. 향후 확장 가능성
- **Metadata 연동:** WebSocket을 도입하여 좌표 및 탐지 이벤트를 텍스트 데이터로 전송 (통계 그래프 및 실시간 로그 활용).
- **멀티 채널:** 여러 대의 카메라(CAM-B1, C4 등)에 대해 각각 다른 포트나 경로로 스트리밍 지원.
- **상태 제어:** 웹페이지의 'Settings'에서 백엔드의 Detector/Tracker 파라미터를 실시간으로 변경하는 API 연동.
