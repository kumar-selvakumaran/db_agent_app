# app.py
import json
import requests
import streamlit as st
from server import (
    post_key_if_provided,
    stream_chat
)

from utils import (
    pretty_json,
    typewriter_stream
)

# ---------------- App config ----------------
st.set_page_config(page_title="Database Assistant", page_icon="🗃️", layout="wide")
st.title("🗃️ Database Assistant")
st.markdown("Let me know if you have any questions about the database.")



# ====================== UI Sections ======================
def get_server_config():
    with st.sidebar:
        st.subheader("Server")
        base_url = st.text_input("Base URL", value="http://localhost:8000")
        key_endpoint = st.text_input("Key Endpoint", value="/open-router-key")
        stream_endpoint = st.text_input("Stream Endpoint", value="/stream")
        api_key = st.text_input("OpenRouter Key", type="password", value="")
        timeout = st.number_input("Request timeout (seconds)", min_value=5, value=300, step=5)

        st.markdown("---")
        st.subheader("Typing")
        typing_delay_ms = st.slider("Typing delay per char (ms)", 0, 15, 2)

    return {
        "base_url": base_url,
        "key_endpoint": key_endpoint,
        "stream_endpoint": stream_endpoint,
        "api_key": api_key,
        "timeout": int(timeout),
        "typing_delay_ms": int(typing_delay_ms),
    }

def init_session_state():
    if "messages" not in st.session_state:
        st.session_state.messages = []   # list of {"role": "user"|"assistant", "content": str}
    if "last_tool_calls" not in st.session_state:
        st.session_state.last_tool_calls = None
    if "last_tool_response" not in st.session_state:
        st.session_state.last_tool_response = None

def render_history():
    for m in st.session_state.messages:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])

def render_controls():
    cols = st.columns([1, 1, 3])
    with cols[0]:
        if st.button("🧹 Clear chat"):
            st.session_state.messages = []
            st.session_state.last_tool_calls = None
            st.session_state.last_tool_response = None
            st.rerun()

def handle_user_prompt(user_prompt: str, cfg: dict):
    # Show user message + store
    with st.chat_message("user"):
        st.markdown(user_prompt)
    st.session_state.messages.append({"role": "user", "content": user_prompt})

    # Assistant bubble with strict order:
    # [TOP] spinner  ->  [MIDDLE] text (temporary per 'text' obj)  ->  [BOTTOM] tools
    with st.chat_message("assistant"):
        spinner_ph = st.empty()     
        live_text_ph = st.empty()   
        tools_container_ph = st.empty()

        latest_step_text = ""   # final pinned message uses ONLY the latest step's text
        error_msg = None

        with spinner_ph.container():
            with st.spinner("Thinking…"):
                try:
                    # Optional key post
                    try:
                        post_key_if_provided(cfg["api_key"], cfg["base_url"], cfg["key_endpoint"], cfg["timeout"])
                    except requests.RequestException as e_key:
                        st.info(f"Note: failed to post key ({e_key}). Continuing…")

                    # Live tools
                    with tools_container_ph.container():
                        with st.expander("📦 Tools (live — latest snapshot)", expanded=True):
                            tool_calls_ph = st.empty()
                            tool_resp_ph = st.empty()

                        # Start streaming
                        with stream_chat(cfg["base_url"], cfg["stream_endpoint"], user_prompt, cfg["timeout"]) as r:
                            r.raise_for_status()
                            for raw_line in r.iter_lines(decode_unicode=True):
                                if not raw_line:
                                    continue

                                # Each line should be one JSON object (NDJSON)
                                try:
                                    obj = json.loads(raw_line)
                                except json.JSONDecodeError:
                                    # Show raw line for diagnostics in the text area
                                    live_text_ph.code(raw_line)
                                    continue

                                # ---- TEXT: refresh per 'text' object ----
                                if "text" in obj:
                                    latest_step_text = (obj.get("text") or "")
                                    live_text_ph.empty()
                                    live_text_ph.write_stream(
                                        typewriter_stream(latest_step_text, cfg["typing_delay_ms"])
                                    )

                                # ---- TOOLS: visible during spinner, always below text ----
                                if "tool_calls" in obj:
                                    st.session_state.last_tool_calls = obj["tool_calls"]
                                    tool_calls_ph.code(pretty_json(obj["tool_calls"]), language="json")

                                if "tool_response" in obj:
                                    st.session_state.last_tool_response = obj["tool_response"]
                                    tr = obj["tool_response"]
                                    tool_resp_ph.code(
                                        tr if isinstance(tr, str) else pretty_json(tr),
                                        language=None if isinstance(tr, str) else "json",
                                    )

                except requests.RequestException as e:
                    error_msg = str(e)

        # Remove spinner + live text
        spinner_ph.empty()

        # Finalize assistant message
        if error_msg:
            st.error(f"Request failed: {error_msg}")
            final_text = "(no response due to error)"
        else:
            final_text = latest_step_text.strip() if latest_step_text.strip() else "(no text received)"

    # Store assistant final message to history
    st.session_state.messages.append({"role": "assistant", "content": final_text})


# ====================== Main ======================
def main():
    cfg = get_server_config()
    init_session_state()
    render_history()
    render_controls()

    user_prompt = st.chat_input("Type your message…")
    if user_prompt:
        handle_user_prompt(user_prompt, cfg)

if __name__ == "__main__":
    main()
