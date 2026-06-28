import os
import ollama
from abc import ABC, abstractmethod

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
