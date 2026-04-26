# DocPal Backend

A production-ready backend service for **DocPal**, an FDA-backed medical intelligence assistant designed to provide safe, structured, and evidence-based drug information using LLM orchestration and retrieval-augmented workflows.

## Overview

The backend powers the intelligence layer of DocPal by combining:

- **FastAPI** for high-performance API serving
- **LangGraph** for deterministic orchestration
- **OpenFDA API** as the medical knowledge source
- **LLM prompt engineering** for structured medical responses
- **Observability hooks** for monitoring and debugging

The system is intentionally scoped for **drug information only**, prioritizing safety, explainability, and grounded responses.

## Core Features

- Drug question answering
- Drug comparison workflows
- Follow-up contextual responses
- FDA-grounded retrieval
- Structured markdown/table outputs
- Session-aware orchestration
- Logging and tracing integration
- Production-ready deployment support

## System Architecture

```text
Client / Frontend
       -> FastAPI REST API
       -> LangGraph Orchestration Engine
       -> Intent Classification / QA / Compare / Follow-up / Response Formatter
       -> OpenFDA Retrieval Layer
       -> LLM Formatting Layer
```

## Repository Structure

```text
.
├── Dockerfile
├── pyproject.toml
├── README.md
├── requirements.txt
├── app/
│   ├── __init__.py
│   ├── main.py
│   └── agents/
│       ├── __init__.py
│       ├── graph.py
│       ├── nodes.py
│       ├── schemas.py
│       └── state.py
├── api/
│   ├── __init__.py
│   └── routes.py
├── core/
│   ├── llm.py
│   ├── observability.py
│   └── prompts.py
└── services/
       ├── __init__.py
       └── openfda.py
```

## Installation

### 1. Clone Repository

```bash
git clone <repository-url>
cd docpal-backend
```

### 2. Create Virtual Environment

```bash
python -m venv .venv
source .venv/bin/activate
```

Windows:

```powershell
.venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

## Environment Variables

Create a `.env` file:

```env
OPENAI_API_KEY=your_openai_key
OPENFDA_BASE_URL=https://api.fda.gov
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=your_langsmith_key
LANGCHAIN_PROJECT=docpal
```

Optional:

```env
LOG_LEVEL=INFO
ENVIRONMENT=production
```

## Running the Backend

### Local Development

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

API base URL:

```text
http://localhost:8000
```

## API Documentation

Swagger UI:

```text
http://localhost:8000/docs
```

OpenAPI schema:

```text
http://localhost:8000/openapi.json
```

## API Endpoints

### Health Check

`GET /api/health`

Returns system readiness.

Response:

```json
{
       "status": "healthy",
       "service": "docpal-backend"
}
```

### Chat Endpoint

`POST /api/chat`

Processes medical drug-related prompts.

Request:

```json
{
       "message": "Compare aspirin and ibuprofen",
       "session_id": "abc123"
}
```

Response:

```json
{
       "response": "Structured markdown response...",
       "intent": "compare",
       "session_id": "abc123"
}
```

## LangGraph Workflow

DocPal uses deterministic orchestration.

```text
User Input
       -> Intent Classifier
       -> QA Node | Compare Node | Follow-up Node
       -> Response Formatter
       -> Output
```

Supported intents:

- `qa`
- `compare`
- `follow_up`
- `invalid`

## Prompt Engineering

Prompting is separated into:

- System prompts
- Task prompts
- Formatting prompts

Rules enforced:

- FDA-only grounding
- No hallucinations
- No diagnosis generation
- Structured outputs

## Observability

Integrated with:

- LangSmith tracing
- Structured logging
- Request lifecycle hooks

Example startup logs:

```text
LangSmith tracing enabled.
Observability initialized.
DocPal API started successfully.
```

## Testing

Run tests:

```bash
pytest
```

Test coverage areas:

- Intent routing
- FDA retrieval parsing
- Prompt formatting
- API responses
- Integration workflows

## Docker Deployment

Build image:

```bash
docker build -t docpal-backend .
```

Run container:

```bash
docker run -p 8000:8000 --env-file .env docpal-backend
```

## AWS App Runner Deployment

Recommended for production.

Requirements:

- Push image to ECR
- Configure environment variables
- Expose port `8000`

Health check path:

`/api/health`

## Error Handling Strategy

Safe fallback messages for:

- Unsupported requests
- Unavailable FDA data
- LLM formatting failures
- External API issues

This ensures graceful degradation.

## Security and Safety

- No medical diagnosis
- No treatment prescriptions
- No unsupported claims
- FDA-backed responses only

This minimizes harm and legal exposure.

## Design Philosophy

DocPal prioritizes safety, structure, and determinism over open-ended generation.

The backend is engineered as a constrained medical assistant rather than a general chatbot.

## Future Improvements

- Semantic FDA document search
- Caching layer
- Multilingual support
- Clinician dashboard
- Analytics pipeline

## Contribution Guidelines

- Create a feature branch
- Add tests
- Maintain type safety
- Preserve prompt safeguards

## License

Internal / Academic Capstone Use

## Final Notes

DocPal Backend is a production-grade AI orchestration system built for healthcare-aligned conversational intelligence.

It demonstrates:

- Real-world API integration
- Safe prompt engineering
- Deterministic agent workflows
- Cloud-native deployment readiness