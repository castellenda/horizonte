# Horizonte Downloader 0.9.9.1 — integração QA do Companion

Candidata técnica, sem aprovação final. Base 0.9.9 preservada em v0.9.9.1-prechange; instalação estável 0.9.8.5 preservada. Uma compilação incremental de código e uma do pequeno host, sem instalador novo, modelos/dependências novos ou inferência de IA.

## Causa comprovada

O usuário carregou corretamente a pasta indicada pelo assistente da 0.9.9: `C:\Users\phcbr\AppData\Local\Programs\Horizonte Downloader QA 0.9.9\companion\extension`. Porém essa extensão chamava `com.horizonte.downloader` enquanto o instalador QA preparava `com.horizonte.downloader.qa` e um IPC separado. O registro de produção encontrado já apontava para um manifesto inexistente da 0.9.2 no Brave/Chrome (0.9.1 no Edge). Nenhum desses valores de produção foi corrigido ou substituído.

O host QA antigo respondeu CONNECTED ao processo 32316 da candidata 0.9.9; portanto a presença da bandeja não foi tomada como prova de integração com o Brave. O defeito de empacotamento estava entre a extensão indicada e o nome do host, não nos motores.

## Correção e isolamento

A extensão importa `native-target.js`. Empacotamento normal seleciona o nome original; `--qa` seleciona exclusivamente `.qa`, configura dados e IPC locais e identifica a extensão como Companion QA. Key/ID `mngcnjnknimoicjclmkmmkphgekjpepb`, protocolo v1, permissões e UI permanecem. O assistente recusa divergência entre extensão e host antes de registrar. O novo script de preparação só contém destinos de escrita `.qa`; lê os seis valores de produção antes/depois para comprovar preservação. As duas visões do Registro foram verificadas nos três navegadores.

A preparação genérica `host.exe --register` foi rejeitada pela revisão automática por risco de alteração de produção e não foi executada. Após inspeção de plano somente leitura, foi autorizado o script limitado explicitamente a `.qa`; os registros de produção permaneceram idênticos. Não houve mudança em políticas de navegador ou segurança.

Manifesto QA atual: `C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\4k-downloader-0.7\dist\HorizonteDownloader-0.9.9.1\companion\com.horizonte.downloader.qa.json`

Host QA atual: `C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\4k-downloader-0.7\dist\HorizonteDownloader-0.9.9.1\companion\HorizonteCompanionHost.exe`

Aplicativo QA atual: `C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\4k-downloader-0.7\dist\HorizonteDownloader-0.9.9.1\HorizonteDownloader-0.9.9.1.exe`

Pasta correta da extensão: `C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\4k-downloader-0.7\dist\HorizonteDownloader-0.9.9.1\companion\extension`

`allowed_origins` contém exatamente o ID autorizado. O host confirma a identidade/caminho do EXE antes de enviar comandos. O namespace QA foi atualizado para esta candidata; produção não foi tocada. Esta distribuição é portátil QA e não deve ser promovida a instalação de produção. Receita Inno 0.9.9.1 preparada, mas não compilada nem validada nesta rodada; o empacotador impede gerar instalador normal a partir deste payload QA.

## Testes e evidências

- 45 casos unitários únicos aprovados: protocolo/recepção/status/host, bandeja/ciclo de vida, empacotamento e recusa de alvo incoerente no assistente.
- EXE 0.9.9.1: oito verificações de ciclo de vida aprovadas; quatro downloads reais HTTP locais, X mantém worker, instância única, auto desligado, pausa, reinício sem iniciar antigos, Open sem download e retomada FIFO.
- Brave e Edge em perfis separados: comunicação real do documento da extensão ao Native Messaging, host compilado, EXE compilado, fila/histórico reais. Confirmados conectado aberto/oculto, enqueue oculto sem restaurar, cold start oculto, Open restaurando e preenchendo URL sem baixar, Open a frio sem download, pausa e conclusão FIFO. Quatro downloads reais em cada navegador.
- Doze MP4 de 77.676 bytes concluídos e disponíveis; SHA-256 de todos idêntico ao vídeo local servido. Nenhum pedido ao YouTube.
- Host compilado respondeu APP_CLOSED com PATH restrito ao System32 e sem iniciar a aplicação. FileVersion/ProductVersion do EXE e host: 0.9.9.1; extensão 0.9.9.1.
- Fontes empacotadas conferem com a compilação. 35 arquivos de transcrição/revisão/experimentos conferem com o checkpoint estável; motores, modelos, exportação e player intactos. EXEs 0.9.8.5 e 0.9.9 mantêm hashes originais.
- Fonte e candidata 0.9.9 já tinham validado regressões de transcrição/player; não foi executada inferência novamente nesta correção do Companion.

As verificações estão consolidadas em `checkpoints/v0.9.9.1/validation.json`, com hashes em `artifacts.json` e `build.json`. Logs e mídias ficam em `data/background-0991/`. Capturas reais do documento Companion com Conectado/Concluído em `checkpoints/v0.9.9.1/cold-download-complete.png` e `open-with-paused-queue.png`.

**Limites:** o teste automatizado abriu o documento real do popup e enviou comandos pela API real da extensão. A abertura programática não concede activeTab; o clique físico no botão da barra do Brave e a captura de URL da aba ficam para confirmação humana. Nenhum campo/estado/tarefa foi forjado para fingir sucesso. O Chrome não carregou a extensão pelo mecanismo automático do perfil separado e fica pendente; não foram contornadas restrições. O teste não altera a extensão do perfil Brave pessoal.

## Como testar no Brave

1. Na 0.9.9, escolha **Sair completamente** na bandeja antes de avaliar a nova candidata, evitando dois ícones de versões QA diferentes.
2. Execute **Abrir Horizonte 0.9.9.1.cmd** na pasta da candidata abaixo. Em Configurações > Instalar Companion > Copiar caminho, a pasta pertence à nova candidata e o alvo já é `.qa`.
3. Preferencialmente use um perfil Brave de testes. Em brave://extensions, carregue sem compactação a nova pasta `companion/extension`. A extensão aparece como **Horizonte Downloader Companion QA**, versão 0.9.9.1. Não reutilize a pasta instalada antiga da 0.9.9. Como o ID foi preservado, versões diferentes do Companion devem ficar em perfis diferentes; para substituir a QA antiga no mesmo perfil, carregue a nova pasta conscientemente.
4. Abra uma página de vídeo, abra o Companion e confirme **Conectado**. Com a janela oculta, Adicionar à fila deve manter a janela oculta. Depois use Sair completamente e repita para confirmar início discreto. Abrir no Horizonte restaura e preenche o link sem iniciar download.

Não é necessário instalar Python, FFmpeg ou modelos. Não mover a pasta depois do registro sem preparar novamente o host pelo assistente. Estado da validação foi arquivado em `qa-state-validation-20261021`, sem exclusões; o próximo uso cria uma fila QA nova. Históricos de produção e a pasta instalada 0.9.9 foram preservados.

Pasta da candidata:

```text
C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\4k-downloader-0.7\dist\HorizonteDownloader-0.9.9.1
```

## Arquivos alterados nesta correção

app/background.py
app/companion_assistant.py
app/companion_bridge.py
app/interface.py
app/ui.py
build-source-manifest.json
companion/extension/background.js
companion/extension/manifest.json
companion/extension/messages.js
companion/native_host.py
tools/build_code_update.py
tools/build_companion.py
tools/build_installer.py
tools/validate_browser_099.mjs

Novos: `companion/extension/native-target.js`, `companion/packaging.py`, `tests/test_companion_packaging_0991.py`, `tools/register_companion_qa.py`, receita/info Inno 0.9.9.1, documentação e checkpoint. Mudanças em UI/bridge/tray/host fora do empacotamento limitam-se à identificação de versão. Nenhuma funcionalidade nova implementada.
