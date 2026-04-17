# 512MB VRAM 환경 최적화 가이드 (512mb_state.md)

본 문서는 제한된 VRAM(512MB) 환경에서 발생하는 `SharedMemory 'shm_cam_1' not found` 에러를 해결하기 위한 코드 및 설정 수정안을 담고 있습니다.

---

## 1. 하드웨어 최적화 설정 (`configs/webcam_multi_yolo11_bytetracker__.yaml`)

VRAM 부족으로 인한 프로세스 정지를 막기 위해 **CPU 추론 모드**를 권장하며, 메모리 점유율을 낮추기 위해 해상도와 버퍼를 축소합니다.

```yaml
setting:
  project_name: "Multi-Webcam-LowVRAM"

sources:
  - id: "cam_0"
    type: "WebcamSource"
    device_index: 0
    shared_memory_name: "shm_cam_0"
    width: 320         # 해상도 대폭 축소 (1280 -> 320)
    height: 240
    fps: 15            # 연산량 감소를 위해 FPS 하향
    buffer_size: 5     # RAM 점유를 위해 버퍼 최소화
  - id: "cam_1"
    type: "WebcamSource"
    device_index: 1
    shared_memory_name: "shm_cam_1"
    width: 320
    height: 240
    fps: 15
    buffer_size: 5

pipelines:
  - name: "Office_Cam"
    source_id: "cam_0"
    enable: true
    gpu_id: -1         # CPU 모드 강제 (-1)
    detector:
      type: "Yolo11Detector"
      weights_path: assets/weights/yolo11n.pt
      imgsz: 320       # 추론 사이즈 축소
      conf: 0.5
    tracker:
      type: "BYTETracker"
      fps: 15

  - name: "Hallway_Cam"
    source_id: "cam_1"
    enable: true
    gpu_id: -1         # CPU 모드 강제
    detector:
      type: "Yolo11Detector"
      weights_path: assets/weights/yolo11n.pt
      imgsz: 320
      conf: 0.5
    tracker:
      type: "BYTETracker"
      fps: 15

output:
  mode: "sync"
  handlers:
    - type: "ScreenHandler__"
      enable: true
      view_width: 320
      view_height: 240
```

---

## 2. 프로세스 시작 순서 수정 (`main__.py`)

스트리머가 공유 메모리를 먼저 생성할 수 있도록 실행 순서를 보장하고 대기 시간을 부여합니다.

```python
import multiprocessing as mp
import yaml
import argparse
import time
from core.sources.streamer_ import SourceStreamer_
from core.pipelines.executor_ import PipelineExecutor_
from core.outputs.aggregator__ import OutputAggregator__

if __name__ == "__main__":
    mp.set_start_method("spawn")
    # ... (생략: 인자 파싱 및 설정 로드)

    # 1. 큐 및 맵핑 정보 사전 계산
    source_to_queues = {}
    pipeline_confs = []
    for pipe_conf in config.get('pipelines', []):
        if not pipe_conf.get('enable', True): continue
        src_id = pipe_conf.get('source_id')
        p_in_q = mp.Queue()
        if src_id not in source_to_queues: source_to_queues[src_id] = []
        source_to_queues[src_id].append(p_in_q)
        pipeline_confs.append((pipe_conf, p_in_q))

    # 2. 스트리머를 가장 먼저 실행하여 공유 메모리 생성
    for src_conf in config.get('sources', []):
        src_id = src_conf['id']
        shm_name = src_conf['shared_memory_name']
        queues = source_to_queues.get(src_id, [])
        if not queues: continue
        
        streamer = SourceStreamer_(src_conf, shm_name, queues)
        streamer.start()
        processes.append(streamer)

    print(">>> Streamers started. Waiting 2.0s for SHM initialization...")
    time.sleep(2.0) # 하드웨어 초기화 및 메모리 할당 대기 시간 (중요)

    # 3. 파이프라인 실행
    for pipe_conf, p_in_q in pipeline_confs:
        src_id = pipe_conf.get('source_id')
        src_meta = next((s for s in config.get('sources', []) if s['id'] == src_id), None)
        shm_name = src_meta['shared_memory_name']
        executor = PipelineExecutor_(pipe_conf, p_in_q, result_queue, shm_name)
        executor.start()
        processes.append(executor)

    # 4. 수집기 실행
    aggregator = OutputAggregator__(config.get('output', {}), result_queue)
    aggregator.start()
    processes.append(aggregator)
    # ... (이하 동일)
```
