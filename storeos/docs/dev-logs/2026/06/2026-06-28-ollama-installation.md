# 개발 노트: Ollama 로컬 설치 및 모델 구동

## 1. 개요
- **작성일**: 2026-06-28
- **작성자**: Antigravity
- **목적**: `sudo` 권한 제약으로 인해 시스템 전역(Global) Ollama 설치가 불가능한 환경에서, 로컬(User) 디렉토리에 Ollama 바이너리를 수동으로 설치하고 백그라운드로 실행하여 Hive 에이전트들을 활성화한다.

## 2. 문제 상황 및 원인 분석
- `kiosk.html` 등에서 "메뉴" 등을 질문했을 때 의도 파악 오류 발생.
- 백엔드 로그 확인 결과: `[CustomerAgent] LLM failed (Failed to connect to Ollama. Please check that Ollama is downloaded, running and accessible. https://ollama.com/download). Using fallback classifier.`
- **원인**: 백엔드 에이전트(`CustomerAgent`, `ManagerAgent`, `VisionAgent`)가 의존하고 있는 Ollama 서버가 설치 및 실행되지 않아 오프라인 키워드 폴백(Fallback) 로직으로 동작함. (폴백 로직은 사전에 정의된 특정 키워드 조합만 인식하므로 유연한 자연어 처리에 실패)
- **제약 조건**: 시스템에 `sudo` 암호를 입력할 수 없어, 공식 인스톨 셸 스크립트(`curl | sh`)가 실패함.

## 3. 해결 방안: User-Local 수동 설치
시스템 전역 설치 우회를 위해, Linux용 압축 패키지를 다운받아 로컬 `.local/bin`에 직접 바이너리를 배치.

### 3.1 다운로드 및 압축 해제
1. Ollama의 공식 다운로드 경로에서 최신 Linux-amd64용 압축 파일(`.tar.zst`)을 다운로드함.
2. `zstd`를 이용해 압축 해제 후 `~/.local/bin/ollama` 경로에 배치하고 실행 권한 부여 완료.

### 3.2 Ollama 서버 데몬 구동
1. 터미널 창을 닫아도 꺼지지 않도록 `nohup`을 사용해 로컬 백그라운드 프로세스로 Ollama 서버를 시작함.
   ```bash
   nohup ~/.local/bin/ollama serve > /tmp/ollama.log 2>&1 &
   ```

### 3.3 최적 모델 다운로드 (Pull)
앞서 하드웨어 평가에서 제안했던 **추천 1안(속도 최우선 SLM 조합)**에 맞춰 모델들을 다운로드함.
- **LLM**: `qwen2.5-coder:3b` (다국어 이해 및 JSON 출력 능력 우수, 메모리 최소화)
- **VLM**: `moondream` (초소형 비전-언어 모델, 좌석 상태 등 단순 확인용)

## 4. 향후 조치 및 기대 효과
1. 설치가 완료된 후부터는 백엔드 `CustomerAgent`와 `ManagerAgent`가 키워드 비교가 아닌, Qwen2.5 모델 기반의 지능적 7종 의도 분류를 수행하게 됨.
2. 따라서 "아메리 줘", "너무 멍청해됴" 같은 불완전한 문장이나 오타가 포함된 불만도 정확히 `order`나 `complaint` 의도로 파악할 수 있게 될 것임.
3. GPU(GTX 1070 8GB) VRAM 내에 모델이 상주하여, 응답 대기 시간이 획기적으로 줄어듦.

## 5. 설치 검증 (Automated Testing)
`pytest`를 활용하여 Ollama 서버 및 모델 정상 구동 여부를 자동 검증하는 테스트 코드를 추가함.
- **테스트 파일 경로**: `storeos/backend/tests/test_ollama.py`
- **검증 항목**:
  1. `ollama` 로컬 바이너리 존재 및 실행 권한 확인
  2. Ollama 백그라운드 서버 정상 응답(HTTP 200) 확인
  3. 필수 모델(`qwen2.5-coder:3b`, `moondream:latest`) 설치 여부 확인
  4. 텍스트 생성 API 추론(Inference) 동작 확인
- **실행 방법**:
  ```bash
  cd storeos/backend
  source .venv/bin/activate
  pytest tests/test_ollama.py -v
  ```
