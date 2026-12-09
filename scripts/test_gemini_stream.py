import httpx

URL = "http://127.0.0.1:8000/api/v1/chat/stream"

payload = {
    "provider": "gemini",
    "model": "gemini-3.5-flash",
    "messages": [
        {
            "role": "user",
            "content": "Explain what an API is in exactly three sentences.",
        }
    ],
    "temperature": 0.7,
    "max_tokens": 1024,
}

with httpx.stream(
    "POST",
    URL,
    json=payload,
    timeout=180,
) as response:
    print("HTTP Status:", response.status_code)
    print("Content-Type:", response.headers.get("content-type"))

    response.raise_for_status()

    for line in response.iter_lines():
        if line:
            print(line)
