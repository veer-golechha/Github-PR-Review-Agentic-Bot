from typing import Dict, Any, Type
from github import Github
from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field
import logging
from ..utils.config import settings

logger = logging.getLogger(__name__)

class PRDetailsInput(BaseModel):
    repo_name: str = Field(..., description="The full repository name (e.g., 'owner/repo')")
    pr_number: int = Field(..., description="The Pull Request number")

class FetchPRCommentsInput(BaseModel):
    repo_name: str = Field(..., description="The full repository name (e.g., 'owner/repo')")
    pr_number: int = Field(..., description="The Pull Request number")

class GitHubTools:
    def __init__(self, token: str):
        self.github = Github(token)
    
    def get_pr_details(self, repo_name: str, pr_number: int) -> Dict[str, Any]:
        try:
            repo = self.github.get_repo(repo_name)
            pr = repo.get_pull(pr_number)
            
            files = []
            for file in pr.get_files():
                if file.patch:
                    # Fix: Safe line-based truncation to prevent breaking code blocks
                    safe_patch = '\n'.join(file.patch.split('\n')[:settings.max_diff_lines])
                    files.append({
                        'filename': file.filename,
                        'status': file.status,
                        'additions': file.additions,
                        'deletions': file.deletions,
                        'patch': safe_patch
                    })
            
            return {
                'title': pr.title,
                'body': pr.body or '',
                'author': pr.user.login,
                'base_branch': pr.base.ref,
                'head_branch': pr.head.ref,
                'files': files,
                'changed_files': pr.changed_files,
                'sha': pr.head.sha
            }
        except Exception as e:
            logger.error(f"Error fetching PR details: {e}")
            raise

    def post_review_comment(self, repo_name: str, pr_number: int, comment: str, commit_sha: str) -> bool:
        try:
            repo = self.github.get_repo(repo_name)
            pr = repo.get_pull(pr_number)
            pr.create_review(
                commit=repo.get_commit(commit_sha),
                body=comment,
                event="COMMENT"
            )
            return True
        except Exception as e:
            logger.error(f"Error posting review: {e}")
            return False
        
    def get_pr_comments(self, repo_name: str, pr_number: int) -> str:
        """Fetch all issue comments and review comments for context."""
        try:
            repo = self.github.get_repo(repo_name)
            pr = repo.get_pull(pr_number)
            
            comments = []
            
            # Get general PR comments
            for comment in pr.get_issue_comments():
                comments.append(f"@{comment.user.login}: {comment.body}")
                
            # Get formal code review comments
            for review in pr.get_reviews():
                if review.body:
                    comments.append(f"@{review.user.login} ({review.state}): {review.body}")
                    
            if not comments:
                return "No previous comments on this PR."
                
            return "\n\n---\n\n".join(comments)
        except Exception as e:
            logger.error(f"Error fetching PR comments: {e}")
            return f"Failed to fetch comments: {str(e)}"

class GetPRDetailsTool(BaseTool):
    name: str = "get_pr_details"
    description: str = "Get details about a GitHub Pull Request including changed files and diffs"
    args_schema: Type[BaseModel] = PRDetailsInput
    github_tools: Any = Field(exclude=True)
    
    def _run(self, repo_name: str, pr_number: int) -> str:
        details = self.github_tools.get_pr_details(repo_name, pr_number)
        
        output = f"PR Title: {details['title']}\nAuthor: {details['author']}\n"
        output += f"Description: {details['body']}\n\nChanged Files:\n"
        
        for file in details['files'][:settings.max_files_to_review]:
            output += f"\n{file['filename']} ({file['status']})\n"
            output += f"   +{file['additions']} -{file['deletions']} lines\n"
            if file['patch']:
                output += f"   Diff:\n{file['patch']}\n"
        return output
    
class FetchPRCommentsTool(BaseTool):
    name: str = "get_pr_comments"
    description: str = "Fetch previous comments and reviews on the Pull Request to understand current context and avoid repeating feedback."
    args_schema: Type[BaseModel] = FetchPRCommentsInput
    github_tools: Any = Field(exclude=True)
    
    def _run(self, repo_name: str, pr_number: int) -> str:
        return self.github_tools.get_pr_comments(repo_name, pr_number)