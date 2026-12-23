import json
import os
from datetime import datetime
from pathlib import Path
from models import Reasoning


class ReasoningTracker:
    def __init__(self, log_path: str | None = None, exibir_no_terminal: bool | None = None):
        caminho = log_path or os.getenv("REASONING_LOG_PATH", "logs/reasoning_trace.jsonl")
        self.log_file = Path(caminho)
        self.log_file.parent.mkdir(parents=True, exist_ok=True)

        if exibir_no_terminal is None:
            env_val = os.getenv("SHOW_REASONING", "true").strip().lower()
            self.exibir_no_terminal = env_val in ("1", "true", "sim", "s", "yes")
        else:
            self.exibir_no_terminal = exibir_no_terminal

    def alternar_exibicao(self) -> bool:
        self.exibir_no_terminal = not self.exibir_no_terminal
        return self.exibir_no_terminal

    def processar(
        self,
        etapa: int,
        entrada_usuario: str,
        status: str,
        reasoning: Reasoning | None,
    ) -> None:
        if not reasoning:
            return

        self._registrar_log(etapa, entrada_usuario, status, reasoning)

        if self.exibir_no_terminal:
            self._exibir_terminal(etapa, status, reasoning)

    def _registrar_log(
        self,
        etapa: int,
        entrada_usuario: str,
        status: str,
        reasoning: Reasoning,
    ) -> None:
        evento = {
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "etapa": etapa,
            "status": status,
            "entrada_usuario": entrada_usuario,
            "reasoning": reasoning.model_dump(),
        }
        with self.log_file.open("a", encoding="utf-8") as f:
            f.write(json.dumps(evento, ensure_ascii=False) + "\n")

    def _exibir_terminal(self, etapa: int, status: str, reasoning: Reasoning) -> None:
        print(f"\n┌─ 🧠 REASONING (Etapa {etapa} | status: {status})")
        print(f"│ Orquestrador: {reasoning.orquestrador}")
        for passo in reasoning.etapas:
            print(f"│   • {passo.agente}: {passo.resumo}")
        print("└──────────────────────────────────────────────────────")