# RevUnion AI Service

> **Purpose-built AI utility layer for RevUnion**
> Calm by design. Replaceable by intent. Durable for the long run.

---

## 1. What This Service Is

RevUnion AI Service is a **standalone internal AI system** responsible for assisting developers without interfering with core product workflows.

It is **not a chatbot** and **not a frontend feature**. It is an internal service that exposes a small, disciplined set of AI capabilities over HTTP.

The service exists to:

* Reduce noise in developer conversations
* Explain complex code and concepts
* Assist with small, focused coding tasks

If the AI fails, the product continues to function.

---

## 2. Why a Separate AI Service

This service is intentionally separated from the main backend (Node/Go) to preserve:

* **Fault isolation** – AI latency or failure never blocks chat or execution
* **Vendor flexibility** – models and providers can change without rewrites
* **Cost control** – AI usage is measurable and enforceable
* **Architectural clarity** – AI is optional, not invasive

Yes, AI APIs (Gemini, OpenAI, etc.) can be called directly from Node. That approach is valid for small apps.

RevUnion is a **long-running platform**, not a short-lived app. This service is designed for longevity.

---

## 3. Architecture Overview

```
Frontend (Web / Mobile)
        │
        │ HTTPS
        ▼
RevUnion Backend (Node / Go)
        │
        │ Internal HTTPS
        ▼
RevUnion AI Service (FastAPI)
        ├── LiteLLM (provider routing)
        ├── HuggingFace
        ├── Groq
        ├── Together AI
        └── OpenRouter
```

The backend never talks to AI providers directly.
All AI traffic goes through this service.

---

## 4. Technology Choices

### Language: Python

Chosen for its mature AI ecosystem, model tooling, and stability in inference workloads.

### Framework: FastAPI

* Simple
* Fast
* Async-friendly
* Clear request contracts
* Automatic API documentation

### LLM Abstraction: LiteLLM

LiteLLM is used as a **broker**.

It allows:

* Multiple providers
* Unified API surface
* Easy fallback logic

---

## 5. Core Capabilities (V1)

The service exposes **three and only three** capabilities.

### 1. Summarizer (`/ai/summarize`)

**Purpose:** Compress long conversations into actionable signal.

* Extracts key points
* Removes noise
* Produces neutral summaries
* Supports different styles (neutral, technical, executive)

**Request Format:**
```json
{
  "content": "Long text to summarize...",
  "max_length": 300,
  "style": "neutral"
}
```

**Response Format:**
```json
{
  "success": true,
  "message": "Content summarized successfully",
  "summary": "Concise summary...",
  "original_length": 1000,
  "summary_length": 150,
  "provider_used": "huggingface/together/deepseek-ai/DeepSeek-R1",
  "tokens_used": 500,
  "response_time_ms": 2000
}
```

**Usage Examples:**
- Summarize long meeting transcripts
- Condense code review discussions
- Create executive summaries of technical debates
- Extract action items from lengthy conversations

---

### 2. Explainer (`/ai/explain`)

**Purpose:** Turn complex code or technical discussion into understanding.

Supports:

* Code explanation
* Concept explanation
* Error explanation
* Different audiences (developer, beginner, non-technical)
* Multiple focus areas (general, security, performance, architecture)

**Request Format:**
```json
{
  "content": "Complex code or concept...",
  "context": "Additional context...",
  "audience": "developer",
  "focus": "general"
}
```

**Response Format:**
```json
{
  "success": true,
  "message": "Content explained successfully",
  "explanation": "Detailed explanation...",
  "key_points": ["Key point 1", "Key point 2", "Key point 3"],
  "provider_used": "huggingface/sambanova/Qwen/Qwen2.5-72B-Instruct",
  "tokens_used": 800,
  "response_time_ms": 3000
}
```

**Usage Examples:**
- Explain complex algorithms to junior developers
- Break down system architecture for stakeholders
- Clarify error messages with context
- Translate technical concepts for non-technical teams
- Focus explanations on security implications

---

### 3. Coder (`/ai/code`)

**Purpose:** Assist small, focused coding tasks.

Supports:

* Snippet generation
* Refactoring
* Suggestions
* Explanation of existing code
* Multiple programming languages (Python, JavaScript, TypeScript, Java, Go, Rust, C++, C)

**Non-goals:**
* No full projects
* No credentials
* No long-running logic

**Request Format:**
```json
{
  "task": "Description of coding task",
  "language": "python",
  "existing_code": "Optional existing code to work with",
  "context": "Additional context for the task"
}
```

**Response Format:**
```json
{
  "success": true,
  "message": "Code generated successfully",
  "code": "generated code...",
  "explanation": "Explanation of the code...",
  "suggestions": ["Suggestion 1", "Suggestion 2"],
  "provider_used": "huggingface/zai-org/GLM-4.7:zai-org",
  "tokens_used": 1200,
  "response_time_ms": 4000
}
```

**Usage Examples:**
- Generate utility functions for specific tasks
- Refactor existing code for better performance
- Create unit tests for functions
- Debug error-prone code sections
- Generate API endpoint templates
- Convert code between programming languages

---

## 6. Service Structure

```
ai-service/
├── main.py                 # FastAPI app with route registration
├── pyproject.toml          # uv project configuration and dependencies
├── uv.lock                # Dependency lock file for reproducible builds
├── api/                    # API endpoint implementations
│   ├── summarize.py         # Summarization endpoint
│   ├── explain.py           # Explanation endpoint
│   └── code.py             # Code generation endpoint
├── core/                   # Core business logic
│   ├── llm_router.py       # LLM provider routing with fallback
│   ├── prompts.py           # System prompts for each capability
│   └── safety.py           # Input validation and content filtering
├── schemas/                # Pydantic models
│   └── requests.py         # Request/response schemas
├── config.py               # Configuration and environment management
├── .env                    # Environment variables (API keys)
└── .venv/                  # uv-managed virtual environment
```

Clear separation of concerns. No mixed responsibilities.

---

## 7. LLM Routing Strategy

The service never relies on a single model or provider.

**Current Provider Priority:**

1. HuggingFace SambaNova (Qwen2.5-72B-Instruct)
2. HuggingFace Together (DeepSeek-R1)
3. HuggingFace Zai-org (GLM-4.7)
4. HuggingFace OpenAI (gpt-oss-20b via Groq)
5. HuggingFace SambaNova (Llama-3.3-70B-Instruct)

**Routing Features:**
- Automatic fallback on failure
- Provider health checking
- Response time tracking
- Token usage estimation
- Graceful degradation when providers fail

Failures are expected and handled transparently.

---

## 8. Environment Configuration

Environment variables are used for all secrets.

```bash
# Required for HuggingFace models
HUGGINGFACE_API_KEY=hf_your_key_here

# Optional for enhanced provider coverage
GROQ_API_KEY=gsk_your_key_here
TOGETHER_API_KEY=your_key_here
OPENROUTER_API_KEY=sk-or-v1_your_key_here

# Optional service configuration
DEBUG=false
HOST=0.0.0.0
PORT=8000
```

**Provider Coverage:**
- HuggingFace: Required (primary provider)
- Groq: Optional (enhanced performance)
- Together AI: Optional (backup models)
- OpenRouter: Optional (wide model selection)

No keys are hard-coded. Service degrades gracefully when providers are unavailable.

---

## 9. Safety & Security

The service includes comprehensive safety measures:

### Input Validation
- Content length limits (50KB general, 10KB code)
- Malicious pattern detection
- Prompt injection protection
- Sensitive information filtering

### Output Filtering
- Sensitive content redaction
- Dangerous code pattern detection
- Content sanitization
- Warning messages for risky content

### Rate Limiting & Abuse Prevention
- Request size restrictions
- Suspicious activity logging
- Automatic content filtering
- Error rate monitoring

**Blocked Content Types:**
- Passwords and API keys in input
- Credentials and secrets
- Malicious code generation
- System exploitation attempts
- Prompt injection attacks

---

## 10. Observability & Monitoring

The service provides comprehensive observability:

### Logging
- Provider usage tracking
- Response time metrics
- Token consumption monitoring
- Error rate tracking
- Health status reporting

### Health Checks
- Overall service health: `/health`
- Endpoint-specific health:
  - `/ai/summarize/health`
  - `/ai/explain/health`
  - `/ai/code/health`

### Response Metadata
Every API response includes:
- `provider_used`: Which LLM provider handled the request
- `tokens_used`: Estimated token consumption
- `response_time_ms`: Processing time in milliseconds
- `success`: Operation status

This enables cost control, performance tuning, and capacity planning.

---

## 11. API Documentation

### Interactive Docs
When the service is running, visit:
- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`

### Service Root
`GET /` returns:
```json
{
  "service": "revunion-ai-service",
  "version": "0.1.0",
  "status": "operational",
  "endpoints": {
    "summarize": "/ai/summarize",
    "explain": "/ai/explain",
    "code": "/ai/code",
    "docs": "/docs",
    "health": { ... }
  }
}
```

### Error Handling
All endpoints return consistent error format:
```json
{
  "success": false,
  "error": "Error description",
  "error_type": "processing_error|validation_error|provider_error",
  "retry_suggested": true
}
```

---

## 12. Development & Deployment

### Quick Start
```bash
# Clone and setup
git clone https://github.com/OfficialDiLi/revunion-ai-service.git
cd revunion-ai-service

# Configure environment
cp .env.example .env
# Edit .env with your API keys

# Install dependencies and run
uv run python3 -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

**About UV:**
This project uses **uv** as the package manager and virtual environment manager. UV is a modern Python package installer and resolver that's significantly faster than pip.

### Why Use UV?

- **Speed**: Up to 10x faster dependency resolution and installation
- **Reliability**: Better conflict resolution than pip
- **Virtual Environment**: Built-in virtual environment management
- **Modern**: Designed for modern Python development workflows

### UV Commands Used in This Project

#### Development Setup
```bash
# Install dependencies from pyproject.toml
uv sync

# Add a new dependency
uv add fastapi
uv add --dev pytest

# Remove a dependency
uv remove requests

# Run Python in the project's virtual environment
uv run python3 --version
uv run python3 script.py
uv run python3 -m uvicorn main:app
```

#### Virtual Environment Management
```bash
# Activate virtual environment (traditional)
source .venv/bin/activate

# OR use uv run (recommended)
uv run <command>

# Run tests
uv run python3 -m pytest

# Run development server
uv run python3 -m uvicorn main:app --reload
```

#### Package Management
```bash
# Update all dependencies
uv sync --upgrade

# Check for outdated packages
uv tree

# Lock dependencies
uv lock

# Install from requirements.txt (legacy)
uv pip install -r requirements.txt
```

### Alternative Installation (Without UV)

If you prefer traditional pip/virtualenv setup:

```bash
# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
pip install fastapi uvicorn litellm python-dotenv requests

# Run service
python3 -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

**Note**: UV is highly recommended for this project as it ensures consistent dependency management across environments.

### Development Commands
```bash
# Start with hot reload
uv run python3 -m uvicorn main:app --reload

# Install/update dependencies
uv sync

# Add new development dependency
uv add --dev pytest

# Run tests (when available)
uv run pytest

# Check dependency tree
uv tree

# Update dependencies to latest versions
uv sync --upgrade
```

### Production Deployment
```bash
# Production server with uv
uv run python3 -m uvicorn main:app --host 0.0.0.0 --port 8000

# With multiple workers (requires gunicorn)
uv add gunicorn
uv run gunicorn main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000

# Docker deployment (recommended for production)
docker build -t revunion-ai-service .
docker run -p 8000:8000 --env-file .env revunion-ai-service
```

### UV in Docker

The Dockerfile is configured to use uv for optimal dependency installation:

```dockerfile
FROM python:3.14-slim

# Install uv
RUN pip install uv

# Copy project files
WORKDIR /app
COPY pyproject.toml uv.lock ./
COPY . .

# Install dependencies with uv
RUN uv sync --frozen

# Run application
CMD ["uv", "run", "python3", "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

---

## 13. Integration Guide

### From Backend Services

**JavaScript/Node.js:**
```javascript
const summarizeResponse = await fetch('http://ai-service:8000/ai/summarize', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    content: longText,
    max_length: 300,
    style: 'neutral'
  })
});
const result = await summarizeResponse.json();
```

**Go:**
```go
type SummarizeRequest struct {
    Content   string `json:"content"`
    MaxLength int    `json:"max_length,omitempty"`
    Style     string `json:"style,omitempty"`
}

resp, err := http.Post("http://ai-service:8000/ai/summarize", "application/json", requestBody)
```

**Python:**
```python
import requests

response = requests.post(
    "http://ai-service:8000/ai/summarize",
    json={"content": long_text, "style": "technical"}
)
result = response.json()
```

### Error Handling Best Practices
- Always check `success` field in responses
- Implement exponential backoff for retries
- Monitor `provider_used` for cost tracking
- Handle `retry_suggested` flags appropriately
- Log response times for performance monitoring

---

## 14. Performance & Scaling

### Current Capabilities
- **Concurrent requests**: Limited by worker count
- **Timeout handling**: 10-second maximum per request
- **Provider fallback**: Up to 5 providers with 2-second retry attempts
- **Memory usage**: Optimized for inference workloads

### Scaling Considerations
- Deploy with multiple workers for concurrency
- Use Redis for caching frequent summaries (future)
- Implement request queuing for high load scenarios
- Monitor provider health and availability

### Cost Optimization
- Provider selection based on performance vs cost
- Token usage tracking for budget management
- Intelligent caching for repeated requests (planned)
- Provider switching for optimal pricing

---

## 15. Troubleshooting

### Common Issues

**Service Won't Start:**
- Check environment variables in `.env`
- Verify Python version >= 3.14
- Ensure `uv` is installed (`uv --version`)
- Check port availability
- Try `uv sync` to ensure dependencies are installed

**Provider Errors:**
- Verify API keys are valid
- Check network connectivity to providers
- Monitor provider health endpoints
- Review rate limits on provider accounts

**Request Timeouts:**
- Reduce content length for large inputs
- Check provider response times
- Verify network stability
- Consider increasing timeout configuration

**Debugging Tips:**
```bash
# Check provider health
curl http://localhost:8000/health

# Test individual endpoints
curl -X POST http://localhost:8000/ai/summarize \
  -H "Content-Type: application/json" \
  -d '{"content": "test"}'

# Verify uv installation and dependencies
uv --version
uv sync
uv run python3 --version

# View service logs (if logging to file)
tail -f service.log

# Run with verbose logging
uv run python3 -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload --log-level debug
```

---

## 16. What This Is Not

* Not an AI startup pitch
* Not a monolithic backend
* Not a single-provider lock-in
* Not a replacement for developer thinking
* Not a chatbot or conversation interface

AI here is a **tool** for specific, well-defined tasks.

---

## 17. Long-Term Evolution

Planned future upgrades (without breaking existing clients):

### V1.1 - Enhanced Features
- Request caching with TTL
- Batch processing for multiple items
- Rate limiting per client
- Detailed usage analytics

### V1.2 - Intelligence Layer
- Context window management
- Embedding-based retrieval (RAG)
- Smart provider selection based on content
- Automatic summarization style detection

### V2.0 - Enterprise Features
- Budget-aware inference
- Advanced audit logging
- Multi-tenant support
- Custom model fine-tuning integration

All upgrades maintain backward compatibility with existing API contracts.

---

## 18. Final Note

This service follows old engineering wisdom:

> *Build small. Isolate risk. Make parts replaceable.*

RevUnion AI Service starts simple, breaks safely, and scales when—and only when—needed.

The service is **production-ready** with comprehensive error handling, observability, and safety measures. It's designed to be a reliable, durable component of the RevUnion platform that serves developers without disrupting core business workflows.

---

**Last Updated**: January 2026  
**Version**: 1.0.0  
**Status**: Production Ready ✅