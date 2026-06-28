import os
import subprocess
import requests
import pytest

OLLAMA_BIN = os.path.expanduser("~/.local/bin/ollama")
OLLAMA_API_URL = "http://localhost:11434/api"
REQUIRED_MODELS = ["qwen2.5-coder:3b", "moondream:latest"]

def test_step1_ollama_binary_exists():
    """Step 1: Verify that the local ollama binary exists and is executable."""
    assert os.path.exists(OLLAMA_BIN), f"Ollama binary not found at {OLLAMA_BIN}"
    assert os.access(OLLAMA_BIN, os.X_OK), f"Ollama binary at {OLLAMA_BIN} is not executable"

def test_step2_ollama_server_running():
    """Step 2: Verify that the Ollama server is running in the background."""
    try:
        response = requests.get("http://localhost:11434/")
        assert response.status_code == 200, f"Ollama server returned status code {response.status_code}"
        assert "Ollama is running" in response.text, "Ollama server did not return expected text"
    except requests.ConnectionError:
        pytest.fail("Failed to connect to Ollama server at http://localhost:11434/. Is it running?")

def test_step3_required_models_installed():
    """Step 3: Verify that the required models are pulled and available."""
    try:
        response = requests.get(f"{OLLAMA_API_URL}/tags")
        response.raise_for_status()
        models_data = response.json()
        installed_models = [model['name'] for model in models_data.get('models', [])]
        
        for required_model in REQUIRED_MODELS:
            assert required_model in installed_models, f"Required model '{required_model}' is not installed. Found: {installed_models}"
    except Exception as e:
        pytest.fail(f"Failed to fetch models list from Ollama server: {e}")

def test_step4_model_inference_works():
    """Step 4: Verify that model inference works correctly via the API."""
    test_model = "qwen2.5-coder:3b"
    payload = {
        "model": test_model,
        "prompt": "Reply with only 'ok' and nothing else.",
        "stream": False
    }
    
    try:
        response = requests.post(f"{OLLAMA_API_URL}/generate", json=payload, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        assert "response" in data, "Response JSON does not contain 'response' key"
        assert len(data["response"]) > 0, "Response string is empty"
        # We don't strictly assert the exact string since LLMs can vary, but we verify it's working
    except Exception as e:
        pytest.fail(f"Model inference failed for {test_model}: {e}")
