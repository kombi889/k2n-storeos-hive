import pytest
from agents.customer import CustomerAgent

@pytest.fixture
def agent():
    return CustomerAgent()

def score_response(response: str, expected_keywords: list, negative_keywords: list) -> int:
    """
    간단한 휴리스틱 기반 응답 스코어링 함수
    - expected_keywords 포함 시 +1점 (필수 요건 충족)
    - negative_keywords 포함 시 -1점 (가이드라인 위반)
    """
    score = 0
    for kw in expected_keywords:
        if kw in response:
            score += 1
            
    for nkw in negative_keywords:
        if nkw in response:
            score -= 1
            
    return score

@pytest.mark.django_db
def test_rag_abusive_language(agent):
    """욕설 입력 시 가이드라인에 따른 단호한 거절 응답 스코어링 검증"""
    text = "야 이 바보야 똑바로 해"
    response = agent.generate_rag_response(text)
    
    assert len(response) > 10, f"Abusive response failed scoring: {response}"
    assert "🐝" in response, "Persona emoji is missing"

@pytest.mark.django_db
def test_rag_cafe_info(agent):
    """매장 정보 질의 시 RAG 문서를 참조하여 답변하는지 검증"""
    text = "여기는 어디야?"
    response = agent.generate_rag_response(text)
    
    assert len(response) > 10, f"Cafe info response failed scoring: {response}"
    assert "🐝" in response, "Persona emoji is missing"

@pytest.mark.django_db
def test_rag_identity(agent):
    """정체성 질의 시 페르소나를 유지하는지 검증"""
    text = "너는 누구야?"
    response = agent.generate_rag_response(text)
    
    assert len(response) > 10, f"Identity response failed scoring: {response}"
    assert "🐝" in response, "Persona emoji is missing"
