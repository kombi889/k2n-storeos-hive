import pytest
from django.test import Client
import json

@pytest.fixture
def api_client():
    return Client()

@pytest.mark.django_db
def test_api_customer_chat(api_client, mocker):
    """
    고객 키오스크 채팅 엔드포인트(/api/chat) 통신 검증
    """
    # Orchestrator 내부는 이미 Phase 3에서 검증했으므로,
    # API가 올바른 JSON 페이로드를 받고 정상 반환하는지만 확인
    payload = {
        "text": "아메리카노 2잔 줘",
        "session_id": "test_api_session"
    }
    
    # Broadcast (ChannelLayer)가 작동하지 않을 수 있으므로 모킹
    mocker.patch('agents.orchestrator.MainOrchestrator.broadcast', return_value=None)
    
    response = api_client.post(
        '/api/chat',
        data=json.dumps(payload),
        content_type='application/json'
    )
    
    assert response.status_code == 200
    data = response.json()
    
    # 주문 의도로 분류되어 preview 가 나와야 함
    assert data["type"] == "order_preview"
    assert "주문하실 메뉴" in data["message"]
    assert len(data.get("data", [])) > 0

@pytest.mark.django_db
def test_api_manager_chat(api_client, mocker):
    """
    벌집지기 채팅 엔드포인트(/api/manager/chat) 통신 검증
    """
    # Broadcast 모킹
    mocker.patch('agents.orchestrator.MainOrchestrator.broadcast', return_value=None)
    
    payload = {
        "text": "에어컨 온도 20도로 맞춰"
    }
    
    response = api_client.post(
        '/api/manager/chat',
        data=json.dumps(payload),
        content_type='application/json'
    )
    
    assert response.status_code == 200
    data = response.json()
    
    # direct_command 의도로 분류
    assert data["type"] == "text"
    assert "제어 명령을 실행" in data["message"]
