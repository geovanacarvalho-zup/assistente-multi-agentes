import itertools
import sys
import threading
import time


class Spinner:
    def __init__(self, mensagem: str = "Processando..."):
        self.mensagem = mensagem
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

    def _animar(self):
        frames = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
        for simbolo in itertools.cycle(frames):
            if self._stop_event.is_set():
                break
            sys.stdout.write(f"\r{simbolo} {self.mensagem}")
            sys.stdout.flush()
            time.sleep(0.1)
        sys.stdout.write("\r" + " " * (len(self.mensagem) + 4) + "\r")
        sys.stdout.flush()

    def __enter__(self):
        self._thread = threading.Thread(target=self._animar, daemon=True)
        self._thread.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self._stop_event.set()
        if self._thread:
            self._thread.join()


def exibir_menu():
    print("\n========================================================")
    print("             ASSISTENTE DE TAREFAS (MULTI-AGENTE)       ")
    print("========================================================")
    print("O que você pode fazer:")
    print("  • Criar tarefa       | Ex: 'Estudar Python amanhã às 19h por 2h'")
    print("  • Listar tarefas     | Ex: 'Quais tarefas tenho pendentes?'")
    print("  • Atualizar tarefa   | Ex: 'Altere a prioridade da tarefa [ID] para Alta'")
    print("  • Cancelar / Excluir | Ex: 'Cancele a tarefa [ID]'")
    print("  • Buscar categoria   | Ex: 'Mostre tarefas da categoria Estudos'")
    print("  • Estatísticas       | Ex: 'Mostre minhas estatísticas'")


def exibir_barra_comandos(reasoning_ativo: bool = True):
    estado_reasoning = "ATIVADO" if reasoning_ativo else "DESATIVADO"
    print("--------------------------------------------------------")
    print(f"Digite 'menu' (opções) | 'reasoning' (ligar/desligar: {estado_reasoning}) | 'sair'")
    print("--------------------------------------------------------")