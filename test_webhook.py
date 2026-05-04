# test_webhook.py
from fastapi.testclient import TestClient
import hmac
import hashlib
import json
from src.main import app
from src.utils.config import settings

client = TestClient(app)

def create_signature(payload: bytes, secret: str) -> str:
    """Helper to generate valid GitHub signatures for testing."""
    expected = hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()
    return f"sha256={expected}"

def test_github_webhook():
    # 1. Create a fake GitHub Payload
    fake_payload = {
        "action": "opened",
        "pull_request": {
            "number": 2,
            "head": {"sha": "0ceeb914408470006c4574b85e7ce49a56e6c9c9"}
        },
        "repository": {
            "full_name": "github-user/MyTestRepo"
        }
    }
    
    payload_bytes = json.dumps(fake_payload).encode()
    
    # 2. Sign it using your local .env secret
    # (If GITHUB_WEBHOOK_SECRET is empty in .env, set a temporary one for this test)
    secret = settings.github_webhook_secret or "test_secret"
    signature = create_signature(payload_bytes, secret)
    
    # 3. Fire the request at your local FastAPI instance
    headers = {
        "X-Hub-Signature-256": signature,
        "X-GitHub-Event": "pull_request",
        "Content-Type": "application/json"
    }
    
    print("📡 Sending simulated webhook...")
    response = client.post("/webhook/github", content=payload_bytes, headers=headers)
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")

if __name__ == "__main__":
    test_github_webhook()