
# Multi-Provider LLM API Server

**One API. Multiple inference providers. Local and cloud intelligence.**

A unified FastAPI server for interacting with local and
cloud-hosted Large Language Models through a consistent
API.

The project integrates Ollama for local inference and
Google Gemini for cloud inference, with asynchronous
generation, streaming, and provider health monitoring.

![Python](https://img.shields.io/badge/Python-3.14-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688)
![Providers](https://img.shields.io/badge/Providers-2-purple)
![License](https://img.shields.io/badge/License-MIT-green)
![Status](https://img.shields.io/badge/Status-In%20Development-orange)

## Overview

Different LLM providers expose different APIs, request
formats, response structures, and authentication methods.

This project solves that integration problem by providing
a common interface for multiple inference providers.

Applications can interact with different models through
one consistent backend API without directly managing
provider-specific implementations.

## Supported Providers

| Provider | Type | Integration |
|---|---|---|
| Ollama | Local | Native REST API |
| Google Gemini | Cloud | Google Gen AI SDK |

## Features

- Local LLM inference through Ollama.
- Cloud inference through Google Gemini.
- Unified REST API.
- Provider abstraction.
- Provider registry.
- Asynchronous communication.
- Chat completion.
- Server-Sent Events streaming.
- Model discovery.
- Provider health monitoring.
- Standardized error handling.
- Automated testing.

## Architecture

```text
                 Client
                   |
                   v
                FastAPI
                   |
                   v
              Chat Service
                   |
                   v
            Provider Registry
                   |
                   v
        Common Provider Interface
               /       \
              /         \
             v           v
          Ollama       Google
          Adapter      Adapter
             |            |
             v            v
         Local LLM    Gemini API
```

## Technology Stack

- Python 3.14
- FastAPI
- Pydantic
- HTTPX
- Google Gen AI SDK
- Uvicorn
- uv
- Pytest
- Ruff

## Prerequisites

- Python 3.14
- uv
- Ollama installed locally
- At least one Ollama model downloaded
- Google Gemini API key

## Installation

Installation and environment setup instructions
will be added during implementation.

## Configuration

Provider configuration will be managed using
environment variables.

See `.env.example` for configuration options.

## API Reference

Planned endpoints:

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/v1/health` | Application health |
| GET | `/api/v1/providers` | Registered providers |
| GET | `/api/v1/providers/health` | Provider health |
| GET | `/api/v1/models` | Provider model discovery |
| POST | `/api/v1/chat` | Chat completion |
| POST | `/api/v1/chat/stream` | Streaming chat |

Interactive API documentation will be available
through FastAPI Swagger UI.

## Project Structure

```text
docs/       Project documentation
src/        Application source code
tests/      Automated tests
```

## Development

The project follows a provider-based architecture.

New providers should be implementable through the
common provider interface without rewriting existing
API routes or chat service logic.

## Testing

Pytest will be used for automated testing.

External provider communication will be mocked
for normal automated tests.

Separate integration tests will verify actual
Ollama and Gemini connectivity.

## Learning Outcomes

- Local and cloud LLM integration.
- Provider abstraction.
- Adapter and Registry design patterns.
- Asynchronous Python.
- FastAPI architecture.
- API streaming.
- Error handling.
- Automated testing.

## Project Scope

The initial release supports Ollama and Google Gemini.

Authentication, conversation databases, RAG,
tool calling, automatic model routing, and additional
providers are outside the initial release scope.

## Documentation

- [Project Plan](docs/plan.md)
- [Architecture](docs/architecture.md)
- [Project Summary](docs/project-summary.md)

## License

This project is licensed under the MIT License.
See [LICENSE](LICENSE) for details.
