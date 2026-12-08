import hashlib
from importlib.resources import files

PROMPT_VERSION = "v2"
SCHEMA_VERSION = "v1"
STRATEGY = "ZERO_SHOT"
_PROMPT = files("reqai.infrastructure.llm").joinpath("prompts/analysis_v2.md").read_text(
    encoding="utf-8"
)
PROMPT_HASH = hashlib.sha256(_PROMPT.encode("utf-8")).hexdigest()


def analysis_system_prompt() -> str:
    return _PROMPT
