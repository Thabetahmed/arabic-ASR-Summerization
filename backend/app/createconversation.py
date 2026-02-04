import requests

BASE_URL = "http://localhost:8000"  # or wherever your FastAPI server is running
API_PREFIX = "/api/conversations"

# Create a test conversation
response = requests.post(
    f"{BASE_URL}{API_PREFIX}/",
    json={"title": "Test Conversation for Summarizer"}
)

data = response.json()
conversation_id = data["id"]
print(f"Created conversation with id: {conversation_id}")
