from google import genai
from google.genai import types

API_KEY = "AIzaSyApqADVCJu2x8UthrOMloeyHNjCjqroq7I"
MODEL = "gemini-2.5-flash"

try:
    client = genai.Client(api_key=API_KEY)
    response = client.models.generate_content(
        model=MODEL,
        contents="Say hello",
        config=types.GenerateContentConfig(max_output_tokens=50),
    )
    print("✅ API Key works!")
    print(f"Response: {response.text}")
except Exception as e:
    print(f"❌ Error: {e}")
