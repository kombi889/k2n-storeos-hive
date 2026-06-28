import os
import json
from .base import BaseAgent

class CustomerAgent(BaseAgent):
    def __init__(self):
        system_prompt = (
            "You are the Customer Agent for K2N StoreOS Autonomous Café.\n"
            "Analyze the user's order text and extract the menu items, quantities, and estimated prices.\n"
            "Format the output strictly as a JSON object with this key structure:\n"
            "{\n"
            "  \"items\": [\n"
            "    {\"item_name\": \"string\", \"quantity\": integer, \"price\": float}\n"
            "  ]\n"
            "}\n"
            "Do not output markdown code blocks or any commentary. Only return the raw JSON string."
        )
        super().__init__(name="CustomerAgent", system_prompt=system_prompt)
        self.model = os.getenv('LLM_MODEL', 'qwen2.5-coder')

    def run(self, input_data: str, *args, **kwargs) -> dict:
        """
        Parses text order using Ollama LLM.
        """
        try:
            response = self.client.generate(
                model=self.model,
                system=self.system_prompt,
                prompt=input_data,
                options={"temperature": 0.0}
            )
            raw_output = response.get('response', '').strip()
            
            # Simple sanitization if the LLM returned markdown blocks
            if raw_output.startswith("```"):
                lines = raw_output.split("\n")
                if lines[0].startswith("```"):
                    lines = lines[1:]
                if lines[-1].startswith("```"):
                    lines = lines[:-1]
                raw_output = "\n".join(lines).strip()

            return json.loads(raw_output)
        except Exception as e:
            # Fallback to rule-based parsing if Ollama is offline or not installed
            print(f"[CustomerAgent] Ollama call failed ({e}). Running rule-based parser fallback.")
            return self._fallback_parser(input_data)

    def _fallback_parser(self, text: str) -> dict:
        """
        Rudimentary fallback parser parsing Korean/English texts for testing when Ollama is offline.
        """
        text = text.lower()
        items = []
        
        # Simple match mapping
        menu_prices = {
            "americano": 3000.0,
            "아메리카노": 3000.0,
            "latte": 4000.0,
            "라떼": 4000.0,
            "espresso": 2500.0,
            "에스프레소": 2500.0
        }

        for menu, price in menu_prices.items():
            if menu in text:
                # Determine quantity (basic check for numbers or korean words)
                quantity = 1
                if "두 잔" in text or "2잔" in text or "2개" in text or "두개" in text:
                    quantity = 2
                elif "세 잔" in text or "3잔" in text or "3개" in text or "세개" in text:
                    quantity = 3

                items.append({
                    "item_name": menu.capitalize() if menu.isascii() else menu,
                    "quantity": quantity,
                    "price": price
                })

        # Default fallback item if no keywords matched
        if not items:
            items.append({
                "item_name": "Americano",
                "quantity": 1,
                "price": 3000.0
            })

        return {"items": items}
