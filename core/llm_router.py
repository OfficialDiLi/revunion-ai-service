from litellm import completion
from typing import List, Dict, Any, Optional, Tuple
import time
import logging
from config import settings

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class LLMRouter:
    """Robust LLM router with provider fallback, timeout handling, and metrics."""

    def __init__(self):
        self.providers = settings.providers
        self.timeout = settings.max_timeout
        self.temperature = settings.temperature
        self.max_tokens = settings.max_tokens

    def _extract_content(self, response) -> str:
        """Extract content from various response formats."""
        try:
            # Try standard OpenAI format
            if hasattr(response, "choices") and response.choices:
                return response.choices[0].message.content or ""
            # Handle other response formats
            return str(response)
        except (AttributeError, IndexError):
            # Fallback to string representation
            return str(response)

    def call_llm(
        self,
        messages: List[Dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        timeout: Optional[int] = None,
    ) -> Tuple[str, Dict[str, Any]]:
        """
        Call LLM with provider fallback and return response with metadata.

        Args:
            messages: List of message dictionaries with 'role' and 'content'
            temperature: Override default temperature
            max_tokens: Override default max tokens
            timeout: Override default timeout

        Returns:
            Tuple of (response_content, metadata_dict)

        Raises:
            RuntimeError: If all providers fail
        """
        start_time = time.time()
        last_error = None
        provider_used = None

        # Use provided values or defaults
        temp = temperature if temperature is not None else self.temperature
        tokens = max_tokens if max_tokens is not None else self.max_tokens
        timeout_val = timeout if timeout is not None else self.timeout

        for provider in self.providers:
            try:
                logger.info(f"Attempting provider: {provider}")
                provider_used = provider

                response = completion(
                    model=provider,
                    messages=messages,
                    temperature=temp,
                    max_tokens=tokens,
                    timeout=timeout_val,
                )

                # Extract content and metadata
                content = self._extract_content(response)
                response_time = int((time.time() - start_time) * 1000)

                # Estimate tokens (rough approximation)
                estimated_tokens = len(str(messages)) + len(str(content))

                metadata = {
                    "provider_used": provider_used,
                    "response_time_ms": response_time,
                    "tokens_used": estimated_tokens,
                    "temperature": temp,
                    "max_tokens": tokens,
                }

                logger.info(f"Success with provider {provider} in {response_time}ms")
                return str(content), metadata

            except Exception as e:
                last_error = e
                logger.warning(f"Provider {provider} failed: {str(e)}")
                continue

        # All providers failed
        error_msg = f"All AI providers failed. Last error: {str(last_error)}"
        logger.error(error_msg)
        raise RuntimeError(error_msg)

    def get_provider_status(self) -> Dict[str, bool]:
        """
        Check status of all providers by making a minimal test call.

        Returns:
            Dictionary mapping provider names to availability status
        """
        status = {}
        test_message = [{"role": "user", "content": "test"}]

        for provider in self.providers:
            try:
                completion(
                    model=provider,
                    messages=test_message,
                    temperature=0.1,
                    max_tokens=10,
                    timeout=5,
                )
                status[provider] = True
                logger.info(f"Provider {provider} is available")
            except Exception as e:
                status[provider] = False
                logger.warning(f"Provider {provider} is unavailable: {str(e)[:100]}")
        return status

    def get_available_providers(self) -> List[str]:
        """Get list of currently available providers."""
        status = self.get_provider_status()
        return [provider for provider, available in status.items() if available]


# Global router instance
router = LLMRouter()


# Convenience function for backward compatibility
def call_llm(messages: List[Dict[str, str]], temperature: float = 0.3) -> str:
    """
    Simple call_llm function for backward compatibility.

    Args:
        messages: List of message dictionaries
        temperature: Temperature for generation

    Returns:
        Response content string
    """
    content, metadata = router.call_llm(messages, temperature=temperature)
    return content
