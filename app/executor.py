import os
import sys
import yaml
import httpx
import traceback
from pathlib import Path
from tenacity import retry, stop_after_attempt, wait_exponential

from . import validator

# Загрузка конфига
config_path = Path(__file__).parent.parent / "config.yaml"
with open(config_path) as f:
    config = yaml.safe_load(f)


def _get_params(model_key: str):
    """Извлекает конфигурацию модели и провайдера по ключу."""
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
    """Вызов LLM через httpx (локально) или litellm (облако)."""
    model_cfg, provider = _get_params(model_key)

    if provider["type"] in ("ollama", "llama_cpp"):
        url = provider["base_url"].rstrip("/") + "/v1/chat/completions"
        payload = {"model": model_cfg["model_id"], "messages": messages}
        try:
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(10.0, connect=5.0)
            ) as client:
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


async def generate_and_refine(
    model_key: str,
    artifact_type: str,
    messages: list,
    config: dict
) -> tuple[str, str]:
    """
    Генерация артефакта с циклом валидации и исправления.
    Возвращает (контент, использованная_модель).
    """
    max_attempts = config["routing"].get("max_local_repair_attempts", 2) + 1
    current_model = model_key
    content = None

    for attempt in range(1, max_attempts + 1):
        print(
            f"[AGENT] Attempt {attempt}/{max_attempts} with model {current_model}",
            flush=True,
        )
        try:
            content = await call_model(current_model, messages)
        except Exception as e:
            print(f"[AGENT] Model call failed: {e}", flush=True)
            # Если локальная модель недоступна, эскалируем
            if current_model.startswith("llama/"):
                current_model = config["roles"]["cloud"]["cheap"]
                print(f"[AGENT] Escalating to {current_model}", flush=True)
                continue
            else:
                raise

        # Пропускаем валидацию, если нет валидатора
        val_func = validator.VALIDATORS.get(artifact_type)
        if val_func is None:
            print("[AGENT] No validator for this artifact type, returning as is.", flush=True)
            return content, current_model

        success, error_msg = val_func(content)
        if success:
            print("[AGENT] Validation passed.", flush=True)
            return content, current_model

        print(f"[AGENT] Validation FAILED: {error_msg[:200]}...", flush=True)

        if attempt < max_attempts:
            correction_prompt = {
                "role": "user",
                "content": (
                    f"Предыдущий результат содержит ошибки валидации:\n{error_msg}\n"
                    "Пожалуйста, исправь код и выдай итоговый вариант без лишних комментариев."
                ),
            }
            messages.append({"role": "assistant", "content": content})
            messages.append(correction_prompt)
        else:
            # Последняя попытка: если локальная модель не справилась, эскалируем
            if current_model.startswith("llama/"):
                current_model = config["roles"]["cloud"]["cheap"]
                print(f"[AGENT] Local failed, escalating to {current_model}", flush=True)
                messages = [messages[0]]  # сброс до исходного запроса
                continue
            print("[AGENT] Max attempts exhausted, returning last result.", flush=True)
            return content, current_model

    # Если цикл завершился (теоретически не должен), возвращаем что есть
    return content, current_model
