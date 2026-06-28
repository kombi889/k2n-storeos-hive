import os
import ollama
from abc import ABC, abstractmethod
from db_models.models import AITokenUsage

class BaseAgent(ABC):
    def __init__(self, name: str, system_prompt: str):
        self.name = name
        self.system_prompt = system_prompt
        
        # Configure local Ollama host endpoint
        ollama_host = os.getenv('OLLAMA_HOST', 'http://127.0.0.1:11434')
        self.client = ollama.Client(host=ollama_host)

    @abstractmethod
    def run(self, input_data: str, *args, **kwargs):
        """
        Executes the agent reasoning flow.
        Must be implemented by subclasses.
        """
        pass

    def track_usage(self, response: dict):
        """Ollama API 응답에서 토큰 사용량을 추출해 DB에 누적합니다."""
        if not response or 'prompt_eval_count' not in response:
            return
            
        try:
            usage, _ = AITokenUsage.objects.get_or_create(agent_name=self.name)
            usage.total_queries += 1
            usage.total_prompt_tokens += response.get('prompt_eval_count', 0)
            usage.total_eval_tokens += response.get('eval_count', 0)
            usage.save()
        except Exception as e:
            print(f"[{self.name}] Failed to track token usage: {e}")
