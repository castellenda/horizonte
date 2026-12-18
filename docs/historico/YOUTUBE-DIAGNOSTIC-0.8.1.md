# Diagnóstico YouTube — candidata de teste 0.8.1

Em 17/10/2026, o bloqueio de acesso foi reproduzido no executável 0.8.1 r2 e no executável 0.7 preservado. **Os downloads e transcrições do YouTube não foram restabelecidos.** A candidata melhora a explicação do erro e a verificação das dependências; não promete eliminar a exigência da plataforma.

## Evidências e limite da conclusão

- Base: `v0.8.1-r2-candidate`, fe1463eaf581c5500b31d43d25357bffaf0b3e27. Branch de trabalho: `fix/0.8.1-youtube`. Checkpoint inicial íntegro, arquivos do usuário preservados, sem backup integral.
- Artefato efetivamente inspecionado: `dist/HorizonteDownloader-0.8.1-r2/HorizonteDownloader-0.8.1.exe`, SHA-256 f80849ec0578df0e003f7dce016fa80b76e465bb404b37d54a61feddfdc3be54. Na pasta padrão de programas só foi localizada a instalação 0.6. Portanto, esta análise identifica o portátil r2 entregue neste projeto; não afirma ter identificado uma instalação 0.8.1 em outro caminho.
- Código yt-dlp extraído do arquivo PYZ dos executáveis 0.7 e r2: **2026.08.19**, além da conferência de metadados via `--runtime-check`. Ambos incluem EJS 0.8.0, seus módulos/scripts e Node v24.19.0.
- A nova candidata executou `--runtime-check` com PATH limitado a Windows/System32: versão do módulo importado, versão EJS esperada pelo yt-dlp, hashes SHA3-512 dos dois scripts correspondentes ao fornecedor, leitura dos recursos empacotados e execução Node com permissões restritas aprovados. Esse teste offline não é prova de resolução de um desafio real do YouTube.
- `extraction_options()` é compartilhado por download/fila e extração de áudio para transcrição: FFmpeg/Node locais, cache desativado, configuração externa e netrc desativados. Não há cliente YouTube forçado, cookies ou perfil de navegador. As diferenças de formato, timeout e tentativas entre vídeo e transcrição são anteriores e adequadas a cada operação.
- Comparação com `v0.7-approved`: runtime, transcrição e lock de dependências iguais; o worker ganhou o despacho da fila na 0.8, sem mudar as opções básicas. A revisão visual r2 não mudou o motor de extração.
- URL pública simples `https://www.youtube.com/watch?v=jNQXAC9IVRw`, sem playlist/mix: retorno `LOGIN_REQUIRED` nas respostas do player, com a mensagem de confirmação de acesso, nas versões 0.7/r2 e no código com diagnóstico. O log reconhece Node 24.19.0 e o provedor Node/EJS antes da recusa. O bloqueio ocorre antes de obter formatos; não há evidência de que ausência de JavaScript cause esta ocorrência. Não foi demonstrado que a atualização visual introduziu uma regressão de extração.
- A antiga amostra BaW_jenozKc respondeu indisponível, e 2lAe1cqCOXo respondeu privado. Esses resultados não foram confundidos com o bloqueio de confirmação. O segundo link público aqz-KE-bpKQ também foi bloqueado.
- Consulta oficial ao PyPI/releases: a versão estável mais recente disponível era 2026.8.19 e a dependência correspondente EJS era 0.8.0. Nenhum pacote foi atualizado. Não houve justificativa demonstrada para trocar dependências ou adotar nightly experimental.

## Alteração limitada

A recusa específica do YouTube recebe orientação consistente nos workers de download e transcrição, traduzida nos quatro idiomas. Na análise, essa mensagem não se perde atrás do erro genérico de endereço. Outros erros/extratores mantêm seu comportamento. O instalador agora executa o diagnóstico do EXE exato e compara versões de código embutido com o lock antes de empacotar. Layout, ícones, preferências, filas/agendamento, seleção de formatos, modelo e processamento local não foram alterados.

Nenhum cookie, sessão, netrc ou credencial foi consultado/importado. Os novos logs públicos conservam somente eventos, contagens e erros redigidos; não gravam catálogos brutos nem URLs assinadas de mídia. Não foram introduzidos tokens, proxies, rotação de clientes ou soluções de contorno.

## Validação executada

| Fluxo no executável empacotado | Resultado |
| --- | --- |
| Download individual YouTube | Bloqueado pela confirmação de acesso; nenhum arquivo aprovado |
| Dois links públicos da fila | Ambos bloqueados; agendamento/modelo e workers reais, sem afirmar teste de cliques públicos |
| Playlist YouTube de teste do yt-dlp | Listagem passou; transferência do item falhou por confirmação, zero verificados |
| Transcrição por URL YouTube | Bloqueada na extração de áudio, antes do Whisper |
| Extração de áudio YouTube | Bloqueada antes de obter formatos |
| Fila/playlist de mídia própria por HTTP local | Passou: quatro workers sequenciais, três registros, dois itens de playlist verificados |
| Extração de áudio MP3 de HLS próprio com codecs declarados | Passou, ffprobe e decodificação FFmpeg aprovados |
| Transcrição por arquivo local | Passou com inferência real, TXT/SRT, original preservado e navegação responsiva |
| Transcrição por HTTP local | Passou com inferência real, cancelamento e retomada sem repetir blocos, TXT/SRT |
| Interface do EXE nos quatro idiomas, escala 100% | Pixels correspondentes ao código: Baixar integral e Transcrever nos primeiros 800 pixels lógicos |

Suíte completa: 142 casos, 141 aprovados e um ignorado. Após acrescentar a proteção contra falso sucesso de playlist, cinco testes focados passaram (143 casos existentes no total). A suíte completa não foi repetida após essa adição exclusiva de teste. Um processo de playlist terminar com código zero não significa sucesso: conferir `verified` e `failed`; a amostra pública terminou com zero verificados e um erro.

Evidências locais: `data/youtube-diagnostic/`; relatório público `validation-986ef9f20762440ba5317d70820978ca/report.json`. Os primeiros processos restritos falharam/bloquearam por permissões do sandbox; testes válidos foram executados com temporários isolados e execução autorizada. O teste inicial de áudio apontou seleção incompatível no HLS direto sem codecs declarados; a amostra mestre usada pela suíte passou. Isso não gerou alteração do seletor.

## Artefatos e próximos passos legítimos

Candidata portátil: `dist/HorizonteDownloader-0.8.1-youtube-test/HorizonteDownloader-0.8.1.exe`, mantendo `_internal` completo ao lado. Instalador candidato: `distribuicao-0.8.1-youtube-test/`, EXE e partes `.bin` juntos. Versão de produto continua 0.8.1.0. Versões anteriores preservadas. Manifestos e diagnóstico do pacote registram dependências e hashes. Não instalar automaticamente sobre o aplicativo do usuário.

Para o YouTube: verificar manualmente o mesmo vídeo no navegador e atender ali às solicitações legítimas da plataforma; tentar novamente mais tarde; usar o download oficial quando oferecido/permitido ou arquivo local obtido de forma autorizada para transcrever. Autenticação no yt-dlp, se desejada, exige avaliação separada e autorização explícita para credenciais/sessões, com riscos de conta e privacidade explicados. Autenticar no navegador não garante acesso pelo aplicativo. Até nova validação pública bem-sucedida, manter o estado **bloqueado por exigência da plataforma neste ambiente**, sem atribuir certeza à causa de rede/IP ou prometer restauração.

Pendências preservadas: ciclo completo de instalação em Windows limpo, assinatura e revisão de fontes correspondentes para redistribuição pública. Não houve extração completa do novo instalador nem nova auditoria de outros provedores; a confirmação das dependências se baseia no EXE real executado, no manifesto de payload e na compilação verificada. Aprovação anterior não foi promovida.

Fontes oficiais: [requisitos EJS/Node](https://github.com/yt-dlp/yt-dlp/wiki/EJS), [release estável](https://github.com/yt-dlp/yt-dlp/releases/tag/2026.08.19), [metadados yt-dlp](https://pypi.org/pypi/yt-dlp/2026.8.19/json), [metadados EJS](https://pypi.org/pypi/yt-dlp-ejs/0.8.0/json).

Recursos imutáveis da candidata foram conferidos por hash antes da reutilização com links NTFS; 2.009 arquivos, 4.403.349.739 bytes de duplicação evitada, catálogos independentes. Instalador candidato gerado em três partes (2.992.980.315 bytes); não foi instalado automaticamente.
