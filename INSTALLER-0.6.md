# Instalador 0.6

O candidato é produzido com PyInstaller e Inno Setup, usando o código e as dependências isoladas desta pasta. O modelo Large-v3 Turbo e as bibliotecas CUDA/cuDNN estão incluídos; não há download do modelo no primeiro uso. Computadores sem GPU compatível podem usar CPU.

Execute `distribuicao/HorizonteDownloader_Setup_0.6.exe` mantendo os dois arquivos `.bin` da mesma pasta junto dele. Copie a pasta inteira ao transportar o instalador. A instalação por usuário utiliza LocalAppData, identidade separada da 0.5, menu Iniciar, atalho opcional e desinstalador. Os downloads ficam fora da instalação.

O instalador não tem assinatura digital. Não desative as proteções do Windows. A validação em Windows limpo não foi executada. Consulte RELEASE-0.6.md e release-report-0.6.json para o resultado efetivo do teste de instalação.

Este é um candidato de teste: os avisos de licença foram reunidos, mas a auditoria de fontes correspondentes de FFmpeg/Qt e dependências ainda impede considerá-lo liberado para redistribuição pública.
