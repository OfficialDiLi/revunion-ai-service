from pydantic import BaseModel, Field, validator
from typing import Optional, List


# Base Response Schema
class BaseResponse(BaseModel):
    success: bool
    message: str
    provider_used: Optional[str] = None
    tokens_used: Optional[int] = None
    response_time_ms: Optional[int] = None


# Summarize Schemas
class SummarizeRequest(BaseModel):
    content: str = Field(
        ..., min_length=10, max_length=50000, description="Content to summarize"
    )
    max_length: Optional[int] = Field(
        300, ge=50, le=1000, description="Maximum summary length"
    )
    style: Optional[str] = Field("neutral", description="Summary style")

    @validator("style")
    def validate_style(cls, v):
        if v not in ["neutral", "technical", "executive"]:
            raise ValueError("Style must be one of: neutral, technical, executive")
        return v


class SummarizeResponse(BaseResponse):
    summary: str = Field(..., description="Generated summary")
    original_length: int = Field(..., description="Length of original content")
    summary_length: int = Field(..., description="Length of summary")


# Explain Schemas
class ExplainRequest(BaseModel):
    content: str = Field(
        ..., min_length=10, max_length=20000, description="Content to explain"
    )
    context: Optional[str] = Field(
        None, max_length=1000, description="Additional context for explanation"
    )
    audience: Optional[str] = Field("developer", description="Target audience")
    focus: Optional[str] = Field("general", description="Explanation focus")

    @validator("audience")
    def validate_audience(cls, v):
        if v not in ["developer", "beginner", "non-technical"]:
            raise ValueError(
                "Audience must be one of: developer, beginner, non-technical"
            )
        return v

    @validator("focus")
    def validate_focus(cls, v):
        if v not in ["general", "security", "performance", "architecture"]:
            raise ValueError(
                "Focus must be one of: general, security, performance, architecture"
            )
        return v


class ExplainResponse(BaseResponse):
    explanation: str = Field(..., description="Generated explanation")
    key_points: List[str] = Field(
        default_factory=list, description="Key points extracted"
    )


# Code Schemas
class CodeRequest(BaseModel):
    task: str = Field(
        ..., min_length=5, max_length=1000, description="Description of coding task"
    )
    language: Optional[str] = Field("python", description="Programming language")

    @validator("language")
    def validate_language(cls, v):
        if v not in [
            "python",
            "javascript",
            "typescript",
            "java",
            "go",
            "rust",
            "cpp",
            "c",
        ]:
            raise ValueError(
                "Language must be one of: python, javascript, typescript, java, go, rust, cpp, c"
            )
        return v

    existing_code: Optional[str] = Field(
        None, max_length=10000, description="Existing code to work with"
    )
    context: Optional[str] = Field(
        None, max_length=2000, description="Additional context for the task"
    )


class CodeResponse(BaseResponse):
    code: str = Field(..., description="Generated code")
    explanation: Optional[str] = Field(None, description="Explanation of the code")
    suggestions: List[str] = Field(
        default_factory=list, description="Additional suggestions"
    )


# Error Response Schema
class ErrorResponse(BaseModel):
    success: bool = False
    error: str = Field(..., description="Error message")
    error_type: str = Field(..., description="Type of error")
    provider_attempted: Optional[str] = None
    retry_suggested: bool = Field(
        default=False, description="Whether retry is suggested"
    )
