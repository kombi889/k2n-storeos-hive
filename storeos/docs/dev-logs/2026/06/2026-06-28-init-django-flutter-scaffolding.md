# 개발 노트: Django 백엔드 및 Flutter 프론트엔드 프로젝트 초기 뼈대 구축

## 1. 개요
- **작성일**: 2026-06-28
- **작성자**: Antigravity
- **목적**: K2N StoreOS - Hive 프로젝트의 기본 개발 아키텍처를 설계하고, Django 백엔드(REST API, WebSockets, DB Fallback, Agents)와 크로스플랫폼 Flutter 프론트엔드의 초기 디렉토리 구조 및 핵심 뼈대를 구현합니다.

---

## 2. 주요 변경 사항

- **[NEW]** `[storeos/backend/requirements.txt](file:///d:/workspace3/k2n-storeos-hive/storeos/backend/requirements.txt)`
  - Django, Daphne, Django Channels, Django Ninja, Psycopg2, Pillow, Ollama 등 프로젝트 구동에 필요한 라이브러리 명시.
- **[NEW]** `[storeos/backend/.env](file:///d:/workspace3/k2n-storeos-hive/storeos/backend/.env)`
  - 로컬 및 클라우드 배포 모드를 결정하는 환경 변수 파일. (로컬 데이터베이스 부재 시 SQLite로 자동 Fallback되도록 DB_HOST 주석 처리)
- **[NEW]** `[storeos/backend/config/settings.py](file:///d:/workspace3/k2n-storeos-hive/storeos/backend/config/settings.py)`
  - Daphne 및 Channels 웹소켓 레이어 세팅, 미디어 디렉토리(media/) 바인딩, SQLite/PostgreSQL Fallback 데이터베이스 라우팅 설정.
- **[NEW]** `[storeos/backend/db_models/models.py](file:///d:/workspace3/k2n-storeos-hive/storeos/backend/db_models/models.py)`
  - `CameraSnapshot`, `Order`, `OrderItem`, `DeviceState`, `EventLog` 테이블 설계.
  - VLM 스냅샷 촬영 이미지 파일이 서버 내 날짜/시간별 폴더(`snapshots/YYYY/MM/DD/HH/`)에 저장되도록 자동 폴더 분할 업로드 경로 로직 구현.
- **[NEW]** `[storeos/backend/api/routes.py](file:///d:/workspace3/k2n-storeos-hive/storeos/backend/api/routes.py)`
  - `django-ninja`를 활용해 대시보드 및 키오스크 연동용 REST API 엔드포인트(주문 생성/조회, 디바이스 제어, 스냅샷 목록/생성) 구현.
- **[NEW]** `[storeos/backend/db_models/consumers.py](file:///d:/workspace3/k2n-storeos-hive/storeos/backend/db_models/consumers.py)`
  - 실시간 이벤트 스트리밍 처리를 위한 Django Channels WebSocket Async Consumer (`StoreEventConsumer`) 정의.
- **[NEW]** `[storeos/backend/config/routing.py](file:///d:/workspace3/k2n-storeos-hive/storeos/backend/config/routing.py)` & `[storeos/backend/config/asgi.py](file:///d:/workspace3/k2n-storeos-hive/storeos/backend/config/asgi.py)`
  - `ws/storeos/events/` 채널 연결 및 HTTP와 WebSocket 프로토콜 분기 처리를 위한 ASGI/Daphne 설정.
- **[NEW]** `[storeos/backend/agents/](file:///d:/workspace3/k2n-storeos-hive/storeos/backend/agents/)`
  - `base.py`, `customer.py`, `vision.py`, `orchestrator.py`: Ollama LLM/VLM 호출 에이전트 클래스 구현. 로컬 AI 오프라인 시 동작하는 규칙 기반(Rule-based) 및 Mock 데이터 Fallback 처리 내장.
- **[NEW]** `[storeos/frontend/](file:///d:/workspace3/k2n-storeos-hive/storeos/frontend/)`
  - `pubspec.yaml`, `api_service.dart`, `main.dart`: 화면 너비에 따라 Admin Dashboard(웹), Kiosk(태블릿), Manager Mobile(앱) UI로 분기되는 반응형 Flutter 뼈대 화면 구축.
- **[NEW]** `[docker-compose.yml](file:///d:/workspace3/k2n-storeos-hive/docker-compose.yml)`
  - PostgreSQL 및 Redis 환경 구성을 위한 도커 컴포즈 파일.

---

## 3. 구현 세부 사항
- **이미지 업로드 경로 날짜별/시간별 분할**:
  ```python
  def snapshot_upload_path(instance, filename):
      now = timezone.now()
      ext = filename.split('.')[-1]
      new_filename = f"camera_{instance.camera_id}_{now.strftime('%M%S')}.{ext}"
      return os.path.join('snapshots', now.strftime('%Y/%m/%d/%H'), new_filename)
  ```
  이 헬퍼 함수를 통해 VLM이 캡처하는 스냅샷을 디스크 내에 체계적으로 격리하며, RDB(`CameraSnapshot`) 모델의 `image_file` 필드를 통해 저장 위치 경로를 연결하였습니다.
- **에이전트 조율 및 웹소켓 브로드캐스팅**:
  `MainOrchestrator` 클래스는 주문 텍스트가 접수되었을 때 `CustomerAgent`를 구동시켜 의도를 JSON으로 파싱하고, 그 결과를 Django DB에 기록한 뒤 `asgiref.sync.async_to_sync`를 사용해 웹소켓 그룹(`store_events`)에 속한 프론트엔드 클라이언트에 실시간 이벤트를 브로드캐스팅합니다.

---

## 4. 검증 결과
- **백엔드 ASGI/Daphne 실행 검증**:
  ```bash
  .venv\Scripts\python manage.py runserver 8000
  ```
  - **로그 출력**:
    ```text
    System check identified no issues (0 silenced).
    June 28, 2026 - 14:48:59
    Django version 4.2.30, using settings 'config.settings'
    Starting ASGI/Daphne version 4.2.2 development server at http://127.0.0.1:8000/
    Quit the server with CTRL-BREAK.
    ```
  - Django의 마이그레이션이 로컬 SQLite (`db.sqlite3`) 데이터베이스에 문제 없이 적용되었습니다.

---

## 5. 향후 작업 계획
- 로컬 또는 외부 Ollama 서버(Qwen2.5-VL, Llama3 등)와 직접 연동하여 음성 인식 및 비전 인식 기능을 활성화하고 실제 에이전트의 작동 흐름 검증.
- Flutter 프로젝트의 로컬 빌드 및 웹소켓 연결 UI 작동 상태 세부 튜닝.
