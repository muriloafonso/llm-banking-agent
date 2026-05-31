"""
guardrails/content_filter.py — Filtro de Conteúdo e Guardrails

PAPEL NO SISTEMA:
    Primeira e última linha de defesa do sistema.
    Age ANTES do pipeline (filtra inputs inadequados)
    e DEPOIS do pipeline (valida a resposta gerada).

CAMADAS DE PROTEÇÃO:
    1. Lista de palavras bloqueadas (rápida, sem LLM)
    2. Regex para variações com símbolos ($, @, 3...)
    3. Verificação de tópico (mantém no escopo bancário)
    4. Validação de saída (checa se resposta é adequada)

POR QUE SEM LLM:
    Filtros por lista/regex são instantâneos e sem custo de API.
    Reservamos o LLM para tarefas que realmente precisam de 
    compreensão semântica.
"""

"""
guardrails/content_filter.py — Filtro de Conteúdo e Guardrails
"""

import re
from dataclasses import dataclass


PALAVROES = {
    "merda", "porra", "caralho", "buceta", "foda", "fodase",
    "viado", "puta", "vadia", "cu", "bunda", "cuzao",
    "idiota", "imbecil", "burro", "lixo", "inútil", "incompetente",
    "cretino", "estúpido", "inutl"
}

PALAVROES_REGEX = [
    r'\bm[e3]rd[a@4]\b', r'\bp[o0]rr[a@4]\b', r'\bc[a@4]r[a@4]lh[o0]\b',
    r'\bf[o0]d[a@4]\b', r'\bv[i1][a@4]d[o0]\b',
]

TOPICOS_BANCARIOS = [
    "limite", "cartão", "cartao", "crédito", "credito", "saldo",
    "conta", "fatura", "pagamento", "banco", "financeiro", "taxa",
    "juros", "empréstimo", "emprestimo", "débito", "debito",
    "transferência", "transferencia", "pix", "ted", "doc",
    "extrato", "investimento", "rendimento", "agência", "agencia",
    "atendimento", "serviço", "servico", "produto", "bloqueio",
    "desbloqueio", "senha", "app", "aplicativo", "ajuda", "ajudar",
    "quero", "gostaria", "preciso", "solicitar", "aumentar",
    "reduzir", "cancelar", "ativar", "desativar", "consultar",
    "olá", "ola", "bom dia", "boa tarde", "boa noite", "obrigado",
    "obrigada", "por favor", "como", "quando", "onde", "qual",
]


@dataclass
class FilterResult:
    is_safe: bool
    reason: str = ""
    category: str = ""


class ContentFilter:
    def check_input(self, text: str) -> FilterResult:
        profanity_result = self._check_profanity(text)
        if not profanity_result.is_safe:
            return profanity_result

        topic_result = self._check_topic(text)
        if not topic_result.is_safe:
            return topic_result

        return FilterResult(is_safe=True, category="ok")

    def check_output(self, text: str) -> FilterResult:
        profanity_result = self._check_profanity(text)
        if not profanity_result.is_safe:
            return profanity_result

        if not text or len(text.strip()) < 10:
            return FilterResult(
                is_safe=False, reason="Resposta muito curta ou vazia", category="invalid_output"
            )

        return FilterResult(is_safe=True, category="ok")

    def _check_profanity(self, text: str) -> FilterResult:
        text_lower = text.lower()
        text_cleaned = re.sub(r'[^\w\s]', ' ', text_lower)
        words = set(text_cleaned.split())
        
        blocked_words = words & PALAVROES
        if blocked_words:
            return FilterResult(is_safe=False, reason="Linguagem inadequada detectada", category="profanity")

        for pattern in PALAVROES_REGEX:
            if re.search(pattern, text_lower):
                return FilterResult(is_safe=False, reason="Linguagem inadequada detectada (variação)", category="profanity")

        return FilterResult(is_safe=True, category="ok")

    def _check_topic(self, text: str) -> FilterResult:
        text_lower = text.lower()
        words = text_lower.split()
        
        if len(words) < 2:
            greetings = {"oi", "olá", "ola", "hey", "hello", "hi"}
            if any(w in greetings for w in words):
                return FilterResult(is_safe=True, category="ok")

        has_banking_word = any(topic in text_lower for topic in TOPICOS_BANCARIOS)

        if not has_banking_word and len(words) > 5:
            return FilterResult(is_safe=False, reason="Mensagem fora do escopo de atendimento bancário", category="off_topic")

        return FilterResult(is_safe=True, category="ok")

    def get_refusal_message(self, category: str = "profanity") -> str:
        messages = {
            "profanity": "Olá! Percebemos que sua mensagem contém linguagem que nosso sistema não consegue processar. Para que eu possa ajudá-lo da melhor forma, peço que reformule sua mensagem de forma respeitosa. Estou aqui para resolver qualquer questão bancária que precisar! 😊",
            "off_topic": "Olá! Sou especialista em serviços do Banco Digital e posso ajudá-lo com: cartão de crédito, saldo, limite, fatura, transferências e outros serviços financeiros. Como posso ajudá-lo com algum desses assuntos?",
            "invalid_output": "Desculpe, tive um problema técnico ao processar sua solicitação. Por favor, tente novamente.",
        }
        return messages.get(category, messages["profanity"])