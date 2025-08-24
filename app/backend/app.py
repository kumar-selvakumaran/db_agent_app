from fastapi import FastAPI
from langchain_core.runnables import Runnable
from pathlib import Path
from langchain_core.messages import (
    BaseMessage,
    AIMessage,
    ToolMessage,
    SystemMessage,
    HumanMessage
)
import functools
from typing import (
    AsyncGenerator,
    Generator,
    Sequence
)

import json
import os
from pydantic import BaseModel, SecretStr

from fastapi.responses import StreamingResponse

class Prompt(BaseModel):
    prompt:str

class ApiKey(BaseModel):
    val: str
    
app = FastAPI(name='agent_backend')

@functools.lru_cache(maxsize=1)
def get_agent() -> Runnable:
    from minimal_db_agent.core.model import make_text_generation_model_open_router # type: ignore #
    from minimal_db_agent.core.agent import get_react_agent # type: ignore #
    from minimal_db_agent.core.tools import QueryDatabase # type: ignore #
    from langchain_core.language_models import LanguageModelLike
    import sqlalchemy
    
    llm : LanguageModelLike = make_text_generation_model_open_router(
        model_id='z-ai/glm-4.5-air:free' # BEST !!!!
        # model_id='deepseek/deepseek-chat-v3-0324:free'
        # model_id='qwen/qwen3-coder:free'
    )
    
    db_url = Path(__file__).parent.resolve() / 'data' / 'db.sqlite' 
    engine = sqlalchemy.create_engine(f'sqlite:///{db_url}')    
    
    with engine.connect() as conn: 
        result = conn.execute(sqlalchemy.text("SELECT 1"))     
        assert result.fetchall()[0][0] == 1, "DB connection is faulty, check link."
        
    tools = [QueryDatabase(engine=engine)]
    
    agent = get_react_agent(
        llm=llm,
        tools=tools
    )
    
    return agent
    


@app.post('/open-router-key')
def get_openai_key(
    api_key: ApiKey
):
    api_key_str = api_key.val
    print(f"\n got api key str : {api_key_str}\n")
    
    os.environ['OPENROUTER_API_KEY'] = api_key_str
    
def stream_agent_updates(
    agent: Runnable,
    messages: Sequence[BaseMessage],
) -> Generator[str, None, None]:
    """
    Streams response dicts of the following form:
    {
        'text' : // llm text response,
        'tool_calls' : //tool calls made by llm as a json string
        'tool_response' : // response from tool calls as a json string
    }
    
    Args:
        1. agent: the agent
        2. messages: list containing the user message and the system prompt.
    """
    for chunk in agent.stream(
        {"messages": list(messages)},
        stream_mode="updates",
    ):
        message_type, responses = zip(*chunk.items())
        
        response_dict : dict = {}
        
        for response in responses: #type:ignore
            for message in response['messages']:
                # Fresh dict per emission
                payload = {}
                
                message.pretty_print()
                
                if isinstance(message, AIMessage):
                    payload["text"] = message.content
                    # Avoid non-serializable objects if present
                    tool_calls = message.additional_kwargs.get("tool_calls")
                    if tool_calls is not None:
                        # If these are Pydantic models, ensure dicts
                        # Otherwise they may already be dicts and this is a no-op
                        try:
                            payload["tool_calls"] = [
                                tc.model_dump() if hasattr(tc, "model_dump") else tc
                                for tc in tool_calls
                            ]
                        except Exception:
                            payload["tool_calls"] = tool_calls

                elif isinstance(message, ToolMessage):
                    # Get dict, not pre-JSON-encoded string to avoid backslashes
                    if hasattr(message, "model_dump"):
                        payload["tool_response"] = message.model_dump()
                    else:
                        # Fallback: best-effort dict
                        payload["tool_response"] = json.loads(message.model_dump_json())

                else:
                    raise TypeError('Unknown message type encountered')

                # Emit NDJSON line (newline-terminated)
                yield json.dumps(payload, ensure_ascii=True) + "\n"
                
@app.post('/stream')
async def stream_agent_response(
    prompt: Prompt
) -> StreamingResponse:
    with open('./minimal_db_agent/core/system_prompt.txt') as rf:
        system_prompt = SystemMessage(content=rf.read())
    user_prompt = HumanMessage(content=prompt.prompt)
    messages = [system_prompt, user_prompt]
    
    agent = get_agent()
    
    return StreamingResponse(
        stream_agent_updates(agent=agent, messages=messages),
        media_type="application/x-ndjson",  # important
        headers={ # streaming best practices
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        },
    )
    
@app.get('/health')
def healthcheck():
    return {"status" : "ok"}