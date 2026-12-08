import json
import re
from langchain_ollama import ChatOllama
from stratos.config import settings

class LocalLLM:
    def __init__(self):
        self.client = ChatOllama(
            model=settings.ollama_model,
            base_url=settings.ollama_base_url,
            temperature=settings.ollama_temperature,
        )

    def text(self, system: str, user: str) -> str:
        response = self.client.invoke([
            ("system", system),
            ("human", user),
        ])
        return str(response.content)

    def json(self, system: str, user: str) -> dict:
        raw = self.text(
            system + "\nReturn valid JSON only. Do not wrap it in Markdown fences.",
            user
        )
        cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip(), flags=re.I)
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
            return {"analysis": raw, "parse_warning": "Model did not return valid JSON."}
