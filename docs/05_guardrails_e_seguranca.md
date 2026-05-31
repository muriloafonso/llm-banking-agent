# Guardrails, Contenção e AI Safety

Sistemas puramente probabilísticos não garantem confiabilidade para atuar na ponta do cliente de forma não supervisionada. O módulo de *Guardrails* atua como as paredes do fluxo, implementando controle estrito de *Input/Output* (I/O).

## Filtragem Lexical e Regex (O(1) Complexity)

A primeira camada de contenção dispensa a inteligência artificial. Expressões regulares e estruturas de conjunto (*Sets*) interceptam linguagem não conforme e vetores conhecidos de ataques (como manipulações de *Prompt Injection* disfarçadas de *leetspeak*). 

Esta abordagem apresenta complexidade computacional constante $O(1)$. Bloquear uma requisição maliciosa na raiz, antes de instanciar múltiplas conexões de rede com a API da nuvem, protege a infraestrutura de ataques de exaustão de cota (*Rate Limit Exhaustion*) e reduz o desperdício de OPEX.

## Escopo Analítico (Off-Topic Restraint)

Em cenários corporativos, o LLM atua estritamente sob uma *Persona* definida. O Guardrail monitora a densidade vetorial e as palavras-chave da requisição do cliente. Se o vetor de intenção se afastar do plano dimensional de serviços financeiros (ex: usuário solicitando código de programação alheio ao banco ou diagnósticos médicos), o sistema recusa a geração e executa um roteamento determinístico (*fallback*), ancorando o usuário de volta aos objetivos de negócio.