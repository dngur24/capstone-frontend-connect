# 다중 웹캠 독립 제어 시스템 리팩토링 (`multi_webcam__.md`)

본 문서는 웹캠 2개 이상 사용 시 발생하는 화면 출력 중첩 및 Flask 스트리밍 중단 문제를 해결하기 위해 적용된 수정 사항을 설명합니다.

---

## 1. 핵심 해결 과제
1.  **화면 분리**: 하나의 OpenCV 창에 모든 영상이 겹쳐 나오던 방식을 `pipe_name` 기반의 개별 창 방식으로 전환.
2.  **웹 스트리밍 분리**: 전역 변수 하나에 모든 프레임을 담던 방식에서 딕셔너리를 이용한 파이프라인별 독립 경로(Dynamic Routing) 방식으로 전환.
3.  **리소스 충돌 방지**: 다중 웹캠 실행 시 발생하는 포트 충돌 및 공유 메모리 타임아웃 문제 해결.

---

## 2. 주요 수정 파일 및 로직 설명

### ① `libs/handlers/screen_handler__.py` (개별 창 제어)
*   **수정 전**: 고정된 `window_name` 하나만을 사용하여 모든 영상이 한 창에 출력됨.
*   **수정 후 (Logic)**:
    - `handle` 메서드 호출 시 전달되는 `data['pipe_name']`을 사용하여 창 이름을 동적으로 생성: `win_name = f"[{pipe_name}] Monitoring"`.
    - `cv2.namedWindow`를 통해 파이프라인별 독립 창을 관리.
    - `self.windows` 세트를 사용하여 생성된 모든 창의 목록을 유지하고 `release` 시 일괄 종료.

### ② `libs/handlers/web_handler__.py` (다중 웹 스트리밍)
*   **수정 전**: 단일 전역 변수 `latest_frame`과 단일 경로 `/video_feed`만 지원.
*   **수정 후 (Logic)**:
    - **동적 딕셔너리**: `latest_frames = {}` (Key: 파이프라인 이름, Value: 프레임 데이터).
    - **동적 라우팅**: `@app.route('/video_feed/<pipe_name>')`를 통해 각 카메라에 개별 접근 가능.
    - **통합 대시보드**: `/` 접속 시 모든 활성 스트림을 격자 형태로 보여주는 HTML 제공.
    - **싱글톤 서버**: `_server_started` 플래그를 사용하여 여러 핸들러가 생성되어도 Flask 서버는 단 하나만 실행되도록 보장 (포트 충돌 방지).

### ③ `core/outputs/aggregator__.py` (다중 리더 지원)
*   **수정 사항**:
    - `self.readers = {}`를 통해 여러 개의 `SharedMemoryReader`를 관리.
    - 데이터가 들어올 때마다 `shm_name`을 확인하여 해당되는 공유 메모리 리더를 동적으로 연결.

### ④ `main__.py` (프로세스 오케스트레이션)
*   **실행 순서 최적화**: 
    1.  **스트리머 우선 실행**: 공유 메모리를 먼저 생성.
    2.  **지연 시간 부여**: `time.sleep(2.0)`을 통해 하드웨어 및 메모리 준비 시간 확보.
    3.  **파이프라인 및 수집기 실행**: 생성된 메모리에 안전하게 접속.

---

## 3. 수정된 설정 구성 (`configs/webcam_multi_yolo11_bytetracker__.yaml`)

```yaml
output:
  mode: "sync"
  handlers:
    # 1. 로컬 모니터링: 웹캠별 독립 창 생성
    - type: "ScreenHandler__"
      enable: true
      view_width: 640
      view_height: 480
    
    # 2. 웹 모니터링: http://localhost:5000 에서 통합 대시보드 제공
    - type: "WebHandler__"
      enable: true
      port: 5000
      view_width: 640
      view_height: 480
```

---

## 4. 실행 및 확인
*   **명령어**: `python main__.py -c configs/webcam_multi_yolo11_bytetracker__.yaml`
*   **결과**:
    - 바탕화면에 각 파이프라인 이름이 붙은 여러 개의 OpenCV 창이 나타남.
    - 브라우저에서 `localhost:5000` 접속 시 모든 카메라 영상을 실시간으로 확인 가능.
