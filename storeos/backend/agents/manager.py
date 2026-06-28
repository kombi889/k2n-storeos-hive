import os
import json
from .base import BaseAgent


class ManagerAgent(BaseAgent):
    """
    🐝📋 일벌 매니저 — 벌집지기 의도 분류, 고객 불만 감지 및 제안 생성을 수행합니다.
    """

    def __init__(self):
        system_prompt = (
            "You are the Manager Agent for K2N StoreOS.\n"
            "Classify the store manager's intent and respond accordingly.\n"
            "Return strictly a JSON object."
        )
        super().__init__(name="ManagerAgent", system_prompt=system_prompt)
        self.model = os.getenv('LLM_MODEL', 'qwen2.5-coder')

    def run(self, input_data: str, *args, **kwargs) -> dict:
        return self.classify_manager(input_data)

    # ─── Manager Intent Classification ───────────────────────────

    def classify_manager(self, text: str, pending_alert: dict = None) -> dict:
        """벌집지기 발화 의도를 분류합니다."""
        try:
            prompt = (
                f"Classify the store manager's intent: \"{text}\"\n"
                "Possible intents: approve, approve_modified, reject, status_inquiry, "
                "sales_inquiry, direct_command, general\n"
                "For approve_modified, extract the modified value.\n"
                "For direct_command, extract device and action.\n"
                "Return JSON."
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
            return json.loads(raw)
        except Exception as e:
            print(f"[ManagerAgent] LLM failed ({e}). Using fallback.")
            return self._fallback_classify_manager(text, pending_alert)

    def _fallback_classify_manager(self, text: str, pending_alert: dict = None) -> dict:
        """키워드 기반 벌집지기 의도 분류"""
        t = text.lower().strip()

        # Approve
        if any(k in t for k in ["승인", "좋아", "ok", "ㅇㅋ", "그래", "해줘", "알겠"]):
            # Check if modified value is specified
            import re
            temp_match = re.search(r'(\d+)\s*도', t)
            vol_match = re.search(r'(\d+)\s*%', t)
            bright_match = re.search(r'(\d+)\s*%', t)

            if temp_match:
                return {
                    "intent": "approve_modified",
                    "modified_value": {"target_temp": int(temp_match.group(1))},
                }
            if vol_match and any(k in t for k in ["볼륨", "소리", "음악"]):
                return {
                    "intent": "approve_modified",
                    "modified_value": {"volume": int(vol_match.group(1))},
                }
            return {"intent": "approve"}

        # Reject
        if any(k in t for k in ["거부", "안 돼", "안돼", "냅둬", "하지마", "취소", "아니"]):
            return {"intent": "reject"}

        # Status inquiry
        if any(k in t for k in ["현황", "상태", "상황", "알려", "어때", "몇 명", "몇명"]):
            return {"intent": "status_inquiry"}

        # Sales inquiry
        if any(k in t for k in ["매출", "수입", "얼마"]):
            return {"intent": "sales_inquiry"}

        # Direct command — temperature
        import re
        temp_match = re.search(r'(\d+)\s*도', t)
        if temp_match and any(k in t for k in ["에어컨", "온도", "냉방", "난방"]):
            return {
                "intent": "direct_command",
                "device": "aircon",
                "action": "set_temperature",
                "value": {"target_temp": int(temp_match.group(1))},
            }

        # Direct command — lighting
        if any(k in t for k in ["조명", "불", "밝"]):
            bright_match = re.search(r'(\d+)\s*%', t)
            brightness = int(bright_match.group(1)) if bright_match else 80
            return {
                "intent": "direct_command",
                "device": "lighting",
                "action": "set_brightness",
                "value": {"brightness": brightness},
            }

        # Direct command — music
        if any(k in t for k in ["음악", "볼륨", "소리"]):
            vol_match = re.search(r'(\d+)\s*%', t)
            if any(k in t for k in ["높", "올", "키워", "크게"]):
                volume = int(vol_match.group(1)) if vol_match else 70
            elif any(k in t for k in ["낮", "줄", "내려", "작게"]):
                volume = int(vol_match.group(1)) if vol_match else 30
            else:
                volume = int(vol_match.group(1)) if vol_match else 50
            return {
                "intent": "direct_command",
                "device": "speaker",
                "action": "set_volume",
                "value": {"volume": volume},
            }

        return {"intent": "general"}

    # ─── Complaint Detection & Suggestion ────────────────────────

    def detect_complaint(self, complaint_type: str, context: dict = None) -> dict:
        """불만 유형에 따른 제안 액션을 생성합니다."""
        current_temp = context.get("temperature", 25) if context else 25

        suggestions = {
            "환경_온도": {
                "cool": {
                    "device": "aircon",
                    "current": f"실내 {current_temp + 2}°C",
                    "suggested_action": f"에어컨을 {current_temp - 2}°C로 조절",
                    "suggested_value": {"target_temp": current_temp - 2},
                },
                "warm": {
                    "device": "aircon",
                    "current": f"실내 {current_temp - 2}°C",
                    "suggested_action": f"에어컨을 {current_temp + 2}°C로 조절",
                    "suggested_value": {"target_temp": current_temp + 2},
                },
            },
            "환경_조명": {
                "brighter": {
                    "device": "lighting",
                    "current": "현재 밝기 50%",
                    "suggested_action": "조명 밝기를 80%로 조절",
                    "suggested_value": {"brightness": 80},
                },
                "dimmer": {
                    "device": "lighting",
                    "current": "현재 밝기 70%",
                    "suggested_action": "조명 밝기를 40%로 조절",
                    "suggested_value": {"brightness": 40},
                },
            },
            "환경_소음": {
                "quieter": {
                    "device": "speaker",
                    "current": "현재 볼륨 70%",
                    "suggested_action": "배경 음악 볼륨을 40%로 조절",
                    "suggested_value": {"volume": 40},
                },
            },
        }

        return suggestions.get(complaint_type, {})
