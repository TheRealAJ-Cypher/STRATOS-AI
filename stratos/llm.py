import inspect
import json
import logging
import re
from langchain_ollama import ChatOllama
from stratos.config import settings

logger = logging.getLogger(__name__)


class LocalLLM:
    def __init__(self):
        base_kwargs = {
            "model": settings.ollama_model,
            "base_url": settings.ollama_base_url,
            "temperature": settings.ollama_temperature,
            "num_ctx": 8192,       # Prevents RAM/VRAM overflow on large scraped contexts
            "num_predict": 1200,   # Caps max output tokens so a single agent cannot loop forever
            "timeout": 45,         # Hard 45s timeout per agent call
        }

        # Disable Qwen3 <think> blocks if supported by installed langchain_ollama version
        sig = inspect.signature(ChatOllama.__init__)
        if "reasoning" in sig.parameters and "qwen3" in settings.ollama_model.lower():
            base_kwargs["reasoning"] = False

        self.client = ChatOllama(**base_kwargs)
        self.json_client = ChatOllama(**base_kwargs, format="json")

    def _build_messages(self, system: str, user: str) -> list[tuple[str, str]]:
        # Appending /no_think ensures Qwen3 skips verbose reasoning even on older langchain_ollama builds
        sys_prompt = system
        if "qwen3" in settings.ollama_model.lower() and "/no_think" not in sys_prompt:
            sys_prompt = f"{system}\n/no_think"
        return [("system", sys_prompt), ("human", user)]

    def text(self, system: str, user: str) -> str:
        try:
            response = self.client.invoke(self._build_messages(system, user))
            content = str(response.content)
            # Strip any residual <think>...</think> blocks if present
            content = re.sub(r"<think>.*?</think>", "", content, flags=re.S).strip()
            return content
        except Exception as exc:
            logger.error("LocalLLM.text failed: %s", exc)
            raise

    def json(self, system: str, user: str) -> dict:
        prompt = system + "\nReturn valid JSON only. Do not wrap it in Markdown fences."
        try:
            response = self.json_client.invoke(self._build_messages(prompt, user))
            raw = str(response.content)
            cleaned = re.sub(r"<think>.*?</think>", "", raw, flags=re.S).strip()
            cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned, flags=re.I)

            try:
                value = json.loads(cleaned)
                return value if isinstance(value, dict) else {"items": value}
            except json.JSONDecodeError:
                match = re.search(r"\{.*\}", cleaned, flags=re.S)
                if match:
                    try:
                        value = json.loads(match.group(0))
                        if isinstance(value, dict):
                            return value
                    except json.JSONDecodeError:
                        pass
                return {"analysis": cleaned, "parse_warning": "Model did not return valid JSON."}
        except Exception as exc:
            logger.error("LocalLLM.json failed or timed out: %s", exc)
            return {
                "executive_summary": f"Model inference timed out or failed: {exc}",
                "agent_status": "fallback",
                "findings": [],
                "risks": [],
                "unknowns": [],
                "recommendations": [],
            }