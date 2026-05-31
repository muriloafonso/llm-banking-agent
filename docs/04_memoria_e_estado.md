# Gerenciamento de Estado e Atenção Sequencial

A arquitetura REST das APIs de modelos fundacionais é inerentemente *stateless*. Uma requisição isolada não retém dependências de longo alcance das requisições anteriores. Para a construção de um Agente Conversacional responsivo, o vetor de estado (memória) deve ser gerenciado pela camada de aplicação.

## A Fila Circular (Sliding Window)

Concatenar todo o histórico de interações (*Full History Appending*) leva a falhas sistêmicas:
1. **Inflação de Custos:** Aumento logarítmico do consumo de tokens de *input*.
2. **Degradação de Foco (*Lost in the Middle*):** Estudos empíricos demonstram que LLMs apresentam falhas de atenção em contextos muito longos, perdendo o rastreio de regras injetadas no meio do prompt.

O módulo `ConversationMemory` implementa uma Fila Circular do tipo FIFO (*First In, First Out*). Ao reter apenas as últimas $N$ interações (um hiperparâmetro ajustável, comumente $N=5$), o agente preserva os marcadores de pronomes e contexto de curto prazo da conversação, descartando ruídos passados que degradariam o mecanismo de atenção do *Transformer*.