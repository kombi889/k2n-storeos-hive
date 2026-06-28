import pytest
from pathlib import Path
from agents.rag_store import RAGStore

@pytest.fixture
def rag_store():
    # 임시 디렉토리를 사용하는 대신 실제 RAG_DOCS를 대상으로 할 수 있지만,
    # 단위 테스트의 정확성을 위해 테스트용 데이터 디렉토리를 주입할 수도 있음.
    # 여기서는 실제 설정된 문서들을 그대로 활용해 테스트.
    store = RAGStore()
    return store

def test_segmentation(rag_store):
    """문서 분할(Segmentation) 로직 검증"""
    rag_store.load_and_segment()
    
    # 4개의 파일(persona, cafe_info, coffee_beans, tech_specs)이 있으므로
    # 최소 4개 이상의 Chunk가 생성되어야 함.
    assert len(rag_store.chunks) >= 4
    assert len(rag_store.chunks) == len(rag_store.sources)
    
    # 빈 청크가 없는지 검증
    for chunk in rag_store.chunks:
        assert chunk.strip() != ""

def test_embedding_and_search(mocker, rag_store):
    """임베딩 및 Cosine Similarity Search 동작 검증 (Ollama 모킹)"""
    rag_store.chunks = [
        "강남구 자곡로에 위치한 카페입니다.",
        "에티오피아 원두는 산미가 특징입니다.",
        "오케스트레이터는 에이전트 간의 통신을 담당합니다."
    ]
    rag_store.sources = ["cafe_info.md", "coffee_beans.md", "tech_specs.md"]
    
    # 더미 임베딩 3개 (차원 수 3)
    dummy_embeddings = [
        [1.0, 0.0, 0.0],  # 카페 위치 관련 벡터
        [0.0, 1.0, 0.0],  # 원두 관련 벡터
        [0.0, 0.0, 1.0]   # 시스템/기술 관련 벡터
    ]
    rag_store.embeddings = dummy_embeddings
    
    # Mock search query embedding
    # 질문: "원두 특징이 뭐야?" -> 두 번째 벡터와 가장 유사해야 함
    mock_query_embed = [0.1, 0.9, 0.0]
    
    # `client.embeddings` 호출을 모킹
    mocker.patch.object(
        rag_store.client, 
        'embeddings', 
        return_value={'embedding': mock_query_embed}
    )
    
    results = rag_store.search("원두 특징이 뭐야?", top_k=1)
    
    assert len(results) == 1
    assert "에티오피아" in results[0]["chunk"]
    assert results[0]["source"] == "coffee_beans.md"
    assert results[0]["score"] > 0.8 # 유사도가 높게 나와야 함

def test_prompt_injection(mocker, rag_store):
    """검색 결과가 CustomerAgent의 프롬프트에 올바르게 주입되는지 검증"""
    from agents.customer import CustomerAgent
    agent = CustomerAgent()
    
    # RAGStore의 search 메서드 자체를 모킹해서 원하는 Chunk 리턴
    mocker.patch.object(
        agent.rag_store, 
        'search', 
        return_value=[
            {"score": 0.9, "chunk": "자곡로 129에 위치해 있습니다.", "source": "cafe_info.md"}
        ]
    )
    
    # generate 호출 시 모킹하여 프롬프트 내용 가로채기
    def mock_generate(model, system, prompt, options):
        # 검증: system prompt에 우리가 주입한 청크 텍스트와 출처가 포함되었는지 확인
        assert "Context 1 from cafe_info.md" in system
        assert "자곡로 129에 위치해 있습니다." in system
        return {"response": "mock response"}
        
    mocker.patch.object(agent.client, 'generate', side_effect=mock_generate)
    
    # 실행
    agent.generate_rag_response("카페가 어디에 있나요?")
