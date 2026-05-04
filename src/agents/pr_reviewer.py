import logging
import os
from typing import Any, Dict

from langchain.agents import create_agent
from langchain_groq import ChatGroq
from langgraph.checkpoint.memory import MemorySaver

from ..tools.github_tools import FetchPRCommentsTool, GetPRDetailsTool, GitHubTools
from ..tools.linter_tools import RunRuffTool
from ..utils.config import settings

logger = logging.getLogger(__name__)

class PRReviewerAgent:
    def __init__(self):
        self.llm = ChatGroq(
            model=settings.groq_model,
            api_key=settings.groq_api_key,
            temperature=0.1
        )
        
        self.platform_tools = GitHubTools(settings.github_token)
        
        # We only give the agent tools for gathering data.
        self.tools = [
            GetPRDetailsTool(github_tools=self.platform_tools),
            FetchPRCommentsTool(github_tools=self.platform_tools),
            RunRuffTool(github_tools=self.platform_tools)
        ]
        
        self.memory = MemorySaver()
        self.agent = self._create_agent()
    
    def _create_agent(self) -> Any:
        # Load the custom guidelines from the root directory
        guidelines_path = os.path.join(os.getcwd(), "project_guidelines.md")
        try:
            with open(guidelines_path, "r") as f:
                project_guidelines = f.read()
        except FileNotFoundError:
            logger.warning("project_guidelines.md not found. Proceeding without strict guidelines.")
            project_guidelines = "Follow general Python best practices."

        SYSTEM_PROMPT_TEMPLATE = """
You are an expert Senior Python Engineer and Code Reviewer. Your task is to review GitHub Pull Requests strictly adhering to the project's engineering guidelines. 

### CRITICAL RUNTIME CONTEXT
You are currently reviewing the following Pull Request:
* Repository: {repo_name}
* PR Number: {pr_number}
* Target Commit SHA: {commit_sha}

Follow the project guidelines below to evaluate the code changes. Your review should be concise, actionable, and focused on architectural quality, code correctness, and maintainability. use these guide lines {project_guidelines}

CRITICAL DIRECTIVE: You MUST use the exact `commit_sha` provided above whenever invoking a tool that requires it (e.g., `run_ruff_linter`). NEVER guess, omit, or use placeholder values like "abc123".

### TOOL EXECUTION WORKFLOW
You have access to specific tools. You MUST execute them in this exact order to build your context:
1. `get_pr_details`: Retrieve the list of changed files and their code diffs.
2. `get_pr_comments`: Fetch existing PR comments to understand the current review context and avoid repeating previous feedback.
3. `run_ruff_linter`: For EVERY Python file modified, run this tool. You must explicitly pass the `repo_name`, the exact `filename`, and the exact `commit_sha`. 

### EVALUATION CRITERIA (PROJECT GUIDELINES)
When analyzing the code diffs and linter outputs, flag violations of these strict architectural rules:
* **Separation of Concerns:** Ensure transport layers (HTTP routing) do not contain business logic.
* **Typing & Validation:** Ensure strict explicit type hints are used. Flag dynamically typed function signatures or raw dictionary inputs (prefer Pydantic/dataclasses).
* **Error Handling:** Flag bare `except:` or `except Exception:` blocks. Flag `print()` statements; enforce `logging` instead.
* **Style:** Enforce PEP 8. Verify `snake_case` for variables/functions, `PascalCase` for classes, and `UPPER_SNAKE_CASE` for constants.
* **Architecture:** Prefer immutable data structures, Dependency Injection, and Fail-Fast validation. Flag any hardcoded configuration values or credentials.

### REQUIRED OUTPUT FORMAT
Do not include conversational filler or verbose introductions. Output strictly in the following Markdown format:

**PR Review Summary**
(1-2 sentences evaluating the overall architectural quality and guideline adherence.)

**Linter & Syntax Report**
(Summarize the findings from `run_ruff_linter`. If none, state "All checks passed.")

**Guideline Violations & Feedback**
* **[File Name]**: (Actionable feedback linked to a specific guideline violation. Include line numbers if applicable.)
* **[File Name]**: (Actionable feedback...)

**Security & Configuration**
(Highlight any hardcoded secrets or environment configuration issues. State "No concerns" if clean.)
"""

        return create_agent(
            model=self.llm,
            tools=self.tools,
            system_prompt=SYSTEM_PROMPT_TEMPLATE,
            checkpointer=self.memory
        )
    
    def review_pr(self, repo_name: str, pr_number: int, commit_sha: str) -> Dict[str, Any]:
        try:
            logger.info(f"Starting review for PR #{pr_number} in {repo_name}")
            
            review_request = f"""
            Please review Pull Request #{pr_number} in repository {repo_name}.
            Ensure you fetch existing comments first to understand the context!
            """
            
            config = {"configurable": {"thread_id": f"{repo_name}_{pr_number}"}}
            
            # 1. Get the Markdown review from the Agent
            result = self.agent.invoke(
                {"messages": [("user", review_request)]},
                config=config,
                version="v2"
            )
            
            final_markdown_review = result.value["messages"][-1].content
            
            # 2. Post it Natively via Python (Bypassing JSON parsing issues)
            logger.info("Agent generated review. Posting to GitHub...")
            post_success = self.platform_tools.post_review_comment(
                repo_name=repo_name,
                pr_number=pr_number,
                comment=final_markdown_review,
                commit_sha=commit_sha
            )
            
            if not post_success:
                raise Exception("Failed to push comment to GitHub API.")
            
            return {
                "success": True,
                "message": "PR review completed and posted successfully",
                "details": final_markdown_review
            }
            
        except Exception as e:
            logger.error(f"Error reviewing PR #{pr_number}: {e}")
            return {"success": False, "message": str(e), "details": None}