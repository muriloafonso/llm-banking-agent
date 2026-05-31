# Orquestração Multi-Agente e o Padrão Árbitro

A dependência de um prompt gigante (*Zero-Shot* massivo) para avaliar dezenas de variáveis de negócios causa degradação de performance e alucinações. Para solucionar isso, esta arquitetura transpõe a lógica de métodos de *Ensemble* tradicionais para o universo da IA Generativa. 

Assim como algoritmos de *boosting* constroem árvores de decisão fracas/especializadas que convergem para uma predição robusta, nosso sistema particiona o raciocínio entre "Agentes Especialistas".

## Especialização e Paralelismo I/O

O módulo `Orchestrator` divide o contexto do cliente em três instâncias simultâneas:
* **Analista de Risco:** Avalia exclusivamente *features* de degradação, como uso rotativo do limite (exposição), ênfase em *Loss Given Default* (LGD) e atrasos de pagamento.
* **Analista de Perfil:** Avalia o potencial intrínseco, focando no *score* de crédito interno e no valor do ciclo de vida (*Lifetime Value*) do relacionamento.
* **Analista de Política:** O motor de conformidade. Verifica tetos operacionais restritos (ex: limite máximo em função do multiplicador de renda).

Ao utilizar `asyncio.gather`, a latência da rede não é somada ($T_{total} = \max(T_1, T_2, T_3)$), mantendo o tempo de inferência dentro de SLAs aceitáveis para produção.

## O Mecanismo de Consenso (O Árbitro)

Os analistas base não retornam texto livre; eles são forçados a gerar matrizes de decisão estritas em formato JSON. O "LLM Árbitro" opera como o meta-modelo de decisão.

Sua função é ingerir as três predições estruturadas e aplicar uma camada de *business logic* de resolução de conflitos. Se o Perfil for classificado como altamente positivo, mas o Analista de Risco flagrar um percentual de consumo de crédito crítico (>80%), o Árbitro pondera o veto inegociável do risco, emitindo um JSON final consolidado negando a solicitação de forma auditável.