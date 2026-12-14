"""NVIDIA connection settings and safe provider error labels."""
import os
import re
from dataclasses import dataclass
from urllib.parse import urlsplit

from dotenv import load_dotenv

DEFAULT_MODEL = "nvidia/nemotron-3.5-lightning-30b-a3b"
DEFAULT_ENDPOINT = "https://integrate.api.nvidia.com/v1"
MISTRAL = "mistralai/mistral-large-4-1t-a52b"
MINIMAX = "minimaxai/minimax-m3.1-flash"
MODEL_NAMES = {
    DEFAULT_MODEL: "NVIDIA Nemotron 3.5 Lightning",
    MISTRAL: "Mistral Large 4",
    MINIMAX: "MiniMax M3.1 Flash",
}
RETRYABLE = {"rate_limited", "request_timeout", "provider_unavailable"}
KEY_HELP = "Enter your NVIDIA API key to run live inference."


@dataclass(frozen=True)
class ModelConfig:
    model: str = DEFAULT_MODEL
    endpoint: str = DEFAULT_ENDPOINT
    temperature: float = 0.2
    max_tokens: int = 512
    timeout: int = 15

    def __post_init__(self):
        endpoint = urlsplit(self.endpoint)
        if (
            endpoint.scheme not in {"https", "http"} or not endpoint.hostname
            or endpoint.username or endpoint.password or endpoint.query or endpoint.fragment
            or (endpoint.scheme == "http" and endpoint.hostname not in {"localhost", "127.0.0.1", "::1"})
        ):
            raise ValueError("Use a trusted HTTPS endpoint, or HTTP on localhost, without credentials or query strings.")
        if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._:/-]{0,127}", self.model):
            raise ValueError("Enter a valid NVIDIA model ID.")
        if not 0 <= self.temperature <= 1 or not 64 <= self.max_tokens <= 2048 or not 1 <= self.timeout <= 30:
            raise ValueError("Model settings are outside supported limits.")

    @property
    def display_name(self) -> str:
        return MODEL_NAMES.get(self.model, self.model)

    @classmethod
    def from_env(cls):
        load_dotenv()
        return cls(
            model=os.getenv("ARENA_NVIDIA_MODEL", DEFAULT_MODEL),
            endpoint=os.getenv("ARENA_NVIDIA_BASE_URL", DEFAULT_ENDPOINT),
        )


def create_model(config: ModelConfig, api_key: str):
    from langchain_nvidia_ai_endpoints import ChatNVIDIA

    if not api_key.strip() or len(api_key) > 512:
        raise ValueError(KEY_HELP)
    options = {}
    if config.model == DEFAULT_MODEL and config.endpoint.rstrip("/") == DEFAULT_ENDPOINT:
        options["chat_template_kwargs"] = {"enable_thinking": False}
    return ChatNVIDIA(
        model=config.model, base_url=config.endpoint, api_key=api_key.strip(),
        temperature=config.temperature, max_completion_tokens=config.max_tokens,
        timeout=config.timeout, model_kwargs=options, usage_telemetry_enabled=False,
    )


def error_code(error: Exception) -> str:
    """Return a stable reason without displaying response bodies or credentials."""
    response = getattr(error, "response", None)
    code = getattr(error, "status_code", None) or getattr(error, "status", None) or getattr(response, "status_code", None)
    prefix = str(error).split("\n", 1)[0].lstrip("[")[:3]
    if code is None and prefix.isdecimal():
        code = int(prefix)
    if code in (401, 403):
        return "authentication_failed"
    if code == 429:
        return "rate_limited"
    if code in (408, 504) or isinstance(error, TimeoutError) or "timeout" in type(error).__name__.lower():
        return "request_timeout"
    if code in (400, 404, 422):
        return "model_or_endpoint_rejected"
    if code in (500, 502, 503) or isinstance(error, ConnectionError):
        return "provider_unavailable"
    return "provider_error"
