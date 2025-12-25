import streamlit as st
import requests
import json
import os
import time
import uuid

# --- Configuration ---
MODEL_NAME = "gemini-2.5-flash-preview-09-2025"
BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"
MAX_RETRIES = 5
MAX_CONTEXT_MESSAGES = 12
MAX_TOKENS_ESTIMATE = 8000

# --- App / User Identification ---
appId = "default-ai-chatbot-app"
if "PY_VAR___app_id" in os.environ:
    appId = os.environ["PY_VAR___app_id"]
elif "__app_id" in globals():
    appId = globals().get("__app_id")

if "user_id" not in st.session_state:
    st.session_state.user_id = str(uuid.uuid4())

# --- API Key ---
API_KEY = st.secrets.get("GEMINI_API_KEY", "")

# --- Utilities ---
def estimate_tokens(text: str) -> int:
    return max(1, len(text) // 4)

def stream_text(text, delay=0.015):
    placeholder = st.empty()
    output = ""
    for char in text:
        output += char
        placeholder.markdown(output)
        time.sleep(delay)

# --- Persistent Storage ---
def get_storage_path():
    storage_dir = os.path.join(
        os.getcwd(),
        f"storage_{appId}",
        st.session_state.user_id
    )
    os.makedirs(storage_dir, exist_ok=True)
    return os.path.join(storage_dir, "threads.json")

def load_threads():
    try:
        with open(get_storage_path(), "r") as f:
            threads = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        threads = {}

    for t in threads.values():
        t.setdefault(
            "system_prompt",
            "You are a helpful, concise, and friendly AI assistant."
        )
    return threads

def save_threads(threads):
    with open(get_storage_path(), "w") as f:
        json.dump(threads, f, indent=4)

# --- LLM Call ---
def generate_response(messages, system_prompt):
    if not API_KEY:
        return "⚠️ GEMINI_API_KEY not set."

    recent = messages[-MAX_CONTEXT_MESSAGES:]
    contents = []

    for msg in recent:
        role = "user" if msg["role"] == "user" else "model"
        contents.append({
            "role": role,
            "parts": [{"text": msg["content"]}]
        })

    token_estimate = sum(
        estimate_tokens(p["text"])
        for c in contents
        for p in c["parts"]
    )

    if token_estimate > MAX_TOKENS_ESTIMATE:
        contents = contents[-6:]

    payload = {
        "contents": contents,
        "systemInstruction": {
            "parts": [{"text": system_prompt}]
        }
    }

    url = f"{BASE_URL}/{MODEL_NAME}:generateContent?key={API_KEY}"
    last_error = None

    for attempt in range(MAX_RETRIES):
        try:
            r = requests.post(url, json=payload, timeout=60)
            r.raise_for_status()
            data = r.json()

            candidate = data.get("candidates", [{}])[0]
            text = candidate.get("content", {}).get("parts", [{}])[0].get("text", "")

            if text:
                return text

            last_error = "Empty response"
            break

        except requests.exceptions.HTTPError as e:
            last_error = str(e)
            if r.status_code == 429 and attempt < MAX_RETRIES - 1:
                time.sleep(2 ** attempt)
            else:
                break
        except Exception as e:
            last_error = str(e)
            break

    return f"Failed after {MAX_RETRIES} attempts. {last_error}"

# --- Streamlit Setup ---
st.set_page_config(
    page_title="Context-Aware AI Chatbot",
    layout="wide",
    initial_sidebar_state="expanded"
)

if "threads" not in st.session_state:
    st.session_state.threads = load_threads()

if "current_thread_id" not in st.session_state:
    if st.session_state.threads:
        st.session_state.current_thread_id = next(iter(st.session_state.threads))
    else:
        tid = str(uuid.uuid4())
        st.session_state.threads[tid] = {
            "name": "New Chat",
            "system_prompt": "You are a helpful, concise, and friendly AI assistant.",
            "messages": []
        }
        st.session_state.current_thread_id = tid
        save_threads(st.session_state.threads)

# --- Thread Actions (rerun is OK here) ---
def switch_thread(tid):
    st.session_state.current_thread_id = tid
    st.rerun()

def create_new_thread():
    tid = str(uuid.uuid4())
    st.session_state.threads[tid] = {
        "name": f"Chat {len(st.session_state.threads) + 1}",
        "system_prompt": "You are a helpful, concise, and friendly AI assistant.",
        "messages": []
    }
    st.session_state.current_thread_id = tid
    save_threads(st.session_state.threads)
    st.rerun()

def delete_thread(tid):
    del st.session_state.threads[tid]
    save_threads(st.session_state.threads)

    if st.session_state.threads:
        st.session_state.current_thread_id = next(iter(st.session_state.threads))
    else:
        create_new_thread()

# --- Sidebar ---
with st.sidebar:
    st.title("Threads")
    st.button("➕ Start New Chat", on_click=create_new_thread, use_container_width=True)
    st.divider()

    current = st.session_state.threads[st.session_state.current_thread_id]

    name = st.text_input("Thread Name", value=current["name"], label_visibility="collapsed")
    if name != current["name"]:
        current["name"] = name
        save_threads(st.session_state.threads)

    st.subheader("AI Behavior")
    prompt = st.text_area("System Prompt", value=current["system_prompt"], height=120)
    if prompt != current["system_prompt"]:
        current["system_prompt"] = prompt
        save_threads(st.session_state.threads)

    st.subheader("Saved Threads")
    for tid, t in st.session_state.threads.items():
        c1, c2 = st.columns([4, 1])
        with c1:
            st.button(
                t["name"],
                key=f"s_{tid}",
                type="primary" if tid == st.session_state.current_thread_id else "secondary",
                use_container_width=True,
                on_click=switch_thread,
                args=(tid,)
            )
        with c2:
            st.button("🗑️", key=f"d_{tid}", on_click=delete_thread, args=(tid,))

# --- Main Chat ---
st.title(current["name"])
messages = current["messages"]

# Initial assistant message (NO rerun)
if not messages:
    messages.append({
        "role": "assistant",
        "content": "Hello! I’m your context-aware chatbot. How can I help you today?"
    })
    save_threads(st.session_state.threads)

# Render messages
for m in messages:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])

# Auto-scroll anchor
st.markdown("<div id='bottom'></div>", unsafe_allow_html=True)

def handle_submit():
    prompt = st.session_state.chat_input
    if not prompt:
        return

    messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.spinner("Thinking..."):
        response = generate_response(messages, current["system_prompt"])

    messages.append({"role": "assistant", "content": response})
    with st.chat_message("assistant"):
        stream_text(response)

    save_threads(st.session_state.threads)

    # Auto-scroll
    st.markdown(
        "<script>document.getElementById('bottom').scrollIntoView({behavior: 'smooth'});</script>",
        unsafe_allow_html=True
    )

st.chat_input("Ask me anything...", key="chat_input", on_submit=handle_submit)

    