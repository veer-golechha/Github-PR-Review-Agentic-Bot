import subprocess
import tempfile
import os
from typing import Type
from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field
import logging

logger = logging.getLogger(__name__)

class RunRuffInput(BaseModel):
    code_snippet: str = Field(..., description="The exact Python code snippet to lint.")

class RunRuffTool(BaseTool):
    name: str = "run_ruff_linter"
    description: str = "Runs the Ruff linter on a Python code snippet to find PEP8 style and syntax issues."
    args_schema: Type[BaseModel] = RunRuffInput

    def _run(self, code_snippet: str) -> str:
        # Create a temporary file to hold the snippet
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write(code_snippet)
            temp_path = f.name

        try:
            # Execute ruff check
            result = subprocess.run(
                ["ruff", "check", temp_path],
                capture_output=True,
                text=True
            )
            output = result.stdout or result.stderr
            
            if not output.strip() or "Found 0 errors" in output:
                return "Ruff passed with no issues."
            
            # Sanitize the output so the agent doesn't get confused by local temp file paths
            sanitized_output = output.replace(temp_path, "pr_snippet.py")
            return f"Ruff found the following issues:\n{sanitized_output}"
            
        except Exception as e:
            logger.error(f"Ruff execution failed: {e}")
            return f"Error executing linter: {e}"
        finally:
            os.unlink(temp_path)