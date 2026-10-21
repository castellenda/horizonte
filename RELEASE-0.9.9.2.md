# Horizonte Downloader 0.9.9.2 — Companion

Candidata técnica corretiva sobre v0.9.9.1-candidate, preservada em v0.9.9.2-prechange. **Não aprovada:** ainda falta confirmar extração pública do YouTube e o Chrome. Branch fix/0.9.9.2-companion. Não houve alteração dos motores, modelos, transcrição ou ciclo de vida em segundo plano.

## Correções e causa identificada

O aplicativo rejeitava com CHOICE_REQUIRED um link contendo simultaneamente vídeo e playlist, como proteção contra o download de uma coleção sem escolha explícita. A extensão não oferecia a escolha nem removia o escopo da playlist para enviar apenas o vídeo. Além disso, o popup lia a aba uma única vez e não permitia editar a URL. Erros definitivos mantinham o recibo pendente e o botão Tentar novamente ficava visível após falhas. Isso dificultava novas tentativas e mantinha contexto antigo; o serializador existente já tinha proteção de rejeições, portanto não foi atribuído um travamento permanente do motor a esse mecanismo.

`source.js` classifica apenas os hosts exatos do YouTube. Vídeo dentro de playlist/Mix usa o parâmetro v e vira uma URL individual, por padrão. **Baixar playlist** é escolha explícita e produz a URL canônica da playlist finita. RD/UL e rádio não são enumerados: a escolha de playlist fica indisponível e há explicação. O mesmo saneamento protege o envio pelo menu de contexto. IDs, protocolo e permissões de extensão permanecem.

O botão principal agora é **Baixar**. Tentar novamente inferior e Abrir no Horizonte duplicado no resultado foram removidos. O resultado mantém thumbnail/título/status/resolução/tamanho e ações **Reproduzir arquivo** (menta), **Abrir pasta** (secundário) e **Baixar novamente** (discreto), com Aguardando: X abaixo. Retry usa o ID real da tarefa original e respeita o recibo de entrega; busy impede duplo clique. Erros úteis continuam acessíveis, sem botão extra permanente.

O campo permite colar/editar. Atualizações de aba/navegação e consulta periódica acompanham a fonte automática, mas não substituem a entrada manual. **Usar aba atual** retorna ao modo automático. Ao perder acesso à URL da aba, o valor automático antigo é limpo em vez de permitir um envio acidental. Trocar URL remove o erro da ação anterior. Uma rejeição definitiva limpa pending; entrega incerta preserva o mesmo ID para evitar duplicidade na repetição. Todos os textos novos têm português, inglês, espanhol e alemão.

## Isolamento e distribuição

O único novo registro usa **com.horizonte.downloader.qa0992**, validado por allowlist QA. Foram verificadas ambas as visões HKCU nos três navegadores. As chaves de produção e `.qa` da 0.9.9.1 continuaram idênticas, sem alterar os arquivos anteriores neste trabalho. A extensão conserva o ID `mngcnjnknimoicjclmkmmkphgekjpepb`; testar versões com o mesmo ID em perfis separados.

Host: `C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\4k-downloader-0.7\dist\HorizonteDownloader-0.9.9.2\companion\HorizonteCompanionHost.exe`

Manifesto: `C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\4k-downloader-0.7\dist\HorizonteDownloader-0.9.9.2\companion\com.horizonte.downloader.qa0992.json`

Configuração: application `../HorizonteDownloader-0.9.9.2.exe`, qa true, qa_host `.qa0992` com o nome completo acima. Dados e IPC ficam exclusivamente em qa-state desta pasta. O assistente valida a coerência da extensão e prepara somente seu próprio nome QA.

Uma compilação principal e uma do pequeno host. O primeiro preparo parou antes de compilar por uma reserva fixa antiga de 3,5 GB; a verificação passou a reservar espaço para código/catálogos independentes, já que os recursos imutáveis são reutilizados por links NTFS. Nenhuma versão foi apagada. Um ajuste posterior da limpeza de URL automática atualizou somente o JavaScript externo, ausente dos datas do PyInstaller; os hashes de Python/catálogos e do EXE foram comprovados idênticos, sem segunda compilação do aplicativo. O manifesto diferencia entradas compiladas de assets externos e registra o refresh.

Não há instalador novo. FileVersion/ProductVersion e identificações atualizadas: **0.9.9.2**. Whisper Turbo, WhisperX, Community-1 e caches existentes foram reutilizados, sem inferência nova, instalação global ou duplicação de modelos.

## Testes

| Verificação | Resultado |
|---|---|
| Python: protocolo/fila/host/bandeja/empacotamento | 46 execuções aprovadas |
| JavaScript: normalização/recibos/recuperação/serialização/4 idiomas | 17 casos aprovados |
| URL inicial, SPA, troca de aba, edição manual preservada, retorno explícito, limpeza de URL antiga, recuperação de Mix | 7 casos de eventos simulados no popup real aprovados |
| Layout antes/durante/depois, playlist e Mix, quatro idiomas | 20 renderizações aprovadas; 232–587 px de conteúdo em 380×600; sem corte de títulos |
| Janela pequena/zoom | rolagem natural disponível, conteúdo não ocultado |
| EXE: cold start, X, workers ocultos, IPC, instância única, pausa/auto, reinício, Open, FIFO | oito verificações aprovadas, quatro downloads reais locais |
| Brave e Edge | campo e botões DOM reais → extensão → Native Messaging → host/EXE compilados → fila/histórico reais; aprovados |
| YouTube comum, vídeo com list, Mix, escolha de playlist | URLs canônicas persistidas na fila real enquanto pausada, conferidas e canceladas antes de extração pública |
| Falha de extração local e download seguinte | falha 404 real; nova URL e download concluído pelo botão principal |
| Reproduzir arquivo e Abrir pasta | solicitações reais ao Windows aceitas; não se afirma inspeção audiovisual/foco |
| Baixar novamente e duplo clique | origem/ID corretos; exatamente uma tarefa nova por ação |
| Playlist suportada | RSS local com dois vídeos, enumeração e conclusão reais |
| Arquivos locais | 20 MP4 disponíveis, todos com SHA-256 idêntico à mídia servida |
| Preservação | 40 fontes protegidas conferidas; registros de produção e QA anterior e EXE 0.9.9.1 intactos |

As capturas antes/durante/depois em `checkpoints/v0.9.9.2/` são do Companion real durante os downloads locais. As renderizações de `data/companion-0992/visual-final/` usam fixtures explícitos apenas para medir layout; não são evidência de conexão. Os sete testes de eventos usam API de abas simulada, sem fingir tarefas recebidas por host. Evidências consolidadas em validation.json; build.json e artifacts.json preservam os hashes.

Uma página HTML local com múltiplos players retornava entradas apontando para a própria página e falhou pelo limite existente de vídeo individual. Esse fixture não representa a rota de playlist finita suportada. Não foi ampliado o motor fora do escopo; substituiu-se o fixture por RSS, que usa a enumeração existente e concluiu os dois vídeos.

## Pendências reais

1. Foi feita exatamente uma operação pública com o vídeo de teste do yt-dlp `https://www.youtube.com/watch?v=BaW_jenozKc`, pelo input e botão reais. A tarefa chegou ao aplicativo oculto e terminou **failed** na análise, com `Não foi possível analisar o endereço. Consulte os detalhes da operação.`. Não houve arquivo verificado nem retry público. A causa externa/técnica dessa mensagem genérica não foi estabelecida; não se atribui o resultado a um bloqueio do YouTube sem evidência. Extração pública de vídeo/playlist continua pendente, embora a normalização e a persistência do escopo tenham passado.
2. Chrome não carregou a extensão pela via automática do perfil de testes; carregamento manual e integração ficam pendentes. Não foram alteradas políticas/proteções.
3. Clique físico na barra/activeTab ainda requer confirmação humana. Nesta versão o campo manual permitiu validar o próprio botão Baixar e todos os comandos de UI sem forjar permissões de aba. O perfil pessoal do usuário permaneceu intacto.

## Usar a candidata

Feche versões QA anteriores com **Sair completamente** antes da avaliação para evitar vários ícones. Execute **Abrir Horizonte 0.9.9.2.cmd**. Em um perfil de teste Brave, carregue sem compactação a pasta **companion/extension** desta candidata. O assistente em Configurações > Instalar Companion > Copiar caminho indica essa pasta e o novo host exclusivo. Não reutilize o diretório de extensão de uma versão anterior. Não é necessário Python, FFmpeg ou modelos adicionais.

```text
C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\4k-downloader-0.7\dist\HorizonteDownloader-0.9.9.2
```

Os dados criados pelos testes estão arquivados, sem exclusão, em qa-state-validation-20261021 e qa-state-public-validation-20261021. O próximo uso cria uma fila QA nova. Não mover a pasta depois do registro sem preparar novamente pelo assistente.

## Arquivos alterados

app/background.py
app/companion_assistant.py
app/companion_bridge.py
app/interface.py
app/ui.py
build-source-manifest.json
companion/extension/background.js
companion/extension/manifest.json
companion/extension/messages.js
companion/extension/popup.css
companion/extension/popup.html
companion/extension/popup.js
companion/install.py
companion/native_host.py
companion/packaging.py
tests/test_companion_packaging_0991.py
tools/build_code_update.py
tools/build_companion.py
tools/register_companion_qa.py

Novos: companion/extension/source.js e ferramentas locais de teste/preview, RELEASE-0.9.9.2.md e checkpoints/v0.9.9.2. Modificações fora do Companion limitam-se a versionamento, escolha do namespace QA e empacotamento; worker, playlists, fila, player e transcrição não foram alterados.

## Auditoria final de referências históricas

A verificação completa encontrou dez referências da 0.9.8.3/0.9.8.4 ausentes no disco. Não houve exclusão nem reconstrução por esta tarefa; os hashes originais foram preservados em unavailable_historical_artifacts e no registro historical-artifact-audit.json. O manifesto da QA 0.9.9.1 também difere do hash anterior apenas no texto descritivo observado: o conteúdo atual corresponde ao formato de registro do host compilado, com nome, caminho e ID autorizado corretos. O manifesto antigo não foi editado por esta tarefa. A divergência de auditoria não foi tratada como falha do novo Companion nem como autorização para modificar a instalação estável. A 0.9.8.5 e o EXE 0.9.9.1 passaram na comparação por hash. Checkpoint final v0.9.9.2-final preserva também v0.9.9.2-candidate, sem mover tags nem recompilar o binário.
