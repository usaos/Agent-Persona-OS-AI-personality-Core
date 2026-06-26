import os
from pathlib import Path


class LLMClient:
    """Multi-model LLM client with graceful fallback"""

    def __init__(self, root: Path = None):
        self.root = Path(root) if root else Path(".")
        self._openai_client = None
        self._anthropic_client = None

    def _get_openai_client(self):
        if self._openai_client is None:
            try:
                from openai import OpenAI
                api_key = os.environ.get("OPENAI_API_KEY")
                if api_key:
                    self._openai_client = OpenAI(api_key=api_key)
            except ImportError:
                pass
        return self._openai_client

    def _get_anthropic_client(self):
        if self._anthropic_client is None:
            try:
                import anthropic
                api_key = os.environ.get("ANTHROPIC_API_KEY")
                if api_key:
                    self._anthropic_client = anthropic.Anthropic(api_key=api_key)
            except ImportError:
                pass
        return self._anthropic_client

    def chat_raw(self, message: str, system_prompt: str = "You are a helpful assistant.") -> str:
        """Send a raw chat message, try OpenAI first, then Anthropic, then fallback"""

        # Try OpenAI
        client = self._get_openai_client()
        if client:
            try:
                response = client.chat.completions.create(
                    model="gpt-3.5-turbo",
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": message},
                    ],
                    temperature=0.7,
                )
                return response.choices[0].message.content
            except Exception:
                pass

        # Try Anthropic
        client = self._get_anthropic_client()
        if client:
            try:
                response = client.messages.create(
                    model="claude-3-haiku-20240307",
                    max_tokens=1024,
                    system=system_prompt,
                    messages=[{"role": "user", "content": message}],
                )
                return response.content[0].text
            except Exception:
                pass

        # Fallback: return a mock response
        return f"[No LLM API key configured. Set OPENAI_API_KEY or ANTHROPIC_API_KEY to enable chat.]\n\nYour message: {message}"

    def chat_with_persona(self, message: str, persona_prompt: str) -> str:
        """Chat with persona system prompt"""
        return self.chat_raw(message, system_prompt=persona_prompt)
