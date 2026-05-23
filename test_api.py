import requests
import json

url = "http://localhost:8000/auth/send-code"
data = {"email": "test@example.com", "type": "register"}

response = requests.post(url, json=data)
print(f"Status: {response.status_code}")
print(f"Response: {response.json()}")
