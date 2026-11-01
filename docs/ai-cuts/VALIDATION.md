# Validação — 01/11/2026

Branch: feature/ai-cuts-engine. Base principal e4a785f; snapshot isolado R4 713e9f3. 822 arquivos presentes da R4 comparados após implementação, todos idênticos. Nenhuma escrita na candidata R4, recursos compartilhados ou app /Applications. Sem build, instalador, executável ou download de modelos.

Seis testes unitários passaram: entrada JSON/SRT e timestamps inválidos, limites/estrutura, falas sobrepostas, cobertura de 1000 segmentos por janelas, retry e deduplicação, saída inválida do modelo. Teste CLI rejeitou duração negativa com JSON de erro/exit 1.

Inferência real GPU Metal: light e advanced produziram uma sugestão válida cada, intervalo 0–66 s, usando transcrição sintética de produtividade previamente criada para validação dos modelos. Não houve leitura de transcrição pessoal. A qualidade dos cortes não é um benchmark humano: ambos escolheram encerramento implícito no segmento sobre notificações, embora a transcrição possua uma conclusão posterior mais forte.

Cancelamento SIGTERM durante inferência real passou, exit 130, JSON cancelled, modelo descarregado: mlx_active_bytes=8 e mlx_cache_bytes=0. Saída do processo elimina memória residual. A primeira tentativa sem acesso à GPU retornou erro estruturado; inferências foram repetidas com acesso Metal autorizado.

O verificador histórico tools/check_checkpoint.py não passou: compara fontes com fingerprint de build anterior e aponta divergências históricas; não se trata de validação deste módulo. Nenhuma correção do manifesto histórico foi feita para esconder divergências. Regressão da UI não executada, porque não houve alteração na UI entre snapshot R4 e motor.

Evidências sintéticas e resultados encontram-se em checkpoints/ai-cuts-v1. Revisão editorial humana, carga natural longa (horas), concorrência com Whisper, OOM e integração gráfica continuam não validadas. Janelas têm cobertura automatizada de 1000 segmentos; qualidade editorial de longa duração não é garantida.

Teste real adicional com quatro repetições sintéticas: 18 janelas processadas, 3 sugestões retornadas; stderr registra descarregamento ao final. Resultado e warnings preservados em windowed-result.json.
