from typing import Any, Protocol


class AnalysisProvider(Protocol):
    def generate(self, snapshot: dict[str, Any]) -> dict[str, Any]: ...

