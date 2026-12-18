# Horizonte Downloader 0.9.3 — candidata de teste

Esta candidata não tem assinatura digital. O Windows pode apresentar avisos de reputação. Confirme quem enviou o arquivo e compare seu SHA-256 com o arquivo `.sha256` recebido. No PowerShell, use `Get-FileHash -Algorithm SHA256` seguido do caminho do instalador. Não desative Defender, SmartScreen, Smart App Control ou outras proteções.

**Antes de encaminhar esta candidata:** consulte RELEASE-0.9.3.md. A revisão de fontes correspondentes de terceiros e o teste em outro Windows ainda precisam ser concluídos. A candidata não deve ser apresentada como distribuição aprovada.

1. Feche o Horizonte e o popup do Companion. Execute `HorizonteDownloader-Setup-0.9.3.exe`. A instalação é para seu usuário, sem exigir Python separado. O atalho de área de trabalho é opcional.
2. Abra o Horizonte pelo Menu Iniciar. Em **Configurações → Instalar Companion**, escolha Brave, Chrome ou Edge e abra a página de extensões pelo assistente.
3. Na página do navegador, ative **Modo do desenvolvedor**, clique em **Carregar sem compactação** (ou **Carregar descompactada**) e selecione a pasta exibida pelo Horizonte. Use **Copiar caminho** ou **Abrir pasta** para encontrá-la. Não selecione um arquivo dentro dela.
4. Abra o popup do Companion e clique em **Verificar conexão** no assistente. “Conectado” depende da comunicação com o aplicativo real. Se necessário, recarregue a extensão na página do navegador e tente novamente. Não abra simultaneamente um portátil antigo.
5. Para o primeiro teste, use um vídeo cujo download seja permitido. **Adicionar à fila** segue a preferência de início automático em Configurações. **Abrir no Horizonte** apenas traz o aplicativo e preenche o link. Confira o progresso e o arquivo concluído.
6. Para atualizar ou reparar a integração, feche o Horizonte e o popup e execute novamente o instalador. A instalação usa a mesma pasta; dados da família 0.9 são preservados.
7. Para remover, use **Configurações do Windows → Aplicativos → Horizonte Downloader → Desinstalar**. Fila, histórico, preferências e arquivos baixados permanecem. A extensão pode ser removida manualmente na página de extensões do navegador.

Pasta padrão do programa: `%LOCALAPPDATA%\Programs\Horizonte Downloader`.
Pasta dos dados: `%LOCALAPPDATA%\Horizonte Downloader 0.9`.
Pasta padrão da extensão: `%LOCALAPPDATA%\Programs\Horizonte Downloader\companion\extension`.

Windows 10 22H2 (19045+) ou Windows 11 x64. A transcrição em GPU exige driver NVIDIA compatível; CPU continua disponível. A edição completa inclui o modelo de transcrição e ocupa vários gigabytes.
