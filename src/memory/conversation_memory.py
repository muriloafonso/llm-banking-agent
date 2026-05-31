"""
memory/conversation_memory.py — Memória de Conversação

PAPEL NO SISTEMA:
    Mantém o histórico das últimas N interações do cliente.
    Isso permite que o LLM tenha contexto das mensagens anteriores,
    evitando respostas desconexas ou repetidas.

COMO FUNCIONA:
    - Armazena pares (role, content) em uma lista circular
    - Quando o limite é atingido, remove a interação mais antiga
    - Retorna o histórico formatado para inclusão no prompt

LIMITAÇÃO PROPOSITAL:
    Mantemos apenas as últimas `max_turns` interações (default: 5)
    para não inflar desnecessariamente o contexto e o custo de tokens.
"""

from dataclasses import dataclass, field
from typing import Literal


@dataclass
class ConversationMemory:
    """Memória de conversação com janela deslizante."""
    max_turns: int = 4
    messages: list[dict] = field(default_factory=list)

    def add_user_message(self, content: str) -> None:
        """Adiciona uma mensagem do usuário ao histórico."""
        self.messages.append({
            "role": "user",
            "content": content
        })
        self._trim()

    def add_assistant_message(self, content: str) -> None:
        """Adiciona uma resposta do assistente ao histórico usando 'model' role (Gemini)."""
        print("Banana: " + content)  # Log para debug")
        self.messages.append({
            "role": "model",
            "content": content
        })
        self._trim()

    def _trim(self) -> None:
        """Mantém apenas as últimas max_turns interações."""
        max_messages = self.max_turns * 2
        if len(self.messages) > max_messages:
            self.messages = self.messages[-max_messages:]

    def get_history(self) -> list[dict]:
        """Retorna o histórico formatado."""
        return list(self.messages)

    def get_history_as_text(self) -> str:
        """Retorna o histórico em formato texto legível."""
        if not self.messages:
            return "Sem histórico anterior."
        
        lines = []
        for msg in self.messages:
            role_label = "Cliente" if msg["role"] == "user" else "Assistente"
            lines.append(f"{role_label}: {msg['content']}")
        
        return "\n".join(lines)

    def is_empty(self) -> bool:
        """Verifica se não há histórico ainda."""
        return len(self.messages) == 0

    def turn_count(self) -> int:
        """Retorna quantos turnos completos (user+assistant) existem."""
        return len(self.messages) // 2

    def clear(self) -> None:
        """Limpa todo o histórico da sessão."""
        self.messages = []

    def __repr__(self) -> str:
        return (
            f"ConversationMemory("
            f"turns={self.turn_count()}/{self.max_turns}, "
            f"messages={len(self.messages)})"
        )