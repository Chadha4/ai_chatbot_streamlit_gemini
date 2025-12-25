# Context-Aware AI Chatbot (Gemini + Streamlit)

A lightweight, context-aware conversational AI chatbot built with Streamlit and Google Gemini.
The app supports multi-threaded conversations, persistent memory, and customizable system prompts, with a clean interface.

## Features
- Chat-style interface using st.chat_message
- Context-aware responses with bounded conversation history
- Multiple chat threads (create, switch, delete)
- Persistent storage (conversation history saved locally per user)
- Custom system prompt per thread
- Secure API key handling via Streamlit secrets
## Tech Stack
- Python
- Streamlit
- Google Gemini API
- JSON-based local storage
## Getting Started
1. Clone the repository
 ```bash
git clone https://github.com/Chadha4/ai_chatbot_streamlit_gemini.git
cd ai-chatbot
```
2. Install dependencies
```bash
pip install streamlit requests
```
3. Set up your Gemini API key
   ### Create the file:
```
.streamlit/secrets.toml
```
  ### Add:
```toml
GEMINI_API_KEY = "your_gemini_api_key_here"
```
4. Run the app
```bash
streamlit run chatbot_app.py
```
## Project Structure
```
ai_chatbot/
├── chatbot_app.py
├── storage_<app_id>/
│   └── <user_id>/
│       └── threads.json
├── .streamlit/
│   └── secrets.toml
└── README.md
```
## How Context Works
The application sends only the most recent messages to the model to limit token usage while preserving full conversation history locally per thread.
## Data Storage
Conversation threads and messages are stored locally in JSON files, organized per user and per application instance.
