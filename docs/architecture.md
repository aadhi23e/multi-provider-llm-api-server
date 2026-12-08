
# Architecture — Multi-Provider LLM API Server

## 1. Overview

The application uses a provider-based architecture
to support local and cloud LLM inference through
a unified HTTP API.

The initial implementation supports:

- Ollama for local inference.
- Google Gemini for cloud inference.

The architecture separates API handling, application
logic, provider integration, and configuration.

## 2. High-Level Architecture

```text
                  Client
                    |
                    v
              FastAPI API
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
          Ollama         Google
          Adapter        Adapter
             |              |
             v              v
        Ollama API      Gemini API
             |              |
             v              v
         Local LLM      Cloud LLM
```

## 3. Architectural Components

### API Layer

Responsibilities:
- Receive HTTP requests.
- Validate input.
- Select API endpoints.
- Return standardized responses.
- Handle streaming responses.

### Service Layer

Responsibilities:
- Coordinate chat operations.
- Resolve the requested provider.
- Invoke provider methods.
- Normalize application-level results.

### Provider Interface

Responsibilities:
- Define the common provider contract.
- Specify generation methods.
- Specify streaming methods.
- Specify health checks.
- Specify model discovery capabilities.

### Provider Adapters

Each adapter implements the common provider
interface using its provider-specific API or SDK.

Ollama Adapter:
- Uses HTTPX.
- Communicates with local Ollama.

Google Adapter:
- Uses the official Google Gen AI SDK.
- Communicates with Gemini.

### Provider Registry

Responsibilities:
- Register available providers.
- Resolve a provider by identifier.
- Prevent API routes from directly constructing
  provider implementations.

### Configuration

Responsibilities:
- Load environment variables.
- Configure provider URLs.
- Configure API credentials.
- Configure default models and timeouts.

## 4. Request Flow

1. Client submits a chat request.
2. FastAPI validates the request.
3. Chat service receives the validated input.
4. Provider registry resolves the requested provider.
5. Selected adapter translates the request.
6. Provider generates a response.
7. Adapter normalizes the response.
8. Chat service returns the result.
9. FastAPI sends the HTTP response.

## 5. Streaming Flow

1. Client submits a streaming request.
2. API resolves the selected provider.
3. Provider adapter starts asynchronous generation.
4. Generated chunks are yielded incrementally.
5. Chat service forwards normalized chunks.
6. FastAPI emits Server-Sent Events.
7. Client consumes the stream until completion.

## 6. Common Provider Contract

The initial interface will define operations
for:

- generate()
- stream()
- health_check()
- list_models()

Provider-specific implementations must follow
the same application-level contract.

## 7. Error Handling

Provider errors must be normalized into
application-level error categories.

Examples:

- ProviderUnavailable
- ProviderTimeout
- ProviderAuthenticationError
- ModelNotFound
- ProviderRateLimitError
- ProviderResponseError

The API layer translates these into appropriate
HTTP error responses or streaming error events.

## 8. Design Principles

- Separation of concerns.
- Dependency injection.
- Provider independence.
- Explicit provider selection.
- Asynchronous I/O.
- Consistent request and response formats.
- Testable components.
- Configuration through environment variables.

## 9. Extensibility

Future providers should be implementable by adding
a new adapter that follows the common interface.

Existing API routes and chat service logic should
not require provider-specific changes.

Automatic provider routing is outside the initial
release scope.
