import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any


class ToolLogger:
    def __init__(self, log_path: str | None = None):
        caminho = log_path or os.getenv("TOOL_LOG_PATH", "logs/tool_executions.jsonl")
        self.log_file = Path(caminho)
        self.log_file.parent.mkdir(parents=True, exist_ok=True)

    def registrar(self, ferramenta: str, parametros: dict[str, Any], resultado: dict[str, Any]) -> None:
        evento = {
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "ferramenta": ferramenta,
            "parametros": parametros,
            "resultado": resultado,
        }
        with self.log_file.open("a", encoding="utf-8") as f:
            f.write(json.dumps(evento, ensure_ascii=False) + "\n")