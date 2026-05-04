# test_agent.py
import logging
from src.agents.pr_reviewer import PRReviewerAgent

# Enable debug logging to see LangChain's thought process
logging.basicConfig(level=logging.INFO)

def run_local_test():
    print("🤖 Initializing PR ReviewBot...")
    agent = PRReviewerAgent()
    
    # IMPORTANT: Use a safe, dedicated TEST repository you own
    # Do not use a production repository for this test!
    test_repo = "github-user/MyTestRepo"
    test_pr_number = 2
    test_commit_sha = "0ceeb9144084700070252af85e7ce49a56e6c9c9" # Replace with actual SHA if you want to test posting

    print(f"🚀 Triggering review for {test_repo}#{test_pr_number}...")
    
    # Run the agent directly
    result = agent.review_pr(test_repo, test_pr_number, test_commit_sha)
    
    print("\n" + "="*50)
    print("📊 FINAL RESULT:")
    print("="*50)
    print(f"Success: {result['success']}")
    print(f"Message: {result['message']}")
    print("\n📝 Agent Output:\n")
    print(result['details'])

if __name__ == "__main__":
    run_local_test()