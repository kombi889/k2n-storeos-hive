import pytest
from agents.orchestrator import MainOrchestrator
from db_models.models import CustomerSession, ManagerAlert, Order, DeviceState

@pytest.fixture
def orchestrator():
    # Django Channels requires an async context for actual websockets,
    # but our synchronous tests might fail at async_to_sync.
    # To bypass this for unit testing, we can mock the broadcast method.
    orch = MainOrchestrator()
    orch.broadcast = lambda type_name, payload: None
    return orch

@pytest.mark.django_db
def test_workflow_complaint_to_manager(orchestrator):
    """
    고객이 불만을 제기했을 때 ManagerAlert가 DB에 정상 생성되고
    해당 내용이 세션에 기록되는지 검증합니다.
    """
    session_id = "test_complaint_session"
    
    # "여기 너무 더워" -> 온도 불만
    result = orchestrator.handle_customer_chat("여기 너무 덥네, 에어컨 좀 켜줘.", session_id)
    
    # 1. 반환 메시지 검증
    assert result["type"] == "text"
    assert "불편을 드려 죄송합니다" in result["message"]
    
    # 2. 세션 검증
    session = CustomerSession.objects.get(session_id=session_id)
    assert session.complaint_count == 1
    
    # 3. 매니저 알림(ManagerAlert) DB 생성 검증
    alert = ManagerAlert.objects.filter(customer_message__contains="덥").first()
    assert alert is not None
    assert alert.status == 'pending'
    # Fallback/LLM 분류에 따라 다를 수 있지만 환경_온도 여야 함
    assert "온도" in alert.alert_type or alert.alert_type == "환경_온도"

@pytest.mark.django_db
def test_workflow_order_confirmation(orchestrator):
    """
    고객 주문이 확정(Confirmed) 되었을 때 Order 상태가 변경되고,
    기기 상태(커피 머신)가 업데이트 되는지 검증합니다.
    """
    # 임의의 주문 생성
    order = Order.objects.create(total_price=3000.00, status='pending')
    
    # 결제(주문) 확정 처리 호출
    orchestrator.handle_order_confirmed(order.id)
    
    # 1. 주문 상태 검증
    order.refresh_from_db()
    assert order.status == 'confirmed'
    
    # 2. 기기 상태 검증 (커피 머신 상태가 ready 등으로 바뀌어야 함)
    device = DeviceState.objects.get(device_name='coffee_machine')
    # handle_order_confirmed 내에서 brewing -> ready 로 상태 변경됨
    assert device.status == 'ready'
