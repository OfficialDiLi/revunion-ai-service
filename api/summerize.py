from fastapi import APIRouter, HTTPException
from typing import Dict, Any
import logging

from schemas.requests import SummarizeRequest, SummarizeResponse, ErrorResponse
from core.llm_router import router
from core.prompts import Prompts

router_summarize = APIRouter(prefix="/ai", tags=["summarize"])
logger = logging.getLogger(__name__)


@router_summarize.post("/summarize", response_model=SummarizeResponse)
async def summarize_content(request: SummarizeRequest) -> SummarizeResponse:
    """
    Summarize long-form content into concise, actionable summaries.

    Args:
        request: SummarizeRequest with content and optional parameters

    Returns:
        SummarizeResponse with summary and metadata

    Raises:
        HTTPException: If AI processing fails
    """
    try:
        logger.info(
            f"Received summarize request for content length: {len(request.content)}"
        )

        # Build system prompt based on style and max_length
        system_prompt = Prompts.get_summarizer_prompt(
            style=request.style or "neutral", max_length=request.max_length or 300
        )

        # Format user message
        user_message = Prompts.format_user_message(request.content)

        # Prepare messages for LLM
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ]

        # Call LLM
        summary, metadata = router.call_llm(
            messages=messages,
            temperature=0.3,  # Lower temperature for consistent summaries
            max_tokens=min(
                (request.max_length or 300) * 2, 2000
            ),  # Allow room for summary
        )

        # Create response
        response = SummarizeResponse(
            success=True,
            message="Content summarized successfully",
            summary=summary.strip(),
            original_length=len(request.content),
            summary_length=len(summary),
            provider_used=metadata["provider_used"],
            tokens_used=metadata["tokens_used"],
            response_time_ms=metadata["response_time_ms"],
        )

        logger.info(
            f"Successfully summarized content using {metadata['provider_used']}"
        )
        return response

    except Exception as e:
        logger.error(f"Summarization failed: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail={
                "success": False,
                "error": f"Summarization failed: {str(e)}",
                "error_type": "processing_error",
                "retry_suggested": True,
            },
        )


@router_summarize.get("/summarize/health")
async def health_check() -> Dict[str, Any]:
    """
    Health check endpoint for the summarize service.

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
