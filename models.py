import re
from datetime import date
from typing import Any, Literal, Optional
from pydantic import BaseModel, Field, field_validator


class Task(BaseModel):
    titulo: str = Field(..., min_length=1)
    categoria: str = Field(..., min_length=1)
    prioridade: Literal["Baixa", "Média", "Alta"]
    prazo: Optional[date] = None
    horario: Optional[str] = None
    duracao_estimada_horas: Optional[float] = Field(None, gt=0)
    status: Literal["Pendente", "Em andamento", "Concluída", "Cancelada"] = "Pendente"

    @field_validator("titulo", "categoria")
    @classmethod
    def nao_pode_ser_vazio(cls, valor: str) -> str:
        texto = valor.strip()
        if not texto:
            raise ValueError("O campo não pode ser vazio.")
        return texto

    @field_validator("horario")
    @classmethod
    def validar_horario(cls, valor: Optional[str]) -> Optional[str]:
        if valor is None:
            return None
        texto = valor.strip()
        if not re.match(r"^([01]\d|2[0-3]):[0-5]\d$", texto):
            raise ValueError("O horário deve estar no formato HH:MM (ex: 19:00).")
        return texto


class TaskUpdate(BaseModel):
    titulo: Optional[str] = Field(None, min_length=1)
    categoria: Optional[str] = Field(None, min_length=1)
    prioridade: Optional[Literal["Baixa", "Média", "Alta"]] = None
    prazo: Optional[date] = None
    horario: Optional[str] = None
    duracao_estimada_horas: Optional[float] = Field(None, gt=0)
    status: Optional[Literal["Pendente", "Em andamento", "Concluída", "Cancelada"]] = None

    @field_validator("horario")
    @classmethod
    def validar_horario(cls, valor: Optional[str]) -> Optional[str]:
        if valor is None:
            return None
        texto = valor.strip()
        if not re.match(r"^([01]\d|2[0-3]):[0-5]\d$", texto):
            raise ValueError("O horário deve estar no formato HH:MM (ex: 19:00).")
        return texto


class ToolCall(BaseModel):
    ferramenta: Literal[
        "create_task",
        "list_tasks",
        "update_task",
        "cancel_task",
        "delete_task",
        "search_by_category",
        "get_stats",
    ]
    parametros: dict[str, Any] = Field(default_factory=dict)


class AgentTrace(BaseModel):
    agente: str
    resumo: str


class Reasoning(BaseModel):
    orquestrador: str
    etapas: list[AgentTrace] = Field(default_factory=list)

    @field_validator("etapas", mode="before")
    @classmethod
    def normalizar_etapas(cls, valor: Any) -> list[dict[str, str]]:
        if not valor:
            return []
        normalizadas = []
        for item in valor:
            if isinstance(item, dict):
                normalizadas.append({
                    "agente": str(item.get("agente", "Agente")),
                    "resumo": str(item.get("resumo", "")),
                })
            elif isinstance(item, str):
                normalizadas.append({"agente": "Agente", "resumo": item})
        return normalizadas


class AgentDecision(BaseModel):
    status: Literal["esclarecer", "executar_ferramentas", "responder"]
    mensagem: Optional[str] = None
    chamadas: list[ToolCall] = Field(default_factory=list)
    reasoning: Optional[Reasoning] = None

    @field_validator("reasoning", mode="before")
    @classmethod
    def normalizar_reasoning(cls, valor: Any) -> Any:
        if isinstance(valor, str) and valor.strip():
            return {"orquestrador": valor.strip(), "etapas": []}
        return valor