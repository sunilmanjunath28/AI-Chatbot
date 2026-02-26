from flask import Flask, request, jsonify, Response, stream_with_context
from flask_cors import CORS
from google import genai
from google.genai import types
import json
import time

app = Flask(__name__, static_folder='.', static_url_path='')
CORS(app)

API_KEY = "AIzaSyApqADVCJu2x8UthrOMloeyHNjCjqroq7I"
MODEL = "gemini-2.5-flash"

SYSTEM_INSTRUCTION = (
    "You are a helpful, friendly, and knowledgeable AI assistant. "
    "Provide clear, concise, and accurate responses. "
    "If you're unsure about something, say so honestly."
)

# Store chat sessions
sessions = {}

class GeminiChatbot:
    def __init__(self):
        self.client = genai.Client(api_key=API_KEY)
        self.history = []
        self.config = types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION,
            temperature=0.7,
            top_p=0.95,
            top_k=40,
            max_output_tokens=2048,
        )

    def send_message_stream(self, user_input, max_retries=3):
        self.history.append(
            types.Content(
                role="user",
                parts=[types.Part.from_text(text=user_input)],
            )
        )

        for attempt in range(max_retries):
            try:
                stream = self.client.models.generate_content_stream(
                    model=MODEL,
                    contents=self.history,
                    config=self.config,
                )

                full_reply = ""
                for chunk in stream:
                    if chunk.text:
                        full_reply += chunk.text
                        yield chunk.text

                self.history.append(
                    types.Content(
                        role="model",
                        parts=[types.Part.from_text(text=full_reply)],
                    )
                )
                return

            except Exception as e:
                error_str = str(e)
                if "429" in error_str or "RESOURCE_EXHAUSTED" in error_str:
                    if attempt < max_retries - 1:
                        wait_time = (2 ** attempt) * 5
                        yield f"⚠️ Rate limit hit. Retrying in {wait_time} seconds..."
                        time.sleep(wait_time)
                    else:
                        self.history.pop()
                        yield "\n\n⚠️ Rate limit exceeded. Your API key quota is exhausted. Please:\n1. Wait a few minutes and try again\n2. Check your limits at https://aistudio.google.com/app/apikey\n3. Generate a new API key if needed"
                        return
                elif "401" in error_str or "UNAUTHENTICATED" in error_str:
                    self.history.pop()
                    yield "⚠️ Invalid API key. Please update your API key in api.py"
                    return
                else:
                    self.history.pop()
                    yield f"⚠️ Error: {error_str}"
                    return

    def reset(self):
        self.history.clear()

@app.route('/api/chat', methods=['POST'])
def chat():
    data = request.json
    message = data.get('message', '')
    session_id = data.get('session_id', 'default')
    
    print(f"Received message: {message}")
    
    if session_id not in sessions:
        sessions[session_id] = GeminiChatbot()
    
    bot = sessions[session_id]
    
    def generate():
        try:
            for chunk in bot.send_message_stream(message):
                yield f"data: {json.dumps({'text': chunk})}\n\n"
        except Exception as e:
            print(f"Error in generate: {e}")
            yield f"data: {json.dumps({'text': f'Error: {str(e)}'})}\n\n"
    
    return Response(stream_with_context(generate()), mimetype='text/event-stream')

@app.route('/api/reset', methods=['POST'])
def reset():
    data = request.json
    session_id = data.get('session_id', 'default')
    
    if session_id in sessions:
        sessions[session_id].reset()
    
    return jsonify({'status': 'success'})

@app.route('/api/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok', 'model': MODEL})

@app.route('/')
def index():
    return app.send_static_file('index.html')

if __name__ == '__main__':
    app.run(debug=True, port=5000)
