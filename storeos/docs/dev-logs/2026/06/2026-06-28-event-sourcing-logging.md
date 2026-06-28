# 개발 노트: 이벤트 소싱(Event Sourcing) 기반 통합 데이터 로깅 아키텍처

## 1. 개요
- **작성일**: 2026-06-28
- **작성자**: Antigravity
- **목적**: 기존 하위 호환성을 배제하고, 효율성과 확장성을 극대화한 포괄적 로깅 시스템(`SystemEventLog`)을 신규 구축합니다. 더불어 데이터 초기화, 백업, 특정 시점 복원(Replay) 기능을 도입하여 에이전트 실험 재현성과 시스템 디버깅 효율을 비약적으로 끌어올립니다.

---

## 2. 주요 변경 사항

- **[DELETE/NEW]** `[storeos/backend/db_models/models.py](file:///home/kombu/workspace/k2n-storeos-hive/storeos/backend/db_models/models.py)`
  - 구 `EventLog` 모델 삭제.
  - `EventType`(참조형) 및 `SystemEventLog`(시계열-JSONB 기반) 신규 구현. 빠른 쿼리를 위해 주요 필드(`component`, `created_at`, `session_id`)에 인덱싱(`db_index=True`) 적용.
- **[MODIFY]** `[storeos/backend/agents/orchestrator.py](file:///home/kombu/workspace/k2n-storeos-hive/storeos/backend/agents/orchestrator.py)`
  - 구 `EventLog` 사용처를 모두 신규 `SystemEventLog` 구조에 맞게 리팩토링.
- **[NEW]** `[storeos/backend/db_models/management/commands/log_manager.py](file:///home/kombu/workspace/k2n-storeos-hive/storeos/backend/db_models/management/commands/log_manager.py)`
  - Django 커스텀 관리 명령어 도입. `--action backup|clear|restore` 기능을 통해 데이터베이스를 통째로 백업, 초기화, 특정 시간 기준 복원이 가능하도록 구현.
- **[NEW]** `[storeos/backend/tests/test_log_manager.py](file:///home/kombu/workspace/k2n-storeos-hive/storeos/backend/tests/test_log_manager.py)`
  - 백업-초기화-시점복원 로직에 대한 검증 테스트 추가.

---

## 3. 구현 세부 사항 및 예시 데이터

### 3-1. 구조의 확장성 (JSON Payload)
관계형 데이터베이스에 의존하던 틀을 깨고, `SystemEventLog`에 `payload (JSONField)`를 도입했습니다. 
아래는 **CustomerAgent가 주문을 파싱했을 때 저장되는 실제 JSON 데이터 예시**입니다.

```json
{
  "event_type_code": "LLM_INFERENCE",
  "component": "CustomerAgent",
  "session_id": "session_10523",
  "level": "INFO",
  "message": "아메리카노 2잔 줘 -> 주문 의도로 분류 성공",
  "payload": {
    "raw_input": "아메리카노 2잔 줘",
    "prompt_tokens_used": 150,
    "eval_tokens_used": 35,
    "latency_ms": 850,
    "parsed_json_output": {
      "intent": "order",
      "items": [
        {"item_name": "아메리카노", "quantity": 2, "price": 3000}
      ]
    }
  },
  "created_at": "2026-06-28T10:20:15Z"
}
```
이러한 유연한 구조 덕분에, Ollama의 프롬프트 버전, 실행 속도, 에러 덤프 스택까지 스키마 변경 없이 무한히 로깅할 수 있습니다.

### 3-2. 이벤트 소싱을 위한 복원(Restore) 로직
`log_manager`는 단순한 백업뿐 아니라 `restore` 과정에서 `--until` 파라미터를 받습니다.
```python
if until_dt and dt > until_dt:
    continue # 지정된 시점 이후의 로그는 복원 안함
```
이를 통해 특정 버그가 발생하기 직전 상태까지만 DB를 돌려놓고, 문제를 똑같이 재현하여 디버깅할 수 있습니다.

---

## 4. 검증 결과 및 사용 가이드

**터미널 테스트 통과 내역**:
```bash
$ pytest tests/test_log_manager.py -v
tests/test_log_manager.py::test_backup_and_clear_logs PASSED
tests/test_log_manager.py::test_restore_logs_until PASSED
```

**실제 명령어 사용 가이드**:

1. **전체 백업하기 (JSON 덤프)**
   ```bash
   python manage.py log_manager --action backup --out backup_20260628.json
   ```
2. **모든 로그 초기화 (백지 상태)**
   ```bash
   python manage.py log_manager --action clear
   ```
3. **특정 시점까지 복원하기 (재현용)**
   ```bash
   python manage.py log_manager --action restore --file backup_20260628.json --until "2026-06-28T15:30:00"
   ```

---

## 5. 향후 작업 계획
- 데이터 로깅 기반이 완벽히 갖춰졌으므로, **Phase 3 (에이전트 통합 워크플로우)** 테스트 시 발생하는 모든 주문(Order), 알림(ManagerAlert) 생성 내역까지 이 로깅 시스템에 연동시켜 투명성을 확보할 예정입니다.
