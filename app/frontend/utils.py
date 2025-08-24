import json
import time

def pretty_json(obj) -> str:
    try:
        return json.dumps(obj, indent=2, ensure_ascii=False)
    except Exception:
        return str(obj)

def typewriter_stream(text: str, delay_ms: int):
    """Yield characters one-by-one so st.write_stream renders a typing effect."""
    for ch in text:
        yield ch
        if delay_ms > 0:
            time.sleep(delay_ms / 1000.0)
