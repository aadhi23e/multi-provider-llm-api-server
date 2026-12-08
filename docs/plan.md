
# Multi-Provider LLM API Server — Project Plan

## 1. Project Information

- Project Name: Multi-Provider LLM API Server
- Repository: multi-provider-llm-api-server
- Difficulty: Easy–Intermediate
- Estimated Duration: 3–5 hours
- Language: Python 3.14
- Category: AI Engineering / Backend Development
- Version: 1.0.0
- Status: In Progress

## 2. Objective

Build a unified FastAPI application that exposes
multiple Large Language Model providers through a
consistent HTTP API.

The application will support both local and cloud
inference through:

- Ollama — Local inference
- Google Gemini — Cloud inference

The goal is to understand how to integrate different
LLM providers behind a common backend interface
without coupling application logic to individual providers.

## 3. Core Features

1. Unified FastAPI application.
2. Multiple LLM provider integration.
3. Common provider interface.
4. Provider registry and selection.
5. Local inference through Ollama.
6. Cloud inference through Google Gemini.
7. Standard chat completion.
8. Asynchronous response streaming.
9. Provider availability monitoring.
10. Model discovery.
11. Normalized errors and responses.
12. Automated testing.

## 4. Technology Stack

| Technology | Responsibility |
|---|---|
| Python 3.14 | Runtime |
| FastAPI | API framework |
| Pydantic | Data validation |
| HTTPX | Ollama communication |
| Google Gen AI SDK | Gemini communication |
| Uvicorn | ASGI server |
| uv | Dependency management |
| Pytest | Automated testing |
| Ruff | Linting and formatting |

## 5. Supported Providers

### Ollama

Type: Local inference

Responsibilities:
- Connect to the local Ollama server.
- Discover available models.
- Generate chat responses.
- Stream generated output.
- Monitor provider availability.

Default URL:
http://localhost:11434

Example model:
llama3.2:3b

### Google Gemini

Type: Cloud inference

Responsibilities:
- Authenticate using an API key.
- Generate chat responses.
- Stream generated output.
- Handle API errors and rate limits.
- Monitor provider availability.

Authentication:
Google Gemini API key.

The selected model will be configurable.

## 6. Architecture

Client
  |
  v
FastAPI Application
  |
  +-- API Routes
  |
  +-- Chat Service
  |
  +-- Provider Registry
          |
          v
     Common Provider Interface
          |
          +-- Ollama Adapter
          |
          +-- Google Gemini Adapter

Each provider implements a common contract.

The API and chat service must not depend on
provider-specific SDKs or response formats.

## 7. API Design

### Health

GET /api/v1/health

Checks application availability.

GET /api/v1/providers/health

Checks availability of registered providers.

### Providers

GET /api/v1/providers

Lists registered providers.

GET /api/v1/models?provider=ollama

Lists models for the selected provider.

### Chat

POST /api/v1/chat

Generates a complete response.

POST /api/v1/chat/stream

Streams generated output using Server-Sent Events.

Provider selection is explicit in the request.

## 8. Development Phases

### Phase 01 — Repository and Documentation
- Create GitHub repository.
- Initialize Git.
- Write README.
- Define project scope.
- Document architecture and development plan.

### Phase 02 — Environment and Dependencies
- Configure Python environment.
- Install and configure uv.
- Create pyproject.toml.
- Configure dependencies.
- Set up Ruff and Pytest.
- Create environment configuration.

### Phase 03 — FastAPI Foundation
- Create src-based application structure.
- Configure FastAPI.
- Implement application lifespan.
- Configure API routers.
- Add centralized configuration.

### Phase 04 — Provider Abstraction
- Define common provider interface.
- Define normalized request and response types.
- Implement provider registry.
- Establish common error handling contracts.

### Phase 05 — Ollama Integration
- Implement Ollama adapter.
- Configure asynchronous HTTP client.
- Implement model discovery.
- Implement normal generation.
- Implement streaming generation.

### Phase 06 — Google Gemini Integration
- Integrate Google Gen AI SDK.
- Configure API key authentication.
- Implement model discovery.
- Implement normal generation.
- Implement streaming generation.

### Phase 07 — Unified Chat API
- Create request and response schemas.
- Implement provider selection.
- Connect API routes to chat service.
- Normalize provider responses.

### Phase 08 — Unified Streaming
- Implement asynchronous streaming.
- Add Server-Sent Events.
- Normalize streaming events.
- Handle stream interruptions.
- Support client disconnection.

### Phase 09 — Health and Error Handling
- Monitor provider availability.
- Handle offline Ollama.
- Handle Gemini API failures.
- Handle connection timeouts.
- Handle authentication and rate-limit errors.
- Normalize API errors.

### Phase 10 — Testing and Quality
- Unit tests for provider adapters.
- Provider registry tests.
- Chat API tests.
- Streaming tests.
- Error handling tests.
- Ruff checks.
- Full automated test suite.

### Phase 11 — Documentation
- Complete README.
- Complete architecture documentation.
- Add installation instructions.
- Add environment configuration examples.
- Add API usage examples.
- Update project summary.

### Phase 12 — Release
- Final code review.
- Run all automated tests.
- Verify both providers.
- Clean repository.
- Create v1.0.0 Git tag.
- Publish GitHub release.

## 9. Testing Strategy

Unit tests:
- Provider registry.
- Provider response normalization.
- Error translation.
- Chat service.
- Configuration.

API tests:
- Application health.
- Provider listing.
- Model discovery.
- Chat completion.
- Streaming responses.
- Invalid requests.

Integration tests:
- Actual Ollama connectivity.
- Actual Gemini connectivity.
- Local model generation.
- Cloud model generation.
- Streaming from both providers.

Automated tests should not require real provider
credentials or running inference servers.

Mock external provider communication for normal
automated testing. Real provider integration tests
will be separate.

## 10. Project Scope

Included:
- Ollama local provider.
- Google Gemini cloud provider.
- Common provider interface.
- Provider registry.
- Unified chat API.
- Streaming.
- Model discovery.
- Provider health monitoring.
- Error handling.
- Automated tests.

Not included:
- Authentication for API clients.
- User management.
- Conversation database.
- RAG.
- Tool calling.
- Automatic model routing.
- Load balancing.
- Multi-user infrastructure.
- Frontend application.
- Production deployment infrastructure.

## 11. Learning Outcomes

- Multi-provider LLM integration.
- Local and cloud inference.
- Provider abstraction.
- Adapter design pattern.
- Registry pattern.
- Async Python.
- FastAPI application architecture.
- HTTP client management.
- Server-Sent Events.
- Error normalization.
- Dependency injection.
- Automated testing.
- Git release management.

## 12. Definition of Done

The project is complete when:

- FastAPI starts independently of providers.
- Ollama integration works.
- Google Gemini integration works.
- Both providers use the common interface.
- The client can select its provider.
- Normal chat generation works.
- Streaming works with both providers.
- Provider availability is reported correctly.
- Errors are handled consistently.
- Automated tests pass.
- Documentation is complete.
- GitHub release v1.0.0 is published.
