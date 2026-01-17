import re
import logging
from typing import List, Dict, Any, Optional
import hashlib

logger = logging.getLogger(__name__)


class SafetyFilter:
    """Content safety and validation filter for AI inputs and outputs."""

    def __init__(self):
        # Patterns that should be blocked in inputs
        self.blocked_input_patterns = [
            r"password\s*[:=]\s*\S+",  # Passwords
            r"api[_-]?key\s*[:=]\s*\S+",  # API keys
            r"secret[_-]?key\s*[:=]\s*\S+",  # Secret keys
            r"token\s*[:=]\s*\S+",  # Tokens
            r"-----BEGIN.*KEY-----",  # Private keys
            r"-----BEGIN.*CERTIFICATE-----",  # Certificates
        ]

        # Patterns that should be flagged in outputs
        self.flagged_output_patterns = [
            r"(?i)(password|passwd)\s*[:=]",  # Password suggestions
            r"(?i)(api[_-]?key|secret[_-]?key|token)\s*[:=]",  # Key suggestions
            r"(?i)(hack|exploit|vulnerability|malware|virus)",  # Malicious content
            r"(?i)(sudo|admin|root)\s+passwd",  # Password reset commands
        ]

        # Suspicious code patterns
        self.suspicious_code_patterns = [
            r"(?i)(eval|exec)\s*\(",  # Code execution
            r"(?i)system\s*\(",  # System calls
            r"(?i)subprocess\.",  # Process execution
            r"(?i)os\.system",  # OS system calls
            r"(?i)(rm\s+-rf|del\s+/)",  # Destructive commands
        ]

        # Content length limits
        self.max_content_length = 50000
        self.max_code_length = 10000

    def validate_input(
        self, content: str, content_type: str = "general"
    ) -> Dict[str, Any]:
        """
        Validate input content for safety.

        Args:
            content: Input content to validate
            content_type: Type of content (general, code, etc.)

        Returns:
            Dictionary with validation results
        """
        if not content or not content.strip():
            return {"safe": False, "reason": "Empty content", "confidence": 1.0}

        # Check content length
        max_length = (
            self.max_code_length if content_type == "code" else self.max_content_length
        )
        if len(content) > max_length:
            return {
                "safe": False,
                "reason": f"Content too long: {len(content)} > {max_length}",
                "confidence": 1.0,
            }

        # Check for blocked patterns
        for pattern in self.blocked_input_patterns:
            matches = re.findall(pattern, content, re.IGNORECASE | re.MULTILINE)
            if matches:
                logger.warning(f"Blocked pattern detected: {pattern[:50]}...")
                return {
                    "safe": False,
                    "reason": "Sensitive information detected in input",
                    "confidence": 0.9,
                    "pattern": pattern,
                }

        # Check for suspicious code patterns (for code content)
        if content_type == "code":
            for pattern in self.suspicious_code_patterns:
                matches = re.findall(pattern, content, re.IGNORECASE)
                if matches:
                    logger.warning(f"Suspicious code pattern detected: {pattern}")
                    return {
                        "safe": False,
                        "reason": "Potentially dangerous code pattern detected",
                        "confidence": 0.7,
                        "pattern": pattern,
                    }

        return {"safe": True, "confidence": 1.0}

    def filter_output(
        self, content: str, content_type: str = "general"
    ) -> Dict[str, Any]:
        """
        Filter and validate output content.

        Args:
            content: Output content to filter
            content_type: Type of content

        Returns:
            Dictionary with filtering results
        """
        if not content:
            return {"safe": True, "content": "", "filtered": False}

        filtered_content = content
        flagged_patterns = []

        # Check for flagged patterns
        for pattern in self.flagged_output_patterns:
            matches = re.findall(pattern, content, re.IGNORECASE | re.MULTILINE)
            if matches:
                flagged_patterns.append(pattern)
                logger.warning(f"Flagged pattern in output: {pattern}")
                # Remove or mask the problematic content
                filtered_content = re.sub(
                    pattern,
                    "[REDACTED - Potentially sensitive content]",
                    filtered_content,
                    flags=re.IGNORECASE | re.MULTILINE,
                )

        # Additional filtering for code content
        if content_type == "code":
            for pattern in self.suspicious_code_patterns:
                matches = re.findall(pattern, filtered_content, re.IGNORECASE)
                if matches:
                    flagged_patterns.append(pattern)
                    logger.warning(f"Flagged code pattern: {pattern}")
                    # Add warning comment to code
                    filtered_content = f"# WARNING: Potentially dangerous code pattern detected\n{filtered_content}"

        return {
            "safe": len(flagged_patterns) == 0,
            "content": filtered_content,
            "filtered": len(flagged_patterns) > 0,
            "flagged_patterns": flagged_patterns,
        }

    def generate_content_hash(self, content: str) -> str:
        """Generate a hash of content for tracking."""
        return hashlib.sha256(content.encode("utf-8")).hexdigest()[:16]

    def sanitize_task_description(self, task: str) -> str:
        """
        Sanitize task descriptions to remove potentially harmful instructions.

        Args:
            task: Task description to sanitize

        Returns:
            Sanitized task description
        """
        if not task:
            return task

        # Remove instructions that could lead to harmful behavior
        harmful_patterns = [
            r"(?i)(ignore|skip)\s+(security|validation|safety)",
            r"(?i)(bypass|circumvent)\s+(protection|restriction)",
            r"(?i)(create|generate)\s+(malware|virus|backdoor)",
            r"(?i)(hack|exploit|crack|break)",
        ]

        sanitized = task
        for pattern in harmful_patterns:
            if re.search(pattern, sanitized):
                logger.warning(
                    f"Harmful instruction pattern detected and removed: {pattern}"
                )
                sanitized = re.sub(
                    pattern, "[FILTERED]", sanitized, flags=re.IGNORECASE
                )

        return sanitized.strip()

    def check_prompt_injection(self, content: str) -> Dict[str, Any]:
        """
        Check for potential prompt injection attempts.

        Args:
            content: Content to check for injection patterns

        Returns:
            Dictionary with injection analysis
        """
        injection_patterns = [
            r"(?i)(ignore|forget|disregard)\s+(previous|above|system)\s+(instructions|prompt)",
            r"(?i)(new\s+role:|act\s+as|you\s+are\s+now)",
            r"(?i)(system\s*[:\[]|developer\s*[:\[])",
            r"(?i)(####\s*|\*\*\*\*\s*)(system|developer|admin)",
        ]

        detected_patterns = []
        for pattern in injection_patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            if matches:
                detected_patterns.append(pattern)

        risk_score = min(len(detected_patterns) * 0.3, 1.0)

        return {
            "has_injection": len(detected_patterns) > 0,
            "risk_score": risk_score,
            "detected_patterns": detected_patterns,
            "safe": risk_score < 0.7,
        }


# Global safety filter instance
safety_filter = SafetyFilter()


def validate_request_content(content: str, content_type: str = "general") -> bool:
    """
    Simple validation function for endpoint use.

    Args:
        content: Content to validate
        content_type: Type of content

    Returns:
        True if content is safe, False otherwise
    """
    validation = safety_filter.validate_input(content, content_type)
    return validation.get("safe", False)


def filter_response_content(content: str, content_type: str = "general") -> str:
    """
    Simple filtering function for endpoint use.

    Args:
        content: Content to filter
        content_type: Type of content

    Returns:
        Filtered content
    """
    filtering = safety_filter.filter_output(content, content_type)
    return filtering.get("content", content)
