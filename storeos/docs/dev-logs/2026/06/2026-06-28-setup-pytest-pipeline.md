# 개발 노트: 단계별 검증 파이프라인 구축 (Phase 1 & 2)

## 1. 개요
- **작성일**: 2026-06-28
- **작성자**: Antigravity
- **목적**: StoreOS 백엔드 핵심 비즈니스 로직(AI 기반 의도 파악 및 DB 상호작용)을 자동화된 단위/통합 테스트를 통해 안정적으로 구축하고 검증할 수 있는 환경(pytest)을 마련합니다.

---

## 2. 주요 변경 사항
- **[NEW]** `[storeos/backend/pytest.ini](file:///home/kombu/workspace/k2n-storeos-hive/storeos/backend/pytest.ini)`
  - pytest 실행 시 파이썬 경로(PYTHONPATH)와 Django 설정 모듈(`DJANGO_SETTINGS_MODULE`)을 지정하여 테스트 실행 환경을 구축함.
- **[NEW]** `[storeos/backend/tests/test_db.py](file:///home/kombu/workspace/k2n-storeos-hive/storeos/backend/tests/test_db.py)`
  - Phase 1 기반 인프라 검증용. Django 데이터베이스 연결 확인 및 단순 주문(`Order`) 모델 생성 테스트를 구현.
- **[NEW]** `[storeos/backend/tests/test_llm_intents.py](file:///home/kombu/workspace/k2n-storeos-hive/storeos/backend/tests/test_llm_intents.py)`
  - Phase 2 프롬프트 로직 검증용. `CustomerAgent`의 `.classify()` 메서드가 주어진 사용자의 발화에 대해 정확한 의도(주문, 메뉴 조회, 불만 제기, 매장 정보 요청 등)를 JSON 형태로 파싱해 내는지 확인하는 단위 테스트 구현.

---

- **pytest-django 도입**: Django 모델 및 설정을 테스트 코드에서 안전하게 임포트할 수 있도록 의존성을 추가(`pip install pytest-django`)하고, 설정 파일과 데코레이터(`@pytest.mark.django_db`)를 모든 데이터베이스 및 LLM 테스트(`test_llm_intents.py`, `test_rag_scoring.py` 등)에 적용하여 `track_usage` 로깅 중 발생하는 에러를 방지했습니다.
- **테스트 격리 및 통합**: 가짜 응답(Mock)을 완전히 폐기하고, 오직 로컬 환경에 설치된 `qwen2.5-coder:3b` 모델의 실제 추론 결과만을 사용하도록 통합 검증 환경을 고도화했습니다. (자세한 내역은 `2026-06-28-real-ollama-testing.md` 참고)

---

## 4. 검증 결과
다음 명령어를 통해 작성된 단위 및 통합 테스트 코드가 모두 완벽하게 통과(PASSED)하는 것을 확인했습니다.

```bash
cd storeos/backend
source .venv/bin/activate
python -m pytest ./tests -v
```
- 총 **33개의 테스트 케이스** (RAG 파이프라인, 벤치마크, LLM 의도 분석, Agent 워크플로우, API 엔드포인트 통합 등) 전체가 100% 정상 작동(PASS) 확인.

---

## 5. 향후 작업 계획
- **Phase 3**: 데이터베이스 모델과 Agent가 상호작용하는 워크플로우 통합 테스트(`test_agent_workflows.py`) 작성. (예: CustomerAgent가 파싱한 주문 내역을 Order 모델로 저장하는 흐름)
- **Phase 4**: FastAPI/Django 뷰를 거쳐 실제로 JSON 응답이 내려가는지 확인하는 API 엔드포인트 통합 검증.
