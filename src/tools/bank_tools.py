"""
tools/bank_tools.py — Ferramentas Bancárias (Mockadas)

PAPEL NO SISTEMA:
    Simula chamadas a APIs bancárias reais. Em produção, estas
    funções fariam requests HTTP para os sistemas core do banco.
    
    Para fins didáticos, retornam dados fixos com variação
    baseada no cliente_id.

FERRAMENTAS DISPONÍVEIS:
    1. consultar_saldo       → saldo atual e média de 90 dias
    2. verificar_limite_conta → limite disponível na conta corrente
    3. verificar_limite_cartao → limite e % consumido no cartão

POR QUE MOCKADAS:
    - Permite executar o projeto sem sistemas externos
    - Foca o aprendizado na arquitetura do LLM
    - Em produção: substitua pelos clientes HTTP reais
"""

"""
tools/bank_tools.py — Ferramentas Bancárias (Mockadas)
"""

import random
from dataclasses import dataclass

@dataclass
class SaldoResult:
    saldo_atual: float
    media_90_dias: float
    menor_saldo_30d: float
    status_conta: str
    tem_cheque_especial: bool

@dataclass
class LimiteContaResult:
    limite_total: float
    limite_utilizado: float
    limite_disponivel: float
    tipo_limite: str

@dataclass  
class LimiteCartaoResult:
    limite_total: float
    limite_usado: float
    limite_disponivel: float
    percentual_consumido: float
    valor_fatura_atual: float
    data_vencimento_fatura: str
    melhor_dia_compra: int

MOCK_DATA = {
    "12345": {
        "saldo": {"atual": 4_320.50, "media_90d": 3_800.00, "menor_30d": 1_200.00, "status": "ATIVA", "cheque_especial": True},
        "limite_conta": {"total": 5_000.00, "utilizado": 0.00},
        "limite_cartao": {"total": 8_000.00, "usado": 3_100.00, "vencimento": "2025-02-15", "melhor_dia": 10},
    },
    "67890": {
        "saldo": {"atual": 850.30, "media_90d": 620.00, "menor_30d": 45.00, "status": "ATIVA", "cheque_especial": False},
        "limite_conta": {"total": 1_500.00, "utilizado": 1_200.00},
        "limite_cartao": {"total": 3_000.00, "usado": 2_700.00, "vencimento": "2025-02-10", "melhor_dia": 5},
    },
}

DEFAULT_DATA = {
    "saldo": {"atual": 2_000.00, "media_90d": 1_800.00, "menor_30d": 500.00, "status": "ATIVA", "cheque_especial": False},
    "limite_conta": {"total": 3_000.00, "utilizado": 500.00},
    "limite_cartao": {"total": 5_000.00, "usado": 2_000.00, "vencimento": "2025-02-20", "melhor_dia": 15},
}

def consultar_saldo(cliente_id: str) -> SaldoResult:
    data = MOCK_DATA.get(cliente_id, DEFAULT_DATA)["saldo"]
    return SaldoResult(data["atual"], data["media_90d"], data["menor_30d"], data["status"], data["cheque_especial"])

def verificar_limite_conta(cliente_id: str) -> LimiteContaResult:
    data = MOCK_DATA.get(cliente_id, DEFAULT_DATA)["limite_conta"]
    return LimiteContaResult(data["total"], data["utilizado"], data["total"] - data["utilizado"], "CHEQUE_ESPECIAL")

def verificar_limite_cartao(cliente_id: str) -> LimiteCartaoResult:
    data = MOCK_DATA.get(cliente_id, DEFAULT_DATA)["limite_cartao"]
    pct = (data["usado"] / data["total"] * 100) if data["total"] > 0 else 0
    return LimiteCartaoResult(data["total"], data["usado"], data["total"] - data["usado"], round(pct, 1), data["usado"], data["vencimento"], data["melhor_dia"])

def formatar_dados_para_prompt(saldo: SaldoResult, limite_conta: LimiteContaResult, limite_cartao: LimiteCartaoResult) -> str:
    pct = limite_cartao.percentual_consumido
    risco_uso = "ALTO" if pct > 80 else ("MÉDIO" if pct > 50 else "BAIXO")
    
    return f"""
DADOS FINANCEIROS DO CLIENTE (consultados em tempo real):

SALDO EM CONTA:
   • Saldo atual: R$ {saldo.saldo_atual:,.2f}
   • Média últimos 90 dias: R$ {saldo.media_90_dias:,.2f}
   • Menor saldo nos últimos 30d: R$ {saldo.menor_saldo_30d:,.2f}
   • Status da conta: {saldo.status_conta}

LIMITE DA CONTA:
   • Limite total: R$ {limite_conta.limite_total:,.2f}
   • Limite utilizado: R$ {limite_conta.limite_utilizado:,.2f}

CARTÃO DE CRÉDITO:
   • Limite total: R$ {limite_cartao.limite_total:,.2f}
   • Limite utilizado: R$ {limite_cartao.limite_usado:,.2f}
   • % do limite consumido: {pct}% ({risco_uso})
""".strip()