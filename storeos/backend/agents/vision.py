import os
import json
from .base import BaseAgent

class VisionAgent(BaseAgent):
    def __init__(self):
        system_prompt = (
            "You are the Vision Agent for K2N StoreOS.\n"
            "Analyze the provided image frame from the security camera and output the shop status.\n"
            "Return strictly a JSON object with this key structure:\n"
            "{\n"
            "  \"occupancy\": integer,\n"
            "  \"messy_detected\": boolean,\n"
            "  \"messy_details\": \"string describing what is dirty if messy_detected is true, else empty\",\n"
            "  \"security_alert\": boolean,\n"
            "  \"security_details\": \"string describing any theft or safety hazard, else empty\"\n"
            "}\n"
            "Do not return markdown formatting. Only return the raw JSON string."
        )
        super().__init__(name="VisionAgent", system_prompt=system_prompt)
        self.model = os.getenv('VLM_MODEL', 'qwen2.5-vl')

    def run(self, image_path: str, *args, **kwargs) -> dict:
        """
        Analyzes a local image using Ollama VLM.
        """
        if not os.path.exists(image_path):
            print(f"[VisionAgent] Image file not found: {image_path}. Returning mock data.")
            return self._mock_vision_analysis()

        try:
            # Call Ollama using the official generate API with images
            # Read image file as bytes
            with open(image_path, 'rb') as f:
                image_bytes = f.read()

            response = self.client.generate(
                model=self.model,
                system=self.system_prompt,
                prompt="Analyze this café security camera frame.",
                images=[image_bytes],
                options={"temperature": 0.0}
            )
            raw_output = response.get('response', '').strip()

            # Sanitize markdown block
            if raw_output.startswith("```"):
                lines = raw_output.split("\n")
                if lines[0].startswith("```"):
                    lines = lines[1:]
                if lines[-1].startswith("```"):
                    lines = lines[:-1]
                raw_output = "\n".join(lines).strip()

            return json.loads(raw_output)

        except Exception as e:
            print(f"[VisionAgent] VLM call failed ({e}). Returning mock data.")
            return self._mock_vision_analysis()

    def _mock_vision_analysis(self) -> dict:
        """
        Returns mock JSON analysis of a café camera frame.
        """
        # Alternate mock logs for simulation testing
        import random
        messy = random.choice([True, False])
        return {
            "occupancy": random.randint(1, 5),
            "messy_detected": messy,
            "messy_details": "Coffee spills detected on Table 2" if messy else "",
            "security_alert": False,
            "security_details": ""
        }
