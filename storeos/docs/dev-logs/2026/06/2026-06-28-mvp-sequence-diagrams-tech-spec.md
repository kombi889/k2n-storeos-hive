# 개발 노트: MVP 프로토타입 설계 — 시퀀스 다이어그램 및 기술 구현 명세

## 1. 개요
- **작성일**: 2026-06-28
- **작성자**: Antigravity
- **목적**: MVP 시나리오 전체의 시퀀스 다이어그램을 작성하고, 각 구간별 필요한 기술 구현 목록과 단계별 검증 방법을 정의한다.

---

## 2. 주요 변경 사항

- **[NEW]** 시퀀스 다이어그램 6개 (Phase 0~6)
- **[NEW]** 기술 구현 리스트 (Backend Agent / API / DB / Frontend)
- **[NEW]** 단계별 검증 계획
- **[NEW]** 코드 구조 설계

---

## 3. 구현 세부 사항

### 3.1 전체 시퀀스 다이어그램

#### 참여자 (Participants)

```
고객(여왕벌)  →  키오스크UI  →  Django API  →  Orchestrator  →  각 Agent
                                                              ├─ ContextAgent
                                                              ├─ CustomerAgent
                                                              ├─ VisionAgent
                                                              ├─ ManagerAgent
                                                              └─ DeviceState(DB)
                                                    ↕ WebSocket
                              디스플레이UI  ←─────────┘
                              대시보드UI   ←──────────┘
벌집지기(로열가드)  →  키퍼UI  →  Django API  →  Orchestrator
```

---

#### Phase 0: 컨텍스트 수집 (고객 접속)

```
키오스크UI          Django API           Orchestrator        ContextAgent
    │                   │                     │                   │
    │── GET /api/context ──►                  │                   │
    │                   │── gather_context() ──►                  │
    │                   │                     │── get_context() ──►
    │                   │                     │                   │── 시간/날짜/계절 계산
    │                   │                     │                   │── 날씨API (or fallback)
    │                   │                     │◄── context JSON ──│
    │                   │                     │                   │
    │                   │                     │── broadcast("session_start") ──► [WS: 대시보드, 키퍼]
    │                   │                     │── broadcast("context") ──────► [WS: 디스플레이]
    │                   │                     │                   │
    │◄── context JSON ──│                     │                   │
    │                   │                     │                   │
    │ [상단바에 날씨/시간 표시]                │                   │
```

**검증**: `curl GET /api/context` → JSON 응답에 date, time_period, weather, temperature 포함 확인

---

#### Phase 1: 메뉴 문의

```
키오스크UI          Django API           Orchestrator        CustomerAgent
    │                   │                     │                   │
    │── POST /api/chat ─►                     │                   │
    │   {text:"메뉴 보여줘"}                  │                   │
    │                   │── handle_customer_chat() ──►            │
    │                   │                     │── classify(text) ──►
    │                   │                     │◄── {intent:"menu_inquiry"} ──│
    │                   │                     │                   │
    │                   │                     │── get_menu_list()  │
    │                   │                     │── build_response(context + menu)
    │                   │                     │                   │
    │                   │                     │── broadcast("customer_action") ──► [WS: 대시보드, 키퍼]
    │                   │                     │                   │
    │◄── {type:"menu",  │                     │                   │
    │     greeting:"화창한 토요일!",           │                   │
    │     items:[...]} ──│                     │                   │
    │                   │                     │                   │
    │ [메뉴 카드 렌더링] │                     │                   │
```

**검증**: `curl POST /api/chat -d '{"text":"메뉴 보여줘"}'` → intent=menu_inquiry, items 배열 포함

---

#### Phase 2: 컨텍스트 AI 추천

```
키오스크UI          Django API           Orchestrator        CustomerAgent    ContextAgent
    │                   │                     │                   │               │
    │── POST /api/chat ─►                     │                   │               │
    │   {text:"오늘 뭐가 좋을까?"}            │                   │               │
    │                   │── handle_customer_chat() ──►            │               │
    │                   │                     │── classify(text) ──►              │
    │                   │                     │◄── {intent:"recommendation"} ──│  │
    │                   │                     │                   │               │
    │                   │                     │── get_context() ──────────────────►│
    │                   │                     │◄── {season:여름, temp:28, ...} ───│
    │                   │                     │                   │               │
    │                   │                     │── recommend(text, context) ──►    │
    │                   │                     │◄── {recommendation, reason} ──│   │
    │                   │                     │                   │               │
    │                   │                     │── broadcast("customer_action") ──► [WS]
    │◄── {type:"recommendation",              │                   │               │
    │     text:"28°C 여름 아침엔...",          │                   │               │
    │     highlighted_item:"아이스 아메리카노"}│                   │               │
```

**검증**: 추천 응답에 현재 날씨/기온이 반영되었는지 확인

---

#### Phase 3: 주문 → 결제

```
키오스크UI          Django API           Orchestrator        CustomerAgent     DB
    │                   │                     │                   │             │
    │── POST /api/chat ─►                     │                   │             │
    │   {text:"아메리카노 한 잔"}             │                   │             │
    │                   │── handle_customer_chat() ──►            │             │
    │                   │                     │── classify+parse ──►            │
    │                   │                     │◄── {intent:"order", items:[...]}│
    │                   │                     │                   │             │
    │◄── {type:"order_confirm",               │                   │             │
    │     items:[{아메리카노,1,3000}],        │                   │             │
    │     order_id: null} ──│                 │                   │             │
    │                   │                     │                   │             │
    │ [주문 확인 카드 + 주문하기 버튼]        │                   │             │
    │                   │                     │                   │             │
    │── POST /api/orders ──►                  │                   │             │
    │   {items:[...]}   │                     │                   │             │
    │                   │────────────────────────────────────────────── INSERT ──►
    │                   │                     │                   │             │
    │◄── {order_id:7, status:"pending"} ──│   │                   │             │
    │                   │                     │                   │             │
    │ [결제하기 버튼 표시]                    │                   │             │
    │                   │                     │                   │             │
    │── POST /api/orders/7/confirm ──►        │                   │             │
    │                   │── handle_order_confirmed(7) ──►         │             │
    │                   │                     │── UPDATE status='confirmed' ──────►
    │                   │                     │── broadcast("order_confirmed") ──► [WS: 전체]
    │                   │                     │                   │             │
    │◄── {status:"confirmed", msg:"결제 완료!"}                  │             │
```

**검증**: 주문 생성 → DB 확인 → 결제 확인 → 상태 변경 확인

---

#### Phase 4: 멀티에이전트 병렬 실행 (주문 확정 직후 자동)

```
Orchestrator ──────── (handle_order_confirmed 내부, 병렬 실행) ─────────

    ┌─────── Thread/Task 1 ──────┐    ┌─────── Thread/Task 2 ──────┐
    │                            │    │                            │
    │  DeviceState               │    │  VisionAgent               │
    │  coffee_machine → brewing  │    │  analyze_store(context)    │
    │  DB UPDATE                 │    │  → occupancy: 3            │
    │                            │    │  → available: ["3번 창가"]  │
    │  broadcast("device_status")│    │  → reason: "맑은 날 창가"  │
    │  → "☕ 커피 제조 시작"      │    │                            │
    │                            │    │  broadcast("seat_recommend")│
    │  (3초 후)                  │    │  → "🪑 3번 창가 추천!"     │
    │  coffee_machine → ready    │    │                            │
    │  broadcast("device_status")│    └────────────────────────────┘
    │  → "☕ 커피 완성!"         │
    └────────────────────────────┘
                  │
                  ▼
    Orchestrator: 결과 합산 → 최종 메시지 생성
    broadcast("order_complete")
    → "☕ 커피 완성! 3번 창가에서 즐기세요 🐝☀️"

    [WS → 키오스크: 최종 메시지]
    [WS → 디스플레이: "☕ 제조 완료" + 좌석 업데이트]
    [WS → 대시보드: 상세 로그]
    [WS → 키퍼: 상세 로그]
```

**검증**: DeviceState DB 변경 확인 + WebSocket 이벤트 순서 확인 (brewing → seat → ready → complete)

---

#### Phase 5: 불만 감지 → 벌집지기 대응 → 공지 → 투표

```
키오스크UI      API/Orchestrator      ManagerAgent      키퍼UI(벌집지기)    디스플레이UI
    │                 │                    │                   │               │
    │─ POST /api/chat ►                   │                   │               │
    │  "너무 더워"     │                    │                   │               │
    │                 │─ classify(text) ───►                   │               │
    │                 │◄ {intent:"complaint", type:"환경_온도"} │               │
    │                 │                    │                   │               │
    │                 │─ create_alert(환경_온도, 27°C, 제안23°C)│               │
    │                 │─ broadcast("complaint_ack") ───────────────────────────►│
    │◄ "확인 중이에요!"│                    │                   │               │
    │                 │─ broadcast("manager_alert") ──────────►│               │
    │                 │                    │              🚨 알림 표시          │
    │                 │                    │                   │               │
    │                 │           벌집지기: "25도로 해줘"       │               │
    │                 │◄────── POST /api/manager/chat ─────────│               │
    │                 │─ classify_manager("25도로 해줘") ──►   │               │
    │                 │◄ {intent:"approve_modified", temp:25} ─│               │
    │                 │                    │                   │               │
    │                 │─ DeviceState(aircon, cooling, 25°C) ──── DB            │
    │                 │─ broadcast("device_status") ──────────►│               │
    │                 │                    │                   │               │
    │                 │─ broadcast("announcement") ────────────────────────────►│
    │                 │                    │                   │          📢 공지 표시
    │                 │                    │                   │          "현재 27°C →
    │                 │                    │                   │           25°C 조절"
    │                 │                    │                   │          [😊좋아요][🤔더낮춰]
    │                 │                    │                   │               │
    │◄ "온도 25°C     │                    │                   │               │
    │   조절 중! ❄️"  │                    │                   │               │
    │                 │                    │                   │               │
    │                 │    (고객들이 디스플레이에서 투표)        │               │
    │                 │◄──────── POST /api/display/vote ────────────────────────│
    │                 │─ broadcast("vote_update") ─────────────►               │
    │                 │                    │              📊 "좋아요 3명"       │
```

**검증**: 불만 입력 → 키퍼에 알림 → 벌집지기 응답 → 디스플레이 공지+투표 → 키오스크 결과 확인

---

#### Phase 5b: 커피 맛 평가 (E1)

```
키오스크UI      API/Orchestrator      CustomerAgent     디스플레이UI    대시보드/키퍼
    │                 │                    │                 │              │
    │ (커피 수령 후, 숫벌이 자동으로 리뷰 요청)               │              │
    │◄ "커피 어떠셨나요? 리뷰 시 🍯50pt!"   │                 │              │
    │                 │                    │                 │              │
    │─ POST /api/chat ►                   │                 │              │
    │  "진하고 맛있어요"                    │                 │              │
    │                 │─ classify(text) ───►                 │              │
    │                 │◄ {intent:"review", sentiment:"positive", │           │
    │                 │   keywords:["진하고","맛있어요"]}     │              │
    │                 │                    │                 │              │
    │                 │─ save_review(positive, 5star) ──── DB│              │
    │                 │─ broadcast("review_positive") ──────►│              │
    │                 │                    │           "고객 한마디:         │
    │                 │                    │            커피 맛 최고!"       │
    │                 │                    │           만족도 ⭐4.3          │
    │                 │                    │                 │              │
    │                 │─ broadcast("review_log") ──────────────────────────►│
    │                 │                    │                 │     [REVIEW] ⭐5
    │◄ "감사합니다!   │                    │                 │              │
    │  🍯50pt 적립!"  │                    │                 │              │

    ──── 부정 리뷰 시 ────

    │─ POST /api/chat ►                   │                 │              │
    │  "좀 연한 것 같아요"                  │                 │              │
    │                 │─ classify ──►      │                 │              │
    │                 │◄ {intent:"review", sentiment:"negative"}             │
    │                 │                    │                 │              │
    │                 │─ broadcast("review_negative") ─── (표시 안 함) ─────►│
    │                 │                    │                 │     ⚠️ 부정 리뷰
    │                 │                    │                 │     "좀 연한 것 같아요"
    │                 │                    │                 │     💡 분쇄 조정 제안
    │◄ "의견 감사합니다! 벌집지기에게 전달할게요 🍯50pt!"     │              │
```

**검증**: 긍정 리뷰 → 디스플레이에 표시 + 대시보드 로그 / 부정 리뷰 → 디스플레이 미표시 + 벌집지기에게만 전달

---

### 3.2 기술 구현 리스트

#### Backend — Agent Layer

| # | 파일 | 클래스/함수 | 구현 내용 |
|---|------|-----------|----------|
| 1 | `agents/context.py` | `ContextAgent` | `get_context()` — datetime 계산 + 날씨 API/fallback |
| 2 | `agents/customer.py` | `CustomerAgent.classify()` | 의도 7종: menu/recommend/order/complaint/review/farewell/general |
| 3 | `agents/customer.py` | `CustomerAgent.recommend()` | 컨텍스트(계절+기온+시간) → 메뉴 추천 |
| 4 | `agents/customer.py` | `CustomerAgent.parse_order()` | 주문 텍스트 → items JSON 파싱 |
| 5 | `agents/customer.py` | `CustomerAgent.analyze_sentiment()` | 리뷰 텍스트 → positive/negative + 키워드 |
| 6 | `agents/manager.py` | `ManagerAgent.classify_complaint()` | 고객 발화 → 불만 유형 (환경_온도/조명/소음 등) |
| 7 | `agents/manager.py` | `ManagerAgent.classify_manager()` | 벌집지기 발화 → approve/modify/reject/status/command |
| 8 | `agents/manager.py` | `ManagerAgent.suggest_action()` | 불만 유형 → 제안 액션 생성 |
| 9 | `agents/vision.py` | `VisionAgent.analyze_seats()` | 좌석 분석 (mock) + 날씨 연동 추천 |
| 10 | `agents/orchestrator.py` | `handle_customer_chat()` | 고객 채팅 → intent별 라우팅 + WS 브로드캐스트 |
| 11 | `agents/orchestrator.py` | `handle_manager_chat()` | 벌집지기 채팅 → 승인/거부/조회/명령 처리 |
| 12 | `agents/orchestrator.py` | `handle_order_confirmed()` | 주문 확정 → 커피제조 + 좌석분석 병렬 |

#### Backend — API Layer

| # | 엔드포인트 | 메서드 | 요청 | 응답 |
|---|-----------|--------|------|------|
| 1 | `/api/context` | GET | — | `{date, day_of_week, time_period, season, weather, temperature}` |
| 2 | `/api/menu` | GET | — | `{items: [{name, price, category, description, emoji}]}` |
| 3 | `/api/chat` | POST | `{text, session_id}` | `{type, intent, data, message}` |
| 4 | `/api/manager/chat` | POST | `{text}` | `{type, intent, data, message}` |
| 5 | `/api/orders` | POST | `{items: [...]}` | `{order_id, status, total_price}` |
| 6 | `/api/orders/{id}/confirm` | POST | — | `{status, message, seat_recommendation}` |
| 7 | `/api/manager/status` | GET | — | `{customers, orders, devices, reviews}` |
| 8 | `/api/display/feed` | GET | — | `{announcements, votes, stats, reviews}` |
| 9 | `/api/display/vote` | POST | `{announcement_id, option}` | `{votes}` |
| 10 | `/api/reviews` | GET | — | `{average, count, recent: [...]}` |

#### Backend — DB Models

| 모델 | 주요 필드 |
|------|----------|
| `ManagerAlert` | alert_type, customer_message, suggested_action, device_target, status(pending/approved/rejected), resolved_at |
| `CustomerSession` | session_id, started_at, ended_at, order_count, complaint_count, total_spent |
| `CustomerReview` | session_id, text, sentiment(positive/negative), rating, keywords(JSON) |
| `DashboardAnnouncement` | message, vote_options(JSON), votes(JSON), is_active |

#### Frontend — 4화면

| 화면 | JS 함수 | WebSocket 이벤트 수신 |
|------|--------|---------------------|
| **kiosk** | sendMessage, renderMenu, renderOrder, confirmOrder | order_complete, complaint_response, review_request |
| **display** | updateStats, renderAnnouncement, renderVote, renderReview | announcement, vote_update, review_positive, stats_update, context |
| **dashboard** | updateStatus, appendLog, renderAlert, renderReviewLog | 모든 이벤트 (상세) |
| **keeper** | sendManagerMessage, renderAlert | manager_alert, device_status, review_negative, session events |

---

### 3.3 코드 구조

```
storeos/
├── backend/
│   ├── manage.py
│   ├── requirements.txt
│   ├── .env.example
│   ├── config/
│   │   ├── settings.py          # CORS, InMemory channel
│   │   ├── urls.py
│   │   ├── asgi.py
│   │   └── routing.py           # WebSocket 라우팅 (customer/manager 채널 분리)
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── base.py              # BaseAgent (Ollama client)
│   │   ├── context.py           # ContextAgent (날씨/시간/계절)
│   │   ├── customer.py          # CustomerAgent (의도분류/추천/주문파싱/감성분석)
│   │   ├── manager.py           # ManagerAgent (벌집지기 의도/불만감지/제안)
│   │   ├── vision.py            # VisionAgent (좌석분석)
│   │   └── orchestrator.py      # MainOrchestrator (4채널 라우팅)
│   ├── api/
│   │   ├── menu.py              # 메뉴 데이터
│   │   └── routes.py            # 전체 API 엔드포인트
│   └── db_models/
│       ├── models.py            # 전체 모델
│       ├── consumers.py         # WebSocket consumer (채널 분리)
│       └── admin.py
│
└── frontend-proto/
    ├── shared.css               # 공유 디자인 시스템
    ├── kiosk.html               # 고객 채팅 키오스크
    ├── kiosk.js
    ├── display.html             # 매장 홍보 디스플레이
    ├── display.js
    ├── dashboard.html           # 벌집지기 상세 대시보드
    ├── dashboard.js
    ├── keeper.html              # 벌집지기 원격 채팅
    └── keeper.js
```

---

### 3.4 단계별 검증 계획

| 단계 | 검증 항목 | 방법 | 성공 기준 |
|------|----------|------|----------|
| **1. DB** | 마이그레이션 | `python manage.py migrate` | 에러 없음 |
| **2. 서버** | 기동 | `python manage.py runserver 8000` | ASGI/Daphne 정상 |
| **3. API** | /api/context | `curl` | 날짜/시간/날씨 JSON |
| **4. API** | /api/menu | `curl` | 메뉴 목록 JSON |
| **5. API** | /api/chat (menu) | `curl -d '{"text":"메뉴"}'` | intent=menu_inquiry |
| **6. API** | /api/chat (recommend) | `curl -d '{"text":"추천"}'` | 컨텍스트 반영된 추천 |
| **7. API** | /api/chat (order) | `curl -d '{"text":"아메리카노"}'` | intent=order, items 파싱 |
| **8. API** | /api/orders + confirm | `curl POST` 연속 | 주문 생성 → 확정 |
| **9. API** | /api/chat (complaint) | `curl -d '{"text":"너무 더워"}'` | intent=complaint, alert 생성 |
| **10. API** | /api/manager/chat | `curl -d '{"text":"25도로 해줘"}'` | approve_modified, temp=25 |
| **11. API** | /api/chat (review+) | `curl -d '{"text":"맛있어요"}'` | sentiment=positive |
| **12. API** | /api/chat (review-) | `curl -d '{"text":"연해요"}'` | sentiment=negative |
| **13. UI** | 키오스크 | 브라우저 | 채팅 + 메뉴카드 + 주문 |
| **14. UI** | 디스플레이 | 브라우저 | 공지 + 투표 + 리뷰 + 통계 |
| **15. UI** | 대시보드 | 브라우저 | 상세 로그 + 현황 |
| **16. UI** | 키퍼 | 브라우저 | 벌집지기 채팅 |
| **17. E2E** | 4탭 동시 시나리오 | 브라우저 녹화 | Phase 0~6 전체 통과 |

---

## 4. 검증 결과
- 본 문서는 설계 문서이므로 구현 후 검증 예정.

---

## 5. 향후 작업 계획
- 본 설계에 따라 Phase 1(Backend Foundation)부터 순차 구현 시작.
- 각 Phase 완료 시 단계별 검증을 실시하고 결과를 기록.
