# 다중 웹캠 지원을 위한 리팩토링 변경점 (Change Points)

본 리팩토링은 기존의 1:N (단일 소스 : 다수 파이프라인) 구조를 M:N (다수 소스 : 다수 파이프라인) 구조로 확장하여 2대 이상의 웹캠을 동시에 처리할 수 있도록 설계되었습니다.

## 1. 설정 구조 확장 (YAML)
- **기존**: `source` 섹션에 단일 웹캠 설정 정의.
- **변경**: `sources` 리스트를 통해 여러 웹캠 정의. 각 소스에 고유 `id`와 독립적인 `shared_memory_name` 부여.
- **매핑**: 각 파이프라인(`pipelines`) 설정에 `source_id` 필드를 추가하여 특정 웹캠 소스와 연결되도록 함.

## 2. 데이터 흐름 및 식별 (Streamer & Executor)
- **출처 명시**: `SourceStreamer_`가 프레임을 공유 메모리에 쓸 때, 메타데이터에 `shm_name`을 포함함.
- **결과 패키지 확장**: `PipelineExecutor_`가 분석 결과를 보낼 때, 원본 이미지가 들어있는 공유 메모리 이름을 `shm_name` 필드로 명시하여 Aggregator가 혼동하지 않게 함.

## 3. 다중 공유 메모리 리더 (Aggregator)
- **기존**: 생성 시 하나의 `shm_name`에만 연결됨.
- **변경**: `OutputAggregator_`는 내부적으로 `readers` 딕셔너리를 관리함. 결과 데이터가 들어올 때마다 해당 `shm_name`에 맞는 `SharedMemoryReader`를 동적으로 생성하거나 참조하여 이미지를 로드함.

## 4. 프로세스 오케스트레이션 (Main)
- **동적 스트리머 생성**: 설정된 `sources` 수만큼 `SourceStreamer_` 프로세스를 생성함.
- **큐 매핑**: 특정 소스를 구독하는 파이프라인들의 입력 큐만 해당 스트리머에게 전달하여 불필요한 데이터 복사를 방지함.

## 5. 생성된 파일 목록
- `configs/webcam_multi_yolo11_bytetracker.yaml`: 멀티 소스 테스트 설정.
- `main_.py`: 멀티 소스 실행 메인 스크립트.
- `core/sources/streamer_.py`: 소스 식별 기능이 추가된 스트리머.
- `core/pipelines/executor_.py`: 소스 정보를 전달하는 실행기.
- `core/outputs/aggregator_.py`: 다중 공유 메모리 대응 수집기.

## 6. 개별 윈도우 지원 (Separate Windows Support)
기존의 다중 웹캠 모드가 하나의 창에서 번갈아 출력되거나 합쳐서 출력되던 방식을 개선하여, 웹캠별로 독립된 OpenCV 창을 띄우도록 확장했습니다.

- **`libs/handlers/screen_handler__.py`**: `pipe_name`을 기반으로 개별 창(`cv2.namedWindow`)을 동적으로 생성하고 관리합니다. `release` 시 관리하던 모든 창을 닫습니다.
- **`core/outputs/aggregator__.py`**: 개별 윈도우 모드를 지원하는 수집기 프로세스입니다.
- **`main__.py`**: 개별 윈도우 모드를 실행하기 위한 메인 스크립트입니다.
- **`configs/webcam_multi_yolo11_bytetracker__.yaml`**: `ScreenHandler__` 및 `WebHandler__`를 사용하여 개별 창 및 웹 대시보드 모드를 테스트하기 위한 설정 파일입니다.

## 7. 다중 스트리밍 웹 대시보드 지원 (Multi-Stream Web Dashboard)
웹캠이 2개 이상일 때 Flask 웹페이지에서 화면이 나오지 않던 문제를 해결했습니다.

- **`libs/handlers/web_handler__.py`**: 
    - **동적 라우팅**: `/video_feed/<pipe_name>` 구조를 도입하여 각 웹캠 영상을 독립적인 경로로 스트리밍합니다.
    - **통합 대시보드**: 루트 경로(`/`) 접속 시 모든 웹캠 스트림을 한눈에 볼 수 있는 HTML 대시보드를 제공합니다.
    - **싱글톤 서버 구조**: 여러 핸들러가 생성되어도 Flask 서버는 하나만 실행되어 포트 충돌을 방지합니다.
