# Ambiente principal no E:

Projeto: E:\Automações\Horizonte Downloader\Projeto-Atual

Use `..\Ambiente-Horizonte.cmd` para abrir um terminal com Python/FFmpeg/Node, caches e temporários do E:.
Use `..\Desenvolver-Horizonte.cmd` para executar as fontes com dados de desenvolvimento separados e histórico copiado da base aprovada.
Use `..\Abrir-Horizonte-Aprovado.cmd` para o app aprovado 0.9.10.3 + Companion 0.9.10.4.
Use `..\Abrir-Candidata-0.9.12.cmd` para a candidata preservada.

## Build seguinte

O motor de build existente resolve sua raiz pelo próprio arquivo. Recursos/binários existentes são reutilizados sem reinstalação.
Escolha número e diretório novos quando houver pedido de uma nova versão. Não repetir nenhuma candidata anterior.
Exemplo, substituindo os dois valores antes de executar:

    .venv\Scripts\python.exe -B tools/build_code_update.py --version NOVA_VERSAO --qa --qa-host NOVO_HOST_QA --output-dir dist/NOVO_DIRETORIO --resource-checkpoint CHECKPOINT.json

O teste técnico já executado usou 0.9.12.1 e dist/Verificacao-Migracao-E. Não promover esse teste a versão funcional.
O instalador Inno Setup é uma instalação compartilhada no C: e permanece lá. Saídas dos scripts dinâmicos, dist, build-code, code-build e distribuicao-* são no E:.
Ambientes virtuais foram reconfigurados com Python privado 3.12.14; os launchers Windows foram regenerados a partir dos entry points instalados, sem downloads.

## Checkpoints e armazenamento

As tags históricas e seus manifestos continuam imutáveis. O checkpoint da raiz passa a registrar somente a migração verificada.
`.horizonte-layout.json` permite ao verificador reconhecer os recursos em pastas irmãs, mantendo a rejeição de caminhos arbitrários.
Não editar DLLs/modelos compartilhados por hardlink. Atualizações devem criar arquivos/ambientes novos, sem sobrescrita in-place.
Versões antigas conservam seus bytes e configurações históricas; não são o ambiente de compilação principal.

## Companion e dados

Carregar no navegador a extensão em dist/HorizonteDownloader-0.9.10.3-final/companion/extension para a base ou dist/HorizonteDownloader-0.9.12/companion/extension para a candidata.
Os hosts registrados exclusivamente no E: são com.horizonte.downloader.qa221004 e com.horizonte.downloader.qa221012; o ID da extensão permanece igual.
Os registros anteriores foram preservados. Perfis do navegador que ainda carregam a extensão antiga continuam utilizando o host antigo até recarregamento explícito.
Dados pessoais em AppData e exportações em Downloads não foram transferidos. As cópias dos dados QA preservam históricos/configurações; caminhos exclusivos do projeto foram atualizados somente nas cópias.

## Codex e remoção futura

Adicionar/abrir esta pasta como projeto local no Codex. Este projeto ChatGPT possui um espelho C: gerenciado; não há ferramenta disponível para trocar automaticamente sua raiz nem se deve alterar o banco interno do Codex.
O usuário deve aprovar a remoção após revisar ../Relatorios/RELATORIO-MIGRACAO.md e a lista exata de arquivos.
A instância original aberta no C: e os registros QA antigos que apontam para C: precisam ser resolvidos antes de eliminar esses caminhos. Não apagar instalações registradas manualmente.
