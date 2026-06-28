import asyncio
import uuid
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.utils import timezone
from .context import ContextAgent
from .customer import CustomerAgent
from .manager import ManagerAgent
from .vision import VisionAgent
from db_models.models import SystemEventLog, EventType, ManagerAlert, CustomerSession, CustomerReview, DashboardAnnouncement, DeviceState, Order, OrderItem
from api.menu import STORE_INFO

class MainOrchestrator:
    """
    🐝 4화면간 상호작용과 에이전트 라우팅을 총괄하는 코어 시스템
    """
    def __init__(self):
        self.context_agent = ContextAgent()
        self.customer_agent = CustomerAgent()
        self.manager_agent = ManagerAgent()
        self.vision_agent = VisionAgent()
        self.channel_layer = get_channel_layer()
        self.group_name = 'store_events'

    def broadcast(self, type_name: str, payload: dict):
        """WebSocket 브로드캐스트 유틸리티"""
        data = {'type': type_name}
        data.update(payload)
        async_to_sync(self.channel_layer.group_send)(
            self.group_name,
            {
                'type': 'store_message',
                'sender': 'orchestrator',
                'data': data
            }
        )
        # Log all broadcasts to DB (for dashboard detailed view)
        event_type, _ = EventType.objects.get_or_create(code="WS_BROADCAST", defaults={"name": "WebSocket Broadcast"})
        SystemEventLog.objects.create(
            level='INFO',
            component='Orchestrator',
            event_type=event_type,
            message=f"Broadcast: {type_name}",
            payload={"type_name": type_name, "payload_data": payload}
        )

    # ─── 1. 고객 채팅 처리 ─────────────────────────────────────

    def handle_customer_chat(self, text: str, session_id: str) -> dict:
        """키오스크(여왕벌)로부터 들어온 텍스트 처리"""
        # 세션 가져오기 또는 생성
        session, _ = CustomerSession.objects.get_or_create(session_id=session_id)
        
        # 1. 의도 분류
        context = self.context_agent.get_context()
        intent_res = self.customer_agent.classify(text, context)
        intent = intent_res.get("intent", "general")

        self.broadcast("customer_activity", {"intent": intent, "session": session_id})

        # 2. 의도별 라우팅
        if intent == "menu_inquiry":
            return {"type": "menu", "message": "메뉴를 보여드릴게요! 🐝"}
            
        elif intent == "recommendation":
            rec = self.customer_agent.recommend(text, context)
            return {"type": "recommend", "data": rec, "message": f"{rec['reason']} 🐝"}

        elif intent == "order":
            order_data = self.customer_agent.parse_order(text)
            return {"type": "order_preview", "data": order_data.get("items", []), "message": "주문하실 메뉴가 맞나요?"}

        elif intent == "complaint":
            return self._handle_complaint(intent_res, text, session, context)

        elif intent == "review":
            return self._handle_review(intent_res, text, session)

        elif intent == "info_request":
            if intent_res.get("info_type") == "seat_facility":
                return self.vision_agent.find_outlet_seat(context)
            return self.customer_agent.get_info_response(intent_res.get("info_type"))

        elif intent == "farewell":
            session.ended_at = timezone.now()
            session.save()
            return {"type": "text", "message": "방문해 주셔서 감사합니다! 좋은 하루 되세요 🐝"}

        else:
            rag_reply = self.customer_agent.generate_rag_response(text)
            return {"type": "text", "message": rag_reply}

    def _handle_complaint(self, intent_res: dict, text: str, session, context: dict) -> dict:
        c_type = intent_res.get("complaint_type", "일반_불만")
        suggestion = self.manager_agent.detect_complaint(c_type, context)
        
        # 벌집지기 알림 생성
        alert = ManagerAlert.objects.create(
            alert_type=c_type,
            customer_message=text,
            suggested_action=suggestion.get("suggested_action", "확인 필요"),
            device_target=suggestion.get("device", ""),
            suggested_value=suggestion.get("suggested_value", {})
        )
        session.complaint_count += 1
        session.save()

        # 벌집지기에게 알림 전송
        self.broadcast("manager_alert", {
            "alert_id": alert.id,
            "type": c_type,
            "suggested_action": alert.suggested_action
        })
        return {"type": "text", "message": "불편을 드려 죄송합니다! 벌집지기에게 확인을 요청했어요. 잠시만 기다려주세요 🐝"}

    def _handle_review(self, intent_res: dict, text: str, session) -> dict:
        sentiment = intent_res.get("sentiment", "neutral")
        rating = intent_res.get("rating", 3)
        
        # 리뷰 저장
        CustomerReview.objects.create(
            session_id=session.session_id,
            text=text,
            sentiment=sentiment,
            rating=rating,
            keywords=intent_res.get("keywords", [])
        )
        session.review_count += 1
        session.save()

        if sentiment == "positive":
            # 디스플레이 공지 (익명)
            self.broadcast("display_review", {"rating": rating, "text": text})
            return {"type": "text", "message": "감사합니다! 🍯 벌 포인트 50점을 적립해 드렸어요! ⭐⭐⭐⭐⭐"}
        else:
            # 부정 리뷰는 벌집지기에게만 에스컬레이션
            self.broadcast("manager_alert", {
                "alert_id": "review",
                "type": "부정_리뷰",
                "suggested_action": "레시피 점검 또는 기기 확인 권장",
                "customer_message": text
            })
            return {"type": "text", "message": "소중한 의견 감사합니다! 벌집지기에게 전달하여 개선하도록 할게요. 🍯 포인트는 동일하게 적립됩니다!"}

    # ─── 2. 벌집지기 채팅 처리 ──────────────────────────────────

    def handle_manager_chat(self, text: str) -> dict:
        """벌집지기(관리자)로부터 들어온 명령/채팅 처리"""
        intent_res = self.manager_agent.classify_manager(text)
        intent = intent_res.get("intent", "general")

        if intent in ["approve", "approve_modified", "reject"]:
            return self._process_manager_approval(intent, intent_res)
        
        elif intent == "direct_command":
            device = intent_res.get("device")
            value = intent_res.get("value", {})
            self._execute_device_control(device, value)
            return {"type": "text", "message": f"{device} 제어 명령을 실행했습니다."}
            
        elif intent == "status_inquiry":
            context = self.context_agent.get_context()
            vis = self.vision_agent.analyze_seats(context)
            msg = f"현재 매장엔 {vis['occupancy']}명이 있고, 온도 {context['temperature']}°C 입니다."
            return {"type": "text", "message": msg}
            
        else:
            return {"type": "text", "message": "명령을 이해하지 못했습니다."}

    def _process_manager_approval(self, intent: str, res: dict) -> dict:
        # 가장 최근 대기 중인 Alert 가져오기
        alert = ManagerAlert.objects.filter(status='pending').first()
        if not alert:
            return {"type": "text", "message": "대기 중인 요청이 없습니다."}

        if intent == "reject":
            alert.status = 'rejected'
            alert.resolved_at = timezone.now()
            alert.save()
            return {"type": "text", "message": "고객 요청을 거부했습니다."}
            
        # Approve 처리
        alert.status = 'approved'
        val = res.get("modified_value") if intent == "approve_modified" else alert.suggested_value
        alert.final_value = val
        alert.resolved_at = timezone.now()
        alert.save()

        # 기기 제어
        self._execute_device_control(alert.device_target, val)

        # 디스플레이 공지 및 투표 생성
        msg = ""
        if alert.device_target == "aircon":
            msg = f"🌡 실내 온도를 {val.get('target_temp', 25)}°C로 조절합니다."
        elif alert.device_target == "lighting":
            msg = f"💡 매장 조명 밝기를 조절했습니다."
        elif alert.device_target == "speaker":
            msg = f"🔈 배경 음악 볼륨을 조절했습니다."

        ann = DashboardAnnouncement.objects.create(
            message=msg,
            vote_options=["😊 좋아요", "🤔 별로예요"]
        )
        self.broadcast("announcement", {"id": ann.id, "message": msg, "options": ann.vote_options})

        return {"type": "text", "message": f"승인 완료: {msg}"}

    def _execute_device_control(self, device_name: str, state_val: dict):
        if not device_name: return
        dev, _ = DeviceState.objects.get_or_create(device_name=device_name)
        if 'status' in state_val:
            dev.status = state_val['status']
        current = dev.telemetry if dev.telemetry else {}
        current.update(state_val)
        dev.telemetry = current
        dev.save()
        self.broadcast("device_update", {"device": device_name, "state": current})

    # ─── 3. 주문 확정 시 병렬 처리 (Phase 4) ────────────────────

    def handle_order_confirmed(self, order_id: int):
        """결제 완료 후 커피 머신 동작과 비전 좌석 추천을 백그라운드 처리"""
        try:
            order = Order.objects.get(id=order_id)
            order.status = 'confirmed'
            order.save()
            
            # 세션 매출 업데이트
            # (이 로직은 세션 ID를 파라미터로 받아야 정확하지만 프로토타입이므로 생략 가능)
            
            self.broadcast("order_confirmed", {"order_id": order_id})
            
            # 병렬 실행 모사 (Async 태스크로 처리하는 것이 이상적이나 프로토타입은 동기 호출)
            self._run_device_and_vision_tasks(order_id)
            
        except Order.DoesNotExist:
            pass

    def _run_device_and_vision_tasks(self, order_id: int):
        # 1. 커피 머신 제어
        dev, _ = DeviceState.objects.get_or_create(device_name='coffee_machine')
        dev.status = 'brewing'
        dev.telemetry = {'progress': 50}
        dev.save()
        self.broadcast("device_update", {"device": "coffee_machine", "state": {"status": "brewing", "progress": 50}})

        # 2. VLM 좌석 추천
        context = self.context_agent.get_context()
        vis_res = self.vision_agent.analyze_seats(context)
        rec_seat = vis_res.get("recommended_seat")
        rec_reason = vis_res.get("recommendation_reason")

        if rec_seat:
            self.broadcast("seat_recommend", {"seat": rec_seat, "reason": rec_reason})
        
        # 3. 완료
        dev.status = 'ready'
        dev.telemetry = {'progress': 100}
        dev.save()
        self.broadcast("device_update", {"device": "coffee_machine", "state": {"status": "ready", "progress": 100}})
        self.broadcast("order_complete", {"order_id": order_id})
