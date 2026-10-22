# Horizonte Downloader 0.9.12 — candidata de teste

Base aprovada restaurada: **v0.9.10.4-candidate**, commit `f97cd20539af1bbd818667dbc22dd7b26c4abd3f`. Essa entrega contém o aplicativo 0.9.10.3 aprovado e a correção do Companion 0.9.10.4. A organização da aba Baixar foi restaurada desses arquivos; não se trata do redesign 0.9.11 renomeado.

## Abrir e instalar o Companion

- [Abrir Horizonte 0.9.12](C:/Users/phcbr/.codex/.chatgpt-projects/g-p-6ad214a114a0819185dfaec94162adb7/4k-downloader-0.7/dist/HorizonteDownloader-0.9.12/HorizonteDownloader-0.9.12.exe)
- Pasta para **Carregar sem compactação** no Brave: `C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\4k-downloader-0.7\dist\HorizonteDownloader-0.9.12\companion\extension`.
- Host exclusivo: `com.horizonte.downloader.qa0912`, manifesto em `C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\4k-downloader-0.7\dist\HorizonteDownloader-0.9.12\companion\com.horizonte.downloader.qa0912.json`.
- Extensão mantém ID `mngcnjnknimoicjclmkmmkphgekjpepb`, protocolo, permissões e Native Messaging. O host binário compatível 0.9.10.3 foi reutilizado; responde com a identidade real do aplicativo **0.9.12** conectado.
- Dados novos em `C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\4k-downloader-0.7\dist\HorizonteDownloader-0.9.12\qa-state`. Destino QA próprio, histórico e filas inicialmente vazios. Nenhum dado pessoal foi importado ou restaurado.
- Arquivo de fontes e ZIP pequeno da extensão dentro da pasta da candidata. Não há novo instalador público. Runtime avançado aponta para os ambientes locais existentes.

## Modificações

Em relação à base aprovada, apenas **oito arquivos de produto** diferem:

- `app/status_palette.py`: download ativo passa de azul para o mesmo amarelo de processamento `#E6B65E`.
- `app/visuals.py`: indicador de operação usa a paleta central para análise, execução, sucesso e erro; estados neutros anteriores preservados.
- `companion/extension/popup.css`: download ativo amarelo. Somente uma definição de cor mudou no CSS.
- `app/ui.py`, `app/interface.py`, `app/background.py`, `app/companion_bridge.py`: identificação da candidata **0.9.12**.
- `companion/extension/manifest.json`: versão **0.9.12**, sem mudança de chave/permissões.

Azul `#62C5E8` para análise; amarelo `#E6B65E` para execução; verde `#55E2AB` para conclusão; vermelho `#ED707A` para erro. Aguardando `#8999AD` e cancelado `#667382` preservados. Texto acompanha os estados. A pausa continua usando a fila e a aparência anteriores.

O anel e as barras da transcrição já consultavam essa paleta e já usavam amarelo durante execução. Não foi necessário modificar o controlador de transcrição. Botões, identidade, sidebar, logo e demais estilos foram preservados.

A restauração também reverte os arquivos de fila/interface, traduções e expectativas de testes que a 0.9.11 havia mudado. Os módulos experimentais `download_workspace.py` e `download_check_0911.py` permanecem arquivados no código, sem importação pela interface restaurada. `main.py` voltou à entrada aprovada. O relatório `restoration.json` lista cada arquivo restaurado.

Ferramentas adicionais apenas para verificação/entrega: `tools/*0912*` e argumento de checkpoint de recursos em `tools/build_code_update.py`.

## Evidências visuais

As capturas abaixo são **controles reais Qt e Brave, com estados controlados explicitamente para inspeção visual**. Não representam novos downloads públicos ou inferência de IA. Os valores de teste são identificados como cenários visuais. Eventos de apresentação mantêm percentuais e estados independentes.

### Baixar restaurado — download amarelo

![Baixar restaurado](C:/Users/phcbr/.codex/.chatgpt-projects/g-p-6ad214a114a0819185dfaec94162adb7/4k-downloader-0.7/checkpoints/v0.9.12/qt-download-active.png)

### Análise azul

![Análise azul](C:/Users/phcbr/.codex/.chatgpt-projects/g-p-6ad214a114a0819185dfaec94162adb7/4k-downloader-0.7/checkpoints/v0.9.12/qt-download-analysis.png)

### Transcrição — anel e barra amarelos

![Transcrição em execução](C:/Users/phcbr/.codex/.chatgpt-projects/g-p-6ad214a114a0819185dfaec94162adb7/4k-downloader-0.7/checkpoints/v0.9.12/qt-transcription-processing.png)

### Companion — download e transcrição amarelos

![Companion download](C:/Users/phcbr/.codex/.chatgpt-projects/g-p-6ad214a114a0819185dfaec94162adb7/4k-downloader-0.7/checkpoints/v0.9.12/companion-status-download-active.png)

![Companion transcrição](C:/Users/phcbr/.codex/.chatgpt-projects/g-p-6ad214a114a0819185dfaec94162adb7/4k-downloader-0.7/checkpoints/v0.9.12/companion-status-transcription-active.png)

Capturas de conclusão, erro e cancelamento também estão nesta pasta, com arquivos `qt-transcription-*.png` e `companion-status-*.png`. `compiled-download.png` e `compiled-transcription.png` registram as telas abertas no EXE final, sem tarefas simuladas no aplicativo normal.

## Testes

- **428 casos da base**: **427 aprovados e um skip preexistente** de compatibilidade de build. Três verificações Qt repetidas no renderizador nativo passaram; a primeira execução offscreen apresentou problemas de geometria/encerramento. Logs e resumo preservados.
- Verificação byte a byte confirma a composição original de Baixar, fila, motores, controlador/layout de transcrição e JS/HTML do Companion. Arquivos de interface só diferem pela versão. Porcentagens/ranges foram conferidos nos controles reais.
- **72 cenários de layout** do Companion em quatro idiomas, vídeo/playlist/Mix, navegação e resultados; **10 verificações de cores calculadas**. Sem overflow adicional, largura **380 CSS px** preservada.
- Seletor no popup nativo Brave: quatro formatos, dez ciclos abrir/fechar, clique externo, teclado, Escape, foco, direção da seta e alinhamento passaram. Regressão da abertura acima/abaixo também coberta na verificação de fonte.
- **Integração real**: ping com aplicativo encerrado retorna APP_CLOSED sem iniciá-lo; EXE 0.9.12 aberto/oculto responde CONNECTED; popup nativo da extensão conectado ao mesmo PID e versão. Nenhum outro host foi modificado. Todos os registros anteriores enumerados foram comparados antes/depois.
- EXE final: verificadores `--self-check` e `--transcription-check` aprovados. Metadados FileVersion **0.9.12.0**, ProductVersion **0.9.12**.
- A sonda visual histórica `--visual-check-094` não é compatível com a composição aprovada atual e não produziu relatório válido. Seu processo isolado foi encerrado. Não foi usada como aprovação; as verificações atuais da fonte e do EXE acima passaram.
- Contratos existentes de concorrência/limite de uma transcrição, filas, recibos e falhas independentes passaram. Workers e mecanismos são os mesmos da base aprovada. **Zero reprocessamentos de IA e zero downloads públicos novos** nesta etapa.

## Compilação, preservação e limites

Uma única compilação do aplicativo, zero compilações de host/instalador, sem instalação de modelos/ambientes. Recursos imutáveis reutilizados por links NTFS. Fonte compilada: tag **v0.9.12-verified-prebuild**, commit **e053a7f**. Hash EXE: **cca5cd606c3408bd2e050458aa2f07572eec656905ceda19d115aa4f707b27a4**.

Segurança antes das alterações: **v0.9.12-prechange** mantém a ponta da 0.9.11, inclusive código/documentação. Tag **v0.9.11-candidate** e branch anterior preservadas. As 39 peças encontradas dos pacotes aprovados 0.9.10.3/0.9.10.4 foram conferidas por hash e permanecem iguais.

**Os diretórios de pacotes 0.9.11 já estavam ausentes quando o inventário desta tarefa foi executado.** A causa/momento não foi estabelecida. Seus hashes históricos foram mantidos; não foram apagados do checkpoint nem recriados sem pedido. Isso impediu a reutilização automática do pacote apontado pelo checkpoint anterior; a preparação parou **antes de compilar**, e passou a usar o pacote aprovado 0.9.10.3, verificado pelo checkpoint 0.9.10.4. A auditoria histórica global não foi repetida.

Pendente: validação humana desta candidata; Chrome/Edge e clique físico da barra não foram revalidados. Concorrência real de IA/download não foi refeita porque os mecanismos são idênticos e o pedido evita reprocessamento desnecessário. Sem bloqueio técnico identificado nos testes direcionados atuais. **Não iniciar V1.0 antes da aprovação do usuário.**

Checkpoint de entrega: **v0.9.12-candidate**. Evidências estruturadas: `checkpoints/v0.9.12/validation.json`, `build.json`, `unit-summary.json`, `native-integration.json`, `format-native.json`, `companion-source.json`, `restoration.json` e `artifacts.json`.
