from fastapi import APIRouter, HTTPException
from typing import Dict, Any, List
import logging
import re

from schemas.requests import CodeRequest, CodeResponse
from core.llm_router import router
from core.prompts import Prompts

router_code = APIRouter(prefix="/ai", tags=["code"])
logger = logging.getLogger(__name__)


@router_code.post("/code", response_model=CodeResponse)
async def generate_code(request: CodeRequest) -> CodeResponse:
    """
    Generate code for specific programming tasks with best practices.

    Args:
        request: CodeRequest with task description and optional parameters

    Returns:
        CodeResponse with generated code and metadata

    Raises:
        HTTPException: If AI processing fails
    """
    try:
        logger.info(
            f"Received code generation request for language: {request.language}"
        )

        # Build system prompt based on programming language
        system_prompt = Prompts.get_coder_prompt(language=request.language or "python")

        # Prepare context for user message
        context_dict = {
            "language": request.language or "python",
            "task_type": _classify_task_type(request.task),
        }

        if request.existing_code:
            context_dict["existing_code"] = request.existing_code
        if request.context:
            context_dict["additional_context"] = request.context

        # Format user message
        user_message = Prompts.format_user_message(request.task, context_dict)

        # Prepare messages for LLM
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ]

        # Call LLM
        code_response, metadata = router.call_llm(
            messages=messages,
            temperature=0.2,  # Lower temperature for code generation
            max_tokens=4000,  # Allow for substantial code
        )

        # Extract code and explanation
        code, explanation = _extract_code_and_explanation(code_response)

        # Generate suggestions based on the code
        suggestions = _generate_suggestions(code, request.language or "python")

        # Create response
        response = CodeResponse(
            success=True,
            message="Code generated successfully",
            code=code,
            explanation=explanation,
            suggestions=suggestions,
            provider_used=metadata["provider_used"],
            tokens_used=metadata["tokens_used"],
            response_time_ms=metadata["response_time_ms"],
        )

        logger.info(f"Successfully generated code using {metadata['provider_used']}")
        return response

    except Exception as e:
        logger.error(f"Code generation failed: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail={
                "success": False,
                "error": f"Code generation failed: {str(e)}",
                "error_type": "processing_error",
                "retry_suggested": True,
            },
        )


def _classify_task_type(task: str) -> str:
    """
    Classify the type of coding task based on the description.

    Args:
        task: The task description

    Returns:
        String indicating the task type
    """
    task_lower = task.lower()

    if any(word in task_lower for word in ["function", "method", "def ", "func"]):
        return "function"
    elif any(word in task_lower for word in ["class", "object", "struct"]):
        return "class"
    elif any(word in task_lower for word in ["fix", "bug", "error", "debug"]):
        return "fix"
    elif any(word in task_lower for word in ["refactor", "improve", "optimize"]):
        return "refactor"
    elif any(word in task_lower for word in ["test", "unit test", "spec"]):
        return "test"
    elif any(word in task_lower for word in ["api", "endpoint", "route"]):
        return "api"
    else:
        return "general"


def _extract_code_and_explanation(response: str) -> tuple[str, str]:
    """
    Extract code blocks and explanation from the AI response.

    Args:
        response: The AI generated response

    Returns:
        Tuple of (code, explanation)
    """
    # Try to extract code blocks
    code_patterns = [
        r"```(?:\w+)?\n(.*?)\n```",  # Standard code blocks
        r"`([^`]+)`",  # Inline code (fallback)
    ]

    code_blocks = []
    explanation_parts = []

    # Extract code blocks
    for pattern in code_patterns:
        matches = re.findall(pattern, response, re.DOTALL)
        if matches:
            code_blocks.extend(matches)

    # Remove code blocks from response to get explanation
    clean_response = response
    for pattern in code_patterns:
        clean_response = re.sub(pattern, "", clean_response, flags=re.DOTALL)

    # Clean up explanation
    explanation = clean_response.strip()

    # If no code blocks found, try to identify code differently
    if not code_blocks:
        lines = response.split("\n")
        current_code = []
        in_code_section = False

        for line in lines:
            if any(
                keyword in line.lower()
                for keyword in [
                    "def ",
                    "function",
                    "class ",
                    "import ",
                    "from ",
                    "const ",
                    "let ",
                    "var ",
                ]
            ):
                in_code_section = True
            elif in_code_section and (
                line.strip() == "" or line.startswith("#") or line.startswith("//")
            ):
                if current_code:
                    code_blocks.append("\n".join(current_code))
                    current_code = []
                in_code_section = False
            elif in_code_section:
                current_code.append(line)

        if current_code:
            code_blocks.append("\n".join(current_code))

    # Combine code blocks
    code = "\n\n".join(code_blocks) if code_blocks else response

    # Clean up explanation
    if not explanation:
        explanation = "Code generated based on the provided task description."

    return code.strip(), explanation.strip()


def _generate_suggestions(code: str, language: str) -> List[str]:
    """
    Generate suggestions based on the generated code.

    Args:
        code: The generated code
        language: Programming language

    Returns:
        List of suggestions
    """
    suggestions = []

    # Common suggestions based on language
    lang_suggestions = {
        "python": [
            "Consider adding type hints for better code documentation",
            "Add docstrings to functions and classes",
            "Consider using list comprehensions for better performance",
            "Add error handling for production use",
        ],
        "javascript": [
            "Consider adding JSDoc comments for better documentation",
            "Use const and let appropriately",
            "Consider adding input validation",
            "Add error handling with try-catch blocks",
        ],
        "java": [
            "Consider adding JavaDoc comments",
            "Follow naming conventions consistently",
            "Consider adding null checks",
            "Add appropriate exception handling",
        ],
    }

    # Add language-specific suggestions
    if language in lang_suggestions:
        suggestions.extend(lang_suggestions[language][:2])  # Add first 2 suggestions

    # Analyze code for specific patterns
    if "def " in code and language == "python":
        if '"""' not in code and "'''" not in code:
            suggestions.append("Add docstrings to document function behavior")

    if (
        "try:" not in code
        and "catch" not in code
        and language in ["javascript", "typescript"]
    ):
        suggestions.append("Consider adding error handling for robustness")

    if len(code.split("\n")) > 50:
        suggestions.append("Consider breaking down large functions into smaller ones")

    return suggestions[:5]  # Return at most 5 suggestions


@router_code.get("/code/health")
async def health_check() -> Dict[str, Any]:
    """
    Health check endpoint for the code generation service.

    Returns:
        Status information including available providers
    """
    try:
        available_providers = router.get_available_providers()
        return {
            "status": "healthy",
            "available_providers": available_providers,
            "total_providers": len(router.providers),
        }
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        return {
            "status": "unhealthy",
            "error": str(e),
            "available_providers": [],
            "total_providers": len(router.providers),
        }
