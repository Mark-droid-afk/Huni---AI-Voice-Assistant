from dataclasses import dataclass, field
from typing import Callable

@dataclass(frozen=True)
class Skill:
    name: str
    description: str
    run: Callable[..., str]
    params: dict = field(default_factory=dict)  # arg name -> description

    def schema(self) -> dict:
        props = {k: {"type": "string", "description": v} for k, v in self.params.items()}
        return {"type": "function", "function": {"name": self.name, "description": self.description,
                "parameters": {"type": "object", "properties": props, "required": list(props)}}}
