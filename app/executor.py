import os, yaml, httpx, traceback, sys
from pathlib import Path
from tenacity import retry, stop_after_attempt, wait_exponential

config_path = Path(__file__).parent.parent / "config.yaml"
with open(config_path) as f:
    config = yaml.safe_load(f)

def _get_params(model_key: str):
    model_cfg = config["models"].get(model_key)
    if not model_cfg:
        raise ValueError(f"Unknown model: {model_key}")
    provider = config["providers"][model_cfg["provider"]]
    return model_cfg, provider

@retry(
    stop=stop_after_attempt(config["retry"]["max_attempts"]),
    wait=wait_exponential(multiplier=1, min=2, max=30),
)
async def call_model(model_key: str, messages: list, **kwargs):
    model_cfg, provider = _get_params(model_key)
    
    if provider["type"] in ("ollama", "llama_cpp"):
        url = provider["base_url"].rstrip("/") + "/v1/chat/completions"
        payload = {"model": model_cfg["model_id"], "messages": messages}
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(10.0, connect=5.0)) as client:
                resp = await client.post(url, json=payload)
                resp.raise_for_status()
                data = resp.json()
                return data["choices"][0]["message"]["content"]
        except Exception as e:
            print(f"ERROR in httpx call to {url}: {e}", file=sys.stderr)
            traceback.print_exc()
            raise
    else:
        import litellm
        try:
            if provider["type"] == "openrouter":
                litellm_model = f"openrouter/{model_cfg['model_id']}"
                api_key = os.getenv(provider.get("api_key_env", ""), "")
            else:
                litellm_model = f"openai/{model_cfg['model_id']}"
                api_key = os.getenv(provider.get("api_key_env", ""), "")
            
            response = await litellm.acompletion(
                model=litellm_model,
                messages=messages,
                api_base=provider["base_url"],
                api_key=api_key,
                timeout=30,
                **kwargs,
            )
            return response.choices[0].message.content
        except Exception as e:
            print(f"ERROR in LiteLLM call: {e}", file=sys.stderr)
            traceback.print_exc()
            raise
