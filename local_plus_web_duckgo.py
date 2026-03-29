
import requests

OLLAMA_API = "http://localhost:11434/api/chat"
def web_search(query: str):
    # This can be replaced with Google/Bing/SearXNG API
    # For demo, we'll use DuckDuckGo's API
    response = requests.get(
        "https://api.duckduckgo.com/",
        params={"q": query, "format": "json"}
    )
    data = response.json()
    return data.get("AbstractText", "No results found.")
# Define tools
tools = [
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": "Search the web for live information",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string"}
                },
                "required": ["query"]
            }
        }
    }
]
# Chat request with tools enabled


#    "model": "qwen3-coder:480b-cloud",
payload = {
    "model": "gemma3:12b",
    "messages": [
        {"role": "user", "content": "Какая сейчас дата и время в часовом поясе +3"}
    ],
    "tools": tools,
    "stream": False
}
#response = requests.post(OLLAMA_API, json=payload, stream=False)
#print(response.text)
print(web_search("дата и время в часовом поясе +3"))