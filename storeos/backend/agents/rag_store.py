import os
import math
import ollama
from pathlib import Path

class RAGStore:
    """
    Pure Python 기반 초경량 인메모리 벡터 스토어
    """
    def __init__(self, data_dir: str = None, embed_model: str = "qwen2.5-coder:3b"):
        self.chunks = []      # 원본 텍스트 조각
        self.embeddings = []  # 임베딩 벡터 리스트
        self.sources = []     # 출처 파일명
        self.embed_model = embed_model
        
        if data_dir is None:
            self.data_dir = Path(__file__).resolve().parent.parent / 'data' / 'rag_docs'
        else:
            self.data_dir = Path(data_dir)
            
        # Ollama 클라이언트 설정 (테스트 시 모킹될 수 있음)
        ollama_host = os.getenv('OLLAMA_HOST', 'http://127.0.0.1:11434')
        self.client = ollama.Client(host=ollama_host)
        
    def load_and_segment(self):
        """
        문서를 읽고 빈 줄이나 헤더 기준으로 Chunking 수행
        """
        self.chunks.clear()
        self.embeddings.clear()
        self.sources.clear()
        
        if not self.data_dir.exists():
            return
            
        for file_path in self.data_dir.glob('*.md'):
            text = file_path.read_text(encoding='utf-8')
            # 가장 단순한 형태의 분할: 더블 엔터 단위 (문단/섹션)
            raw_chunks = text.split('\n\n')
            
            for chunk in raw_chunks:
                chunk = chunk.strip()
                if not chunk:
                    continue
                # 페르소나 가이드라인처럼 필수불가결한 내용은 별도의 태그를 붙일 수도 있으나,
                # 기본적으로 모든 청크를 임베딩 대상에 포함시킴.
                self.chunks.append(chunk)
                self.sources.append(file_path.name)
                
    def build_embeddings(self):
        """
        추출된 모든 청크에 대해 Ollama 임베딩 생성 (오프라인 시나리오는 여기서 예외 발생)
        """
        for chunk in self.chunks:
            try:
                res = self.client.embeddings(model=self.embed_model, prompt=chunk)
                vec = res.get('embedding', [])
                self.embeddings.append(vec)
            except Exception as e:
                # LLM 오프라인 또는 모델 미존재 시 빈 벡터 할당 (테스트 환경 등)
                print(f"[RAGStore] Failed to embed chunk from Ollama: {e}")
                self.embeddings.append([])

    @staticmethod
    def cosine_similarity(v1: list, v2: list) -> float:
        if not v1 or not v2 or len(v1) != len(v2):
            return 0.0
            
        dot = sum(a * b for a, b in zip(v1, v2))
        mag1 = math.sqrt(sum(a * a for a in v1))
        mag2 = math.sqrt(sum(b * b for b in v2))
        
        if mag1 * mag2 == 0:
            return 0.0
        return dot / (mag1 * mag2)

    def search(self, query: str, top_k: int = 3) -> list:
        """
        질의어에 대한 임베딩을 생성한 후, 코사인 유사도가 가장 높은 상위 k개의 청크 반환
        """
        if not self.chunks or not any(self.embeddings):
            # 벡터가 전혀 없으면 빈 리스트 반환 (또는 폴백용으로 그냥 전체를 주입할 수도 있음)
            return []
            
        try:
            res = self.client.embeddings(model=self.embed_model, prompt=query)
            q_vec = res.get('embedding', [])
        except Exception:
            q_vec = []
            
        scores = []
        if q_vec and any(self.embeddings):
            # 1. Cosine Similarity (If embeddings work)
            for i, vec in enumerate(self.embeddings):
                if not vec: continue
                sim = self.cosine_similarity(q_vec, vec)
                scores.append((sim, i))
                
            # 유사도 내림차순 정렬
            scores.sort(key=lambda x: x[0], reverse=True)
            
            results = []
            for sim, idx in scores[:top_k]:
                if sim > 0: # 유사도가 0보다 큰 경우에만 (전혀 관련 없는 경우 제외)
                    results.append({
                        "score": sim,
                        "chunk": self.chunks[idx],
                        "source": self.sources[idx]
                    })
            return results
        else:
            # 2. Fallback: 임베딩 실패 시 문서 크기가 작으므로 모든 청크를 통째로 주입
            results = []
            for i, chunk in enumerate(self.chunks):
                results.append({
                    "score": 1.0,
                    "chunk": chunk,
                    "source": self.sources[i]
                })
            return results
