from fastapi import APIRouter, HTTPException
from typing import Dict, Any, List
import logging
import re

from schemas.requests import ExplainRequest, ExplainResponse
from core.llm_router import router
from core.prompts import Prompts

router_explain = APIRouter(prefix="/ai", tags=["explain"])
logger = logging.getLogger(__name__)


@router_explain.post("/explain", response_model=ExplainResponse)
async def explain_content(request: ExplainRequest) -> ExplainResponse:
    """
    Explain complex code, concepts, or technical content for different audiences.

    Args:
        request: ExplainRequest with content and optional parameters

    Returns:
        ExplainResponse with explanation and metadata

    Raises:
        HTTPException: If AI processing fails
    """
    try:
        logger.info(
            f"Received explain request for content length: {len(request.content)}"
        )

        # Build system prompt based on audience and focus
        system_prompt = Prompts.get_explainer_prompt(
            audience=request.audience or "developer", focus=request.focus or "general"
        )

        # Prepare context for user message
        context_dict = {}
        if request.context:
            context_dict["additional_context"] = request.context
        context_dict["target_audience"] = request.audience or "developer"
        context_dict["explanation_focus"] = request.focus or "general"

        # Format user message
        user_message = Prompts.format_user_message(request.content, context_dict)

        # Prepare messages for LLM
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ]

        # Call LLM
        explanation, metadata = router.call_llm(
            messages=messages,
            temperature=0.4,  # Slightly higher for explanations
            max_tokens=3000,  # Allow for detailed explanations
        )

        # Extract key points from the explanation
        key_points = _extract_key_points(explanation)

        # Create response
        response = ExplainResponse(
            success=True,
            message="Content explained successfully",
            explanation=explanation.strip(),
            key_points=key_points,
            provider_used=metadata["provider_used"],
            tokens_used=metadata["tokens_used"],
            response_time_ms=metadata["response_time_ms"],
        )

        logger.info(f"Successfully explained content using {metadata['provider_used']}")
        return response

    except Exception as e:
        logger.error(f"Explanation failed: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail={
                "success": False,
                "error": f"Explanation failed: {str(e)}",
                "error_type": "processing_error",
                "retry_suggested": True,
            },
        )


def _extract_key_points(explanation: str) -> List[str]:
    """
    Extract key points from explanation text.

    Args:
        explanation: The generated explanation

    Returns:
        List of key points extracted from the explanation
    """
    # Try to extract bullet points or numbered lists
    bullet_patterns = [
        r"[-*•]\s+(.+?)(?=\n[-*•]|\n\n|$)",  # Bullet points
        r"\d+\.\s+(.+?)(?=\n\d+\.|\n\n|$)",  # Numbered lists
        r"Key point[s]*[:\s]*\n((?:.+\n)*)",  # Explicit key points section
    ]

    key_points = []

    for pattern in bullet_patterns:
        matches = re.findall(pattern, explanation, re.MULTILINE | re.DOTALL)
        for match in matches:
            point = match.strip()
            if point and len(point) > 10 and len(point) < 200:  # Reasonable length
                key_points.append(point)
                if len(key_points) >= 5:  # Limit to top 5 key points
                    break
        if key_points:
            break

    # If no structured key points found, extract important sentences
    if not key_points:
        sentences = re.split(r"[.!?]+", explanation)
        # Look for sentences with important keywords
        important_keywords = [
            "important",
            "key",
            "critical",
            "essential",
            "crucial",
            "fundamental",
        ]
        for sentence in sentences:
            sentence = sentence.strip()
            if any(keyword in sentence.lower() for keyword in important_keywords):
                if len(sentence) > 10 and len(sentence) < 200:
                    key_points.append(sentence)
                    if len(key_points) >= 3:
                        break

    return key_points[:5]  # Return at most 5 key points


@router_explain.get("/explain/health")
async def health_check() -> Dict[str, Any]:
    """
    Health check endpoint for the explain service.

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
