from typing import List, Dict, Any
import subprocess
from ninja import NinjaAPI, Schema
from django.shortcuts import get_object_or_404
from django.db.models import Sum
from db_models.models import Order, OrderItem, CustomerSession, DashboardAnnouncement, ManagerAlert, AITokenUsage
from agents.orchestrator import MainOrchestrator
from api.menu import MENU_ITEMS

api = NinjaAPI()
orchestrator = MainOrchestrator()

# ─── Schemas ───────────────────────────────────────────────

class ChatRequest(Schema):
    text: str
    session_id: str = "default-session"

class ManagerChatRequest(Schema):
    text: str

class OrderItemSchema(Schema):
    item_name: str
    quantity: int
    price: int

class OrderRequest(Schema):
    items: List[OrderItemSchema]
    session_id: str = "default-session"

class VoteRequest(Schema):
    announcement_id: int
    option: str

# ─── Endpoints ──────────────────────────────────────────────

@api.get("/context")
def get_context(request):
    """현재 날짜, 시간대, 날씨 등의 컨텍스트 반환"""
    return orchestrator.context_agent.get_context()

@api.get("/menu")
def get_menu(request):
    """메뉴 목록 반환"""
    return {"items": MENU_ITEMS}

@api.post("/chat")
def customer_chat(request, payload: ChatRequest):
    """고객(키오스크) 채팅 입력 처리"""
    response = orchestrator.handle_customer_chat(payload.text, payload.session_id)
    return response

@api.post("/manager/chat")
def manager_chat(request, payload: ManagerChatRequest):
    """벌집지기 채팅 입력 처리"""
    response = orchestrator.handle_manager_chat(payload.text)
    return response

@api.post("/orders")
def create_order(request, payload: OrderRequest):
    """결제 대기 주문 생성"""
    total = sum([item.quantity * item.price for item in payload.items])
    order = Order.objects.create(total_price=total, status='pending')
    
    for item in payload.items:
        OrderItem.objects.create(
            order=order,
            item_name=item.item_name,
            quantity=item.quantity,
            price=item.price
        )
    return {"order_id": order.id, "status": order.status, "total_price": total}

@api.post("/orders/{order_id}/confirm")
def confirm_order(request, order_id: int):
    """결제 완료 및 커피 머신/좌석 분석 태스크 트리거"""
    orchestrator.handle_order_confirmed(order_id)
    return {"status": "confirmed", "message": "결제가 완료되었습니다. 커피를 준비할게요 🐝"}

@api.get("/display/feed")
def get_display_feed(request):
    """매장 디스플레이용 최신 데이터 반환 (게이미피케이션, 공지, 통계)"""
    active_ann = DashboardAnnouncement.objects.filter(is_active=True).first()
    ann_data = None
    if active_ann:
        ann_data = {
            "id": active_ann.id,
            "message": active_ann.message,
            "options": active_ann.vote_options,
            "votes": active_ann.votes
        }

    return {
        "announcement": ann_data,
        "stats": {
            "total_orders": Order.objects.count(),
            # 임시 Mock 데이터 (게이미피케이션)
            "best_menu": "아이스 아메리카노",
            "rating": 4.5
        }
    }

@api.post("/display/vote")
def submit_vote(request, payload: VoteRequest):
    """디스플레이에 뜬 공지에 대한 고객 투표"""
    ann = get_object_or_404(DashboardAnnouncement, id=payload.announcement_id)
    votes = ann.votes or {}
    opt = payload.option
    votes[opt] = votes.get(opt, 0) + 1
    ann.votes = votes
    ann.save()
    
    # 투표 결과 브로드캐스트
    orchestrator.broadcast("vote_update", {"announcement_id": ann.id, "votes": votes})
    return {"status": "success", "votes": votes}

def get_gpu_status():
    try:
        result = subprocess.run(
            ['nvidia-smi', '--query-gpu=utilization.gpu,memory.used,memory.total', '--format=csv,noheader,nounits'],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
        )
        if result.returncode == 0 and result.stdout.strip():
            parts = result.stdout.strip().split('\n')[0].split(',')
            return {
                "utilization": int(parts[0].strip()),
                "memory_used": int(parts[1].strip()),
                "memory_total": int(parts[2].strip())
            }
    except Exception:
        pass
    return {"utilization": 0, "memory_used": 0, "memory_total": 8192}

@api.get("/manager/status")
def get_manager_status(request):
    """벌집지기 대시보드용 현황"""
    pending_alerts = ManagerAlert.objects.filter(status='pending').count()
    
    # LLM Token Usage
    token_stats = AITokenUsage.objects.aggregate(
        total_q=Sum('total_queries'),
        total_p=Sum('total_prompt_tokens'),
        total_e=Sum('total_eval_tokens')
    )
    ai_metrics = {
        "total_queries": token_stats['total_q'] or 0,
        "total_tokens": (token_stats['total_p'] or 0) + (token_stats['total_e'] or 0)
    }

    return {
        "active_sessions": CustomerSession.objects.filter(ended_at__isnull=True).count(),
        "today_orders": Order.objects.filter(status='confirmed').count(),
        "pending_alerts": pending_alerts,
        "gpu": get_gpu_status(),
        "ai": ai_metrics
    }
