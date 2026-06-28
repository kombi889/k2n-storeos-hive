import os
import json
from pathlib import Path
from .base import BaseAgent
from .rag_store import RAGStore
from api.menu import MENU_ITEMS, RECOMMENDATION_RULES, STORE_INFO


class CustomerAgent(BaseAgent):
    """
    🐝☕ 일벌 바리스타 — 고객 의도 분류, 메뉴 추천, 주문 파싱, 리뷰 감성분석을 수행합니다.
    """

    def __init__(self):
        system_prompt = (
            "You are the Customer Agent for K2N StoreOS Autonomous Café.\n"
            "Classify customer intent and respond accordingly.\n"
            "Return strictly a JSON object."
        )
        super().__init__(name="CustomerAgent", system_prompt=system_prompt)
        self.model = os.getenv('LLM_MODEL', 'qwen2.5-coder:3b')
        
        # Initialize RAG Store
        self.rag_store = RAGStore(embed_model=self.model)
        self.rag_store.load_and_segment()
        self.rag_store.build_embeddings()

    def run(self, input_data: str, *args, **kwargs) -> dict:
        """Backward compatible — delegates to classify"""
        return self.classify(input_data)

    def generate_rag_response(self, text: str) -> str:
        """
        RAG 문서를 컨텍스트로 활용하여 사용자의 일상 대화, 욕설, 범위 외 질문 등에 동적으로 응답합니다.
        """
        # 1. Search relevant chunks
        results = self.rag_store.search(text, top_k=2)
        
        context_str = ""
        for i, res in enumerate(results):
            context_str += f"[Context {i+1} from {res['source']}]\n{res['chunk']}\n\n"
            
        system_prompt = (
            "You are the 'Hive AI Assistant' for a smart cafe.\n"
            "Below is the retrieved context about the cafe and your persona rules. "
            "You MUST strictly follow these guidelines when answering.\n\n"
            f"--- RELEVANT CONTEXT ---\n{context_str}\n"
            "Answer the user's message naturally in Korean based on the context.\n"
            "CRITICAL: You MUST ALWAYS end your response with the '🐝' emoji."
        )
        
        try:
            response = self.client.generate(
                model=self.model,
                system=system_prompt,
                prompt=text,
                options={"temperature": 0.5}
            )
            self.track_usage(response)
            
            raw = response.get('response', '').strip()
            # 3B 모델 특성상 지시사항을 무시하고 이모지를 빼먹는 경우가 많으므로 강제로 추가
            if not raw.endswith("🐝"):
                raw += " 🐝"
                
            return raw
        except Exception as e:
            print(f"[CustomerAgent] RAG generation failed: {e}")
            # Fallback guardrail
            if any(k in text for k in ["바보", "멍청", "씨발", "개새", "미친", "죽어", "꺼져"]):
                return "해당 언어는 이해하기 어렵거나 답변드리기 부적절합니다. 다른 도움이 필요하시면 말씀해 주세요. 🐝"
            return "말씀을 잘 이해하지 못했어요. 맛있는 커피 한 잔 어떠세요? 🐝"

    # ─── Intent Classification ───────────────────────────────────

    def classify(self, text: str, context: dict = None) -> dict:
        """고객 발화의 의도를 분류합니다."""
        try:
            prompt = (
                f"Classify the customer's intent from this message: \"{text}\"\n"
                "Possible intents: menu_inquiry, recommendation, order, complaint, review, farewell, info_request, general\n"
                "For 'complaint', also classify the complaint_type: 환경_온도, 환경_조명, 환경_소음, 서비스_지연, 환경_청결\n"
                "For 'order', extract items with name, quantity, and price.\n"
                "For 'review', analyze sentiment (positive/negative/neutral) and extract keywords.\n"
                "For 'info_request', classify info_type: wifi, seat_facility, restroom, parking, general\n"
                "Return JSON: {\"intent\": \"...\", ...additional fields}"
            )
            response = self.client.generate(
                model=self.model, system=self.system_prompt,
                prompt=prompt, options={"temperature": 0.0}
            )
            self.track_usage(response)
            raw = response.get('response', '').strip()
            if raw.startswith("```"):
                lines = raw.split("\n")
                lines = lines[1:] if lines[0].startswith("```") else lines
                lines = lines[:-1] if lines[-1].startswith("```") else lines
                raw = "\n".join(lines).strip()
            parsed = json.loads(raw)
            
            # SLM 출력 보정 (필수 키가 누락된 경우 Fallback 호출)
            if parsed.get("intent") == "order" and "items" not in parsed:
                return self._fallback_parse_order(text)
            if parsed.get("intent") == "info_request" and "info_type" not in parsed:
                # "충전 꽂을 곳 있어?"와 같이 info_type이 누락되면 Fallback 사용
                return self._fallback_classify(text)
                
            return parsed
        except Exception as e:
            print(f"[CustomerAgent] LLM failed ({e}). Using fallback classifier.")
            return self._fallback_classify(text)

    def _fallback_classify(self, text: str) -> dict:
        """키워드 기반 의도 분류 (Ollama 오프라인 시)"""
        t = text.lower().strip()

        # Farewell
        if any(k in t for k in ["고마워", "감사", "잘 마셨", "다음에", "안녕", "바이", "bye"]):
            return {"intent": "farewell"}

        # Menu inquiry
        if any(k in t for k in ["메뉴", "뭐 있", "뭐가 있", "어떤", "종류", "리스트", "목록"]):
            return {"intent": "menu_inquiry"}

        # Recommendation
        if any(k in t for k in ["추천", "뭐가 좋", "뭘 마실", "오늘 같은", "어울리", "좋을까"]):
            return {"intent": "recommendation"}

        # Order
        if any(k in t for k in ["아메리카노", "아아", "뜨아", "라떼", "에스프레소", "바닐라", "카푸치노"]):
            return self._fallback_parse_order(text)

        # Complaint — temperature
        if any(k in t for k in ["더워", "덥", "에어컨", "시원", "열대", "온도", "땀"]):
            return {"intent": "complaint", "complaint_type": "환경_온도", "direction": "cool"}
        if any(k in t for k in ["추워", "춥", "난방", "따뜻", "히터"]):
            return {"intent": "complaint", "complaint_type": "환경_온도", "direction": "warm"}

        # Complaint — lighting
        if any(k in t for k in ["어두", "밝", "조명", "불"]):
            direction = "brighter" if any(k in t for k in ["어두", "밝게"]) else "dimmer"
            return {"intent": "complaint", "complaint_type": "환경_조명", "direction": direction}

        # Complaint — noise
        if any(k in t for k in ["시끄러", "소리", "음악", "조용", "볼륨"]):
            return {"intent": "complaint", "complaint_type": "환경_소음", "direction": "quieter"}

        # Review — positive
        if any(k in t for k in ["맛있", "좋아", "최고", "훌륭", "굿", "good", "진하", "perfect", "대박"]):
            keywords = [k for k in ["맛있", "좋아", "최고", "진하", "훌륭"] if k in t]
            return {"intent": "review", "sentiment": "positive", "rating": 5, "keywords": keywords}

        # Review — negative
        if any(k in t for k in ["연하", "쓰", "별로", "맛없", "실망", "아쉬", "싱거"]):
            keywords = [k for k in ["연하", "별로", "맛없", "실망", "아쉬"] if k in t]
            return {"intent": "review", "sentiment": "negative", "rating": 2, "keywords": keywords}

        # Info request — wifi
        if any(k in t for k in ["와이파이", "wifi", "비밀번호", "비번", "인터넷"]):
            return {"intent": "info_request", "info_type": "wifi"}

        # Info request — seat/outlet
        if any(k in t for k in ["콘센트", "충전", "노트북", "자리", "좌석"]):
            return {"intent": "info_request", "info_type": "seat_facility"}

        # Info request — restroom
        if any(k in t for k in ["화장실", "toilet", "restroom"]):
            return {"intent": "info_request", "info_type": "restroom"}

        return {"intent": "general"}

    # ─── Order Parsing ───────────────────────────────────────────

    def parse_order(self, text: str) -> dict:
        """주문 텍스트에서 메뉴/수량/가격을 파싱합니다."""
        result = self._fallback_classify(text)
        if result.get("intent") == "order":
            return result
        return self._fallback_parse_order(text)

    def _fallback_parse_order(self, text: str) -> dict:
        t = text.lower()
        items = []
        menu_map = {
            "아메리카노": {"name": "아메리카노", "price": 3000},
            "americano": {"name": "아메리카노", "price": 3000},
            "아아": {"name": "아메리카노", "price": 3000},
            "뜨아": {"name": "아메리카노", "price": 3000},
            "라떼": {"name": "카페라떼", "price": 4000},
            "카페라떼": {"name": "카페라떼", "price": 4000},
            "latte": {"name": "카페라떼", "price": 4000},
            "에스프레소": {"name": "에스프레소", "price": 2500},
            "espresso": {"name": "에스프레소", "price": 2500},
            "바닐라": {"name": "바닐라라떼", "price": 4500},
            "바닐라라떼": {"name": "바닐라라떼", "price": 4500},
            "카푸치노": {"name": "카푸치노", "price": 4000},
        }

        # Quantity detection
        quantity = 1
        if any(k in t for k in ["두 잔", "두잔", "2잔", "2개", "두개", "두 개"]):
            quantity = 2
        elif any(k in t for k in ["세 잔", "세잔", "3잔", "3개", "세개", "세 개"]):
            quantity = 3

        for keyword, info in menu_map.items():
            if keyword in t:
                items.append({
                    "item_name": info["name"],
                    "quantity": quantity,
                    "price": info["price"],
                })
                break  # 한 번에 하나의 메뉴만 (프로토타입)

        if not items:
            items.append({"item_name": "아메리카노", "quantity": 1, "price": 3000})

        return {"intent": "order", "items": items}

    # ─── Recommendation ──────────────────────────────────────────

    def recommend(self, text: str, context: dict) -> dict:
        """컨텍스트 기반 메뉴 추천"""
        season = context.get("season", "여름")
        temp_range = context.get("temp_range", "mid")
        time_period = context.get("time_period", "아침")

        # Match recommendation rule
        key = f"{season}_{temp_range}_{time_period}"
        rule = RECOMMENDATION_RULES.get(key)

        if not rule:
            # Fallback: find closest match
            for k, v in RECOMMENDATION_RULES.items():
                if season in k:
                    rule = v
                    break

        if not rule:
            rule = {"ids": [1], "temp": "ICE", "reason": "아메리카노는 언제나 좋은 선택이에요!"}

        # Build recommended items
        recommended = []
        for item in MENU_ITEMS:
            if item["id"] in rule["ids"]:
                rec_item = item.copy()
                rec_item["recommended_temp"] = rule["temp"]
                recommended.append(rec_item)

        return {
            "recommended_items": recommended,
            "reason": rule["reason"],
            "context_summary": context.get("summary", ""),
        }

    # ─── Sentiment Analysis ──────────────────────────────────────

    def analyze_sentiment(self, text: str) -> dict:
        """리뷰 텍스트의 감성을 분석합니다."""
        result = self._fallback_classify(text)
        if result.get("intent") == "review":
            return {
                "sentiment": result.get("sentiment", "neutral"),
                "rating": result.get("rating", 3),
                "keywords": result.get("keywords", []),
            }
        return {"sentiment": "neutral", "rating": 3, "keywords": []}

    # ─── Info Response ───────────────────────────────────────────

    def get_info_response(self, info_type: str) -> dict:
        """매장 정보 요청에 대한 응답을 생성합니다."""
        if info_type == "wifi":
            ssid = STORE_INFO["wifi_ssid"]
            pw = STORE_INFO["wifi_password"]
            return {
                "message": f"📶 와이파이: {ssid}\n비밀번호: {pw} 🐝",
                "type": "info",
            }
        elif info_type == "restroom":
            return {
                "message": f"🚻 {STORE_INFO['restroom']}",
                "type": "info",
            }
        elif info_type == "parking":
            return {
                "message": f"🅿️ {STORE_INFO['parking']}",
                "type": "info",
            }
        return {"message": "안내가 필요하시면 말씀해 주세요! 🐝", "type": "info"}
