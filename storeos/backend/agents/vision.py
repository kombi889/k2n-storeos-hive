import os
import json
import random
from .base import BaseAgent
from api.menu import STORE_INFO


class VisionAgent(BaseAgent):
    """
    🐝👁 일벌 아이 — VLM으로 매장 이미지를 분석하고 좌석을 추천합니다.
    """

    def __init__(self):
        system_prompt = (
            "You are the Vision Agent for K2N StoreOS.\n"
            "Analyze the provided image frame from the security camera and output the shop status.\n"
            "Return strictly a JSON object."
        )
        super().__init__(name="VisionAgent", system_prompt=system_prompt)
        self.model = os.getenv('VLM_MODEL', 'qwen2.5-vl')

    def run(self, image_path: str = None, *args, **kwargs) -> dict:
        """매장 이미지 분석 (VLM 또는 mock)"""
        if image_path and os.path.exists(image_path):
            try:
                with open(image_path, 'rb') as f:
                    image_bytes = f.read()
                response = self.client.generate(
                    model=self.model, system=self.system_prompt,
                    prompt="Analyze this café security camera frame.",
                    images=[image_bytes], options={"temperature": 0.0}
                )
                self.track_usage(response)
                raw = response.get('response', '').strip()
                if raw.startswith("```"):
                    lines = raw.split("\n")
                    lines = lines[1:] if lines[0].startswith("```") else lines
                    lines = lines[:-1] if lines[-1].startswith("```") else lines
                    raw = "\n".join(lines).strip()
                return json.loads(raw)
            except Exception as e:
                print(f"[VisionAgent] VLM failed ({e}). Using mock.")

        return self._mock_vision_analysis()

    def analyze_seats(self, context: dict = None) -> dict:
        """좌석 분석 — 점유 상태와 추천 좌석을 반환합니다."""
        seats = STORE_INFO["seats"]

        # 실제로는 VLM이 카메라 이미지를 분석하지만, 프로토타입에서는 mock
        # 몇 개의 자리를 임의로 '사용 중'으로 설정
        all_seat_ids = list(seats.keys())
        occupied_count = random.randint(2, 4)
        occupied_seats = random.sample(all_seat_ids, min(occupied_count, len(all_seat_ids)))
        available_seats = [s for s in all_seat_ids if s not in occupied_seats]

        # 날씨 기반 추천 로직
        weather = context.get("weather", "맑음") if context else "맑음"
        weather_icon = context.get("weather_icon", "☀️") if context else "☀️"

        recommended_seat = None
        recommendation_reason = ""

        for seat_id in available_seats:
            info = seats[seat_id]
            if "맑" in weather or "☀" in weather_icon:
                # 맑은 날 → 창가 우선
                if "창가" in info["features"]:
                    recommended_seat = seat_id
                    recommendation_reason = f"햇살 좋은 {seat_id} 창가 자리를 추천합니다! {weather_icon}"
                    break
            elif "비" in weather or "🌧" in weather_icon:
                # 비 오는 날 → 안쪽 아늑한 자리
                if "안쪽" in info["features"] or "조용" in info["features"]:
                    recommended_seat = seat_id
                    recommendation_reason = f"비 오는 날엔 {seat_id} 아늑한 자리가 좋아요! ☔"
                    break

        # 콘센트 자리 요청 시 별도 처리
        outlet_seats = [s for s in available_seats if seats[s]["has_outlet"]]

        if not recommended_seat and available_seats:
            recommended_seat = available_seats[0]
            recommendation_reason = f"{recommended_seat} 자리가 비어 있어요!"

        return {
            "occupancy": occupied_count,
            "total_seats": len(all_seat_ids),
            "available_seats": available_seats,
            "occupied_seats": occupied_seats,
            "recommended_seat": recommended_seat,
            "recommendation_reason": recommendation_reason,
            "outlet_seats": outlet_seats,
        }

    def find_outlet_seat(self, context: dict = None) -> dict:
        """콘센트 있는 빈 좌석을 찾습니다."""
        analysis = self.analyze_seats(context)
        outlet_available = [s for s in analysis["outlet_seats"] if s in analysis["available_seats"]]

        if outlet_available:
            seat_id = outlet_available[0]
            info = STORE_INFO["seats"][seat_id]
            features = ", ".join(info["features"])
            return {
                "found": True,
                "seat_id": seat_id,
                "message": f"🔌 {seat_id} {info['type']} 자리에 콘센트가 있고 지금 비어있어요! ({features})",
            }
        return {
            "found": False,
            "message": "현재 콘센트가 있는 자리가 모두 사용 중이에요. 잠시 후 다시 확인해드릴게요!",
        }

    def _mock_vision_analysis(self) -> dict:
        """Mock 카메라 분석 데이터"""
        messy = random.choice([True, False])
        return {
            "occupancy": random.randint(1, 5),
            "messy_detected": messy,
            "messy_details": "Coffee spills detected on Table 2" if messy else "",
            "security_alert": False,
            "security_details": "",
        }
