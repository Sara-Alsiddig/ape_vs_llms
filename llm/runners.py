import anthropic
import openai
import time
import os

# All calls go through the University of Potsdam GPT.UP proxy (LiteLLM, models served via Azure).
# Earlier runs (No1-No4, before Dec 2026) called the Anthropic and OpenAI APIs directly.
PROXY_URL = "https://llm.ki.k8s.rz.uni-potsdam.de"
CLAUDE_MODEL = "microsoft/claude-opus-5-5"
CLAUDE_EFFORT = "medium"
CLAUDE_MAX_TOKENS = 20000  

OPENAI_MODEL = "microsoft/gpt-6-astra" 
OPENAI_EFFORT = "medium"
OPENAI_MAX_TOKENS = 20000  

claude_client = anthropic.Anthropic(base_url=PROXY_URL, api_key=os.environ["UP_API_KEY"])
openai_client = openai.OpenAI(base_url=PROXY_URL, api_key=os.environ["UP_API_KEY"])

def call_claude(prompt):
    start = time.perf_counter()
    raw = claude_client.messages.with_raw_response.create(
        model=CLAUDE_MODEL,
        max_tokens=CLAUDE_MAX_TOKENS,
        output_config={"effort": CLAUDE_EFFORT},
        messages=[{"role": "user", "content": prompt}],
    )
    response = raw.parse()
    text = next((block.text for block in response.content if block.type == "text"), "")
    meta = {
        "model": response.model,
        "stop_reason": response.stop_reason,
        "usage": response.usage.model_dump(),
        "seconds": round(time.perf_counter() - start, 2),
        "proxy_cost_usd": raw.headers.get("x-litellm-response-cost"),
    }
    return text, meta

def call_chatgpt(prompt):
    start = time.perf_counter()
    raw = openai_client.responses.with_raw_response.create(
        model=OPENAI_MODEL,
        max_output_tokens=OPENAI_MAX_TOKENS,
        input=[{"role": "user", "content": prompt}],
        reasoning={"effort": OPENAI_EFFORT, "mode": "standard", "summary": "auto"},
        text={"format": {"type": "text"}, "verbosity": "medium"},
    )
    response = raw.parse()
    meta = {
        "model": response.model,
        "status": response.status,
        "usage": response.usage.model_dump(),
        "seconds": round(time.perf_counter() - start, 2),
        "proxy_cost_usd": raw.headers.get("x-litellm-response-cost"),
    }
    return response.output_text, meta

