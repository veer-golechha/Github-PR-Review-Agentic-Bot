from fastapi import FastAPI, Request, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse
import hmac
import hashlib
import json
import logging

from .agents.pr_reviewer import PRReviewerAgent
from .utils.config import settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="PR Reviewer Agent")
pr_agent = PRReviewerAgent()

def verify_webhook_signature(payload: bytes, signature: str) -> bool:
    if not signature or not settings.github_webhook_secret:
        return False
    secret = settings.github_webhook_secret.encode()
    expected = hmac.new(secret, payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(f"sha256={expected}", signature)

async def process_review(repo_name: str, pr_number: int, commit_sha: str):
    logger.info(f"Processing review task for {repo_name}#{pr_number}")
    pr_agent.review_pr(repo_name, pr_number, commit_sha)

@app.post("/webhook/github")
async def github_webhook(request: Request, background_tasks: BackgroundTasks):
    try:
        payload = await request.body()
        signature = request.headers.get("X-Hub-Signature-256")
        
        if not verify_webhook_signature(payload, signature):
            raise HTTPException(status_code=403, detail="Invalid signature")
            
        data = json.loads(payload)
        event_type = request.headers.get("X-GitHub-Event")
        
        if event_type == "pull_request":
            action = data.get("action")
            
            if action in ["opened", "synchronize"]:
                # Safe JSON parsing
                pr_data = data.get("pull_request", {})
                repo_data = data.get("repository", {})
                
                repo_name = repo_data.get("full_name")
                pr_number = pr_data.get("number")
                commit_sha = pr_data.get("head", {}).get("sha")
                
                if repo_name and pr_number and commit_sha:
                    background_tasks.add_task(process_review, repo_name, pr_number, commit_sha)
                    return JSONResponse({"status": "success", "message": "Review queued"})
                    
        return JSONResponse({"status": "ignored", "message": "Event type or action not actionable"})
        
    except Exception as e:
        logger.error(f"Webhook error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("src.main:app", host=settings.api_host, port=settings.api_port, reload=True)