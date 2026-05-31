# LLM Banking Agent: RAG & Multi-Agent Architecture

Projeto educacional de ponta a ponta demonstrando a construção de um assistente conversacional bancário com LLMs. Este repositório simula o atendimento a um cliente solicitando aumento de limite, utilizando boas práticas de engenharia de software para IA.

## Arquitetura e Fluxograma

O sistema foi desenhado para garantir governança, segurança e precisão. Ele utiliza múltiplos LLMs para avaliação paralela (Risco, Perfil e Política) antes de um "LLM Árbitro" tomar a decisão final.

```mermaid
graph TD
    A[Cliente] -->|Mensagem: 'Quero aumento de limite'| B(Guardrail In: Content Filter)
    B -->|Aprovado| C[(Conversation Memory)]
    C --> D[KB Retriever / RAG]
    D -->|Extrai FAQs relevantes| E{Orchestrator Multi-LLM}
    
    subgraph Pipeline de Análise Paralela
    E --> F1[Analista de Risco LLM]
    E --> F2[Analista de Perfil LLM]
    E --> F3[Analista de Política LLM]
    end
    
    subgraph Ferramentas Bancárias Mockadas
    E -.->|Consulta| T1[Saldo]
    E -.->|Consulta| T2[Limite Conta]
    E -.->|Consulta| T3[% Uso Cartão]
    end
    
    F1 --> G[Árbitro LLM]
    F2 --> G
    F3 --> G
    
    G -->|Decisão Estruturada JSON| H[Response Agent]
    H -->|Formata Linguagem Natural| I(Guardrail Out)
    I -->|Verifica adequação| J[(Atualiza Memória)]
    J --> K[Resposta Final ao Cliente]
```