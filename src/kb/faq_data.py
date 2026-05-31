"""
kb/faq_data.py — Base de Conhecimento (FAQ) do Banco Digital

PAPEL NO SISTEMA:
    Armazena as perguntas e respostas frequentes sobre os
    produtos e políticas do banco. Esta KB é consultada
    via similaridade semântica para enriquecer o contexto
    dos LLMs com informações factuais corretas.

EM PRODUÇÃO:
    Esta KB seria carregada de um banco de dados ou arquivo
    e indexada em um vector store (Pinecone, FAISS, pgvector).
    
ESTRUTURA:
    Cada item tem: id, categoria, pergunta, resposta, tags
"""

FAQ_BANCO = [
    {
        "id": "faq_001",
        "categoria": "limite_credito",
        "pergunta": "Como posso solicitar aumento do limite do cartão de crédito?",
        "resposta": "Para solicitar aumento de limite, você pode: (1) acessar o app do Banco Digital → Cartões → Aumentar Limite; (2) ligar para nossa central 0800-xxx-xxxx; (3) ir a uma agência com documento de renda atualizado. A análise leva até 2 dias úteis.",
        "tags": ["aumento", "limite", "cartão", "solicitação"],
    },
    {
        "id": "faq_002",
        "categoria": "limite_credito",
        "pergunta": "Quais são os critérios para aprovação de aumento de limite?",
        "resposta": "Avaliamos: (1) Score de crédito interno (mín. 600 para aprovação); (2) Renda comprovada — limite máximo é 3x a renda mensal; (3) Histórico de pagamentos — adimplência nos últimos 6 meses; (4) Tempo de relacionamento — clientes há mais de 1 ano têm prioridade; (5) Percentual de uso do limite atual — idealmente abaixo de 70%.",
        "tags": ["critérios", "aprovação", "score", "renda", "histórico"],
    },
    {
        "id": "faq_003",
        "categoria": "limite_credito",
        "pergunta": "Qual é o limite máximo que posso ter no cartão?",
        "resposta": "O limite máximo é calculado individualmente, mas seguimos a política de: até 3x a renda mensal comprovada para clientes Standard; até 5x para clientes Prime (renda acima de R$6.000/mês). Clientes com menos de 1 ano de relacionamento têm teto de R$10.000.",
        "tags": ["limite máximo", "teto", "política", "renda"],
    },
    {
        "id": "faq_004",
        "categoria": "limite_credito",
        "pergunta": "Por que meu pedido de aumento de limite foi negado?",
        "resposta": "As principais razões para negativa são: score abaixo de 600, pagamentos atrasados nos últimos 6 meses, renda insuficiente para o limite solicitado, alto % de uso do limite atual, ou restrições no CPF (SPC/Serasa). Após 90 dias, você pode tentar novamente com documentação de renda atualizada.",
        "tags": ["negado", "recusa", "motivo", "score", "restrição"],
    },
    {
        "id": "faq_005",
        "categoria": "cartao",
        "pergunta": "Como funciona a fatura do cartão de crédito?",
        "resposta": "A fatura fecha todo mês no seu dia de fechamento (configurável no app). Após o fechamento, você tem 10 dias para pagar. O pagamento mínimo é 15% do valor total. Recomendamos pagar o valor total para evitar juros de 3,9% a.m. (cartão Prime: 2,9% a.m.).",
        "tags": ["fatura", "pagamento", "juros", "vencimento"],
    },
    {
        "id": "faq_006",
        "categoria": "cartao",
        "pergunta": "Como bloquear ou desbloquear meu cartão?",
        "resposta": "Pelo app: Menu → Cartões → Bloquear/Desbloquear. Leva apenas segundos. Para cartões novos, o desbloqueio é feito inserindo o cartão em qualquer caixa eletrônico Banco Digital ou pelo app com os 4 últimos dígitos.",
        "tags": ["bloqueio", "desbloqueio", "cartão", "segurança"],
    },
    {
        "id": "faq_007",
        "categoria": "conta",
        "pergunta": "Como consultar meu saldo?",
        "resposta": "Pelo app: Tela inicial mostra o saldo. Pelo internet banking: bancodigital.com.br → Conta → Saldo. Por WhatsApp: envie 'saldo' para (xx) xxxx-xxxx. No caixa eletrônico com seu cartão e senha.",
        "tags": ["saldo", "consultar", "app", "extrato"],
    },
    {
        "id": "faq_008",
        "categoria": "conta",
        "pergunta": "Quais os tipos de conta disponíveis?",
        "resposta": "Oferecemos: (1) Conta Digital — sem tarifas, tudo pelo app; (2) Conta Prime — para renda acima de R$6.000, inclui gerente dedicado, limites maiores e juros menores; (3) Conta Empresarial — para MEI e PJ com funcionalidades específicas.",
        "tags": ["tipos de conta", "digital", "prime", "empresarial"],
    },
    {
        "id": "faq_009",
        "categoria": "seguranca",
        "pergunta": "O que fazer se suspeito de fraude no meu cartão?",
        "resposta": "Imediatamente: (1) Bloqueie o cartão pelo app; (2) Ligue para 0800-xxx-xxxx (24h); (3) Registre um boletim de ocorrência. Todas as transações são cobertas pela nossa política de fraude zero — valores indevidos são estornados em até 72h.",
        "tags": ["fraude", "segurança", "bloqueio", "emergência"],
    },
    {
        "id": "faq_010",
        "categoria": "emprestimo",
        "pergunta": "Como funciona o empréstimo pessoal?",
        "resposta": "Empréstimos pessoais de R$500 a R$50.000 com taxas a partir de 1,9% a.m. para clientes Prime. Parcelas de 6 a 60 meses. Simulação e contratação 100% pelo app. Crédito na conta em até 2 horas após aprovação.",
        "tags": ["empréstimo", "pessoal", "taxa", "parcela"],
    },
]