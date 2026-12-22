import unicodedata
from typing import Any
from models import Task
from storage import TaskStorage


def _normalizar(texto: Any) -> str:
    sem_acento = unicodedata.normalize("NFKD", str(texto or ""))
    sem_acento = "".join(c for c in sem_acento if not unicodedata.combining(c))
    return sem_acento.strip().lower()


def _parse_horas(valor: Any) -> float | None:
    if valor is None or valor == "":
        return None
    if isinstance(valor, (int, float)):
        return float(valor)
    texto = str(valor).strip().lower().replace("h", "").replace(",", ".")
    return float(texto) if texto else None


class TaskTools:
    def __init__(self, storage: TaskStorage):
        self.storage = storage

    def create_task(
        self,
        titulo: str,
        categoria: str = "Geral",
        prioridade: str = "Média",
        prazo: str | None = None,
        horario: str | None = None,
        duracao_estimada_horas: float | None = None,
        duracao_horas: float | None = None,
        status: str = "Pendente",
        **extras: Any,
    ) -> dict[str, Any]:
        dados: dict[str, Any] = {
            "titulo": titulo,
            "categoria": categoria,
            "prioridade": prioridade,
            "status": status,
        }
        if prazo not in (None, ""):
            dados["prazo"] = prazo
        if horario not in (None, ""):
            dados["horario"] = horario

        horas = duracao_estimada_horas if duracao_estimada_horas is not None else duracao_horas
        if horas is not None:
            dados["duracao_estimada_horas"] = _parse_horas(horas)

        for chave, valor in extras.items():
            if chave in Task.model_fields and valor is not None:
                dados[chave] = valor

        tarefa = Task(**dados)
        salva = self.storage.salvar_tarefa(tarefa)
        return {"sucesso": True, "mensagem": "Tarefa criada com sucesso.", "tarefa": salva}

    def list_tasks(
        self,
        status: str | None = None,
        prioridade: str | None = None,
        categoria: str | None = None,
    ) -> dict[str, Any]:
        tarefas = self.storage.listar_tarefas()
        if status:
            st_norm = _normalizar(status)
            tarefas = [t for t in tarefas if st_norm in _normalizar(t.get("status", ""))]
        if prioridade:
            pr_norm = _normalizar(prioridade)
            tarefas = [t for t in tarefas if pr_norm in _normalizar(t.get("prioridade", ""))]
        if categoria:
            cat_norm = _normalizar(categoria)
            tarefas = [t for t in tarefas if cat_norm in _normalizar(t.get("categoria", ""))]
        return {"sucesso": True, "total": len(tarefas), "tarefas": tarefas}

    def update_task(self, task_id: str, **campos: Any) -> dict[str, Any]:
        if "campos" in campos and isinstance(campos["campos"], dict):
            aninhado = campos.pop("campos")
            campos = {**aninhado, **campos}

        if "duracao_horas" in campos and "duracao_estimada_horas" not in campos:
            campos["duracao_estimada_horas"] = campos.pop("duracao_horas")

        if "duracao_estimada_horas" in campos and campos["duracao_estimada_horas"] is not None:
            campos["duracao_estimada_horas"] = _parse_horas(campos["duracao_estimada_horas"])

        campos_limpos = {k: v for k, v in campos.items() if v is not None}
        if not campos_limpos:
            return {"sucesso": False, "erro": "Nenhum campo válido informado para atualização."}

        tarefa = self.storage.atualizar_tarefa(task_id, campos_limpos)
        if not tarefa:
            return {"sucesso": False, "erro": f"Tarefa com ID '{task_id}' não encontrada."}
        return {"sucesso": True, "mensagem": "Tarefa atualizada com sucesso.", "tarefa": tarefa}

    def cancel_task(self, task_id: str) -> dict[str, Any]:
        tarefa = self.storage.atualizar_tarefa(task_id, {"status": "Cancelada"})
        if not tarefa:
            return {"sucesso": False, "erro": f"Tarefa com ID '{task_id}' não encontrada."}
        return {
            "sucesso": True,
            "mensagem": "Tarefa marcada como 'Cancelada' (mantida no histórico).",
            "tarefa": tarefa,
        }

    def delete_task(self, task_id: str, modo: str = "cancelar") -> dict[str, Any]:
        if str(modo).strip().lower() == "cancelar":
            return self.cancel_task(task_id)

        tarefa = self.storage.buscar_por_id(task_id)
        if not tarefa:
            return {"sucesso": False, "erro": f"Tarefa com ID '{task_id}' não encontrada."}

        excluida = self.storage.excluir_tarefa(task_id)
        if not excluida:
            return {"sucesso": False, "erro": f"Não foi possível excluir a tarefa '{task_id}'."}

        return {
            "sucesso": True,
            "mensagem": "Tarefa excluída permanentemente.",
            "tarefa": tarefa,
        }

    def search_by_category(self, categoria: str) -> dict[str, Any]:
        termo = _normalizar(categoria)
        todas = self.storage.listar_tarefas()
        filtradas = [t for t in todas if termo in _normalizar(t.get("categoria", ""))]
        return {
            "sucesso": True,
            "categoria": categoria,
            "total": len(filtradas),
            "tarefas": filtradas,
        }

    def get_stats(self) -> dict[str, Any]:
        tarefas = self.storage.listar_tarefas()
        por_status: dict[str, int] = {}
        por_prioridade: dict[str, int] = {}
        por_categoria: dict[str, int] = {}
        horas_ativas = 0.0

        for t in tarefas:
            st = t.get("status") or "Pendente"
            pr = t.get("prioridade") or "Média"
            cat = t.get("categoria") or "Geral"

            por_status[st] = por_status.get(st, 0) + 1
            por_prioridade[pr] = por_prioridade.get(pr, 0) + 1
            por_categoria[cat] = por_categoria.get(cat, 0) + 1

            if _normalizar(st) != "cancelada":
                try:
                    horas_ativas += _parse_horas(t.get("duracao_estimada_horas")) or 0.0
                except (TypeError, ValueError):
                    pass

        return {
            "sucesso": True,
            "total_tarefas": len(tarefas),
            "horas_ativas_estimadas": round(horas_ativas, 2),
            "por_status": por_status,
            "por_prioridade": por_prioridade,
            "por_categoria": por_categoria,
        }

    def executar(self, nome_ferramenta: str, parametros: dict[str, Any] | None = None) -> dict[str, Any]:
        mapa = {
            "create_task": self.create_task,
            "list_tasks": self.list_tasks,
            "update_task": self.update_task,
            "cancel_task": self.cancel_task,
            "delete_task": self.delete_task,
            "search_by_category": self.search_by_category,
            "search_tasks_by_category": self.search_by_category,
            "get_stats": self.get_stats,
            "get_task_statistics": self.get_stats,
        }

        funcao = mapa.get(nome_ferramenta)
        if not funcao:
            return {"sucesso": False, "erro": f"Ferramenta '{nome_ferramenta}' não encontrada."}

        try:
            return funcao(**(parametros or {}))
        except TypeError as e:
            return {"sucesso": False, "erro": f"Parâmetros inválidos para '{nome_ferramenta}': {e}"}
        except Exception as e:
            return {"sucesso": False, "erro": f"Erro ao executar '{nome_ferramenta}': {e}"}