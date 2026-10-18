# HORIZONTE DOWNLOADER 0.8.2 — REFINAMENTO VISUAL, CORREÇÃO DE MENUS E GERENCIAMENTO DE DOWNLOADS

## OBJETIVO PRINCIPAL

Atualizar o aplicativo existente **Horizonte Downloader 0.8.1 para a versão 0.8.2**, corrigindo problemas de interface e melhorando a experiência de gerenciamento dos downloads.

Esta atualização deverá preservar integralmente o funcionamento do aplicativo, incluindo o motor de downloads, a fila sequencial e a transcrição por IA.

**Prioridades:**
1. Implementar o redesign aprovado da tela Baixar.
2. Restaurar a prévia rica dos vídeos, com thumbnail e metadados.
3. Melhorar a organização e o gerenciamento da fila.
4. Corrigir os dropdowns com problemas de exibição.
5. Adicionar seleção múltipla, remoção de itens e limpeza do histórico.
6. Garantir estabilidade e evitar regressões.

Esta atualização é focada em **usabilidade, organização e correção de bugs**, sem adicionar funcionalidades grandes.

---

## 1. REGRAS OBRIGATÓRIAS

- Não reconstruir o aplicativo do zero.
- Não criar outro motor de downloads.
- Não substituir a arquitetura atual sem necessidade.
- Não alterar a integração do Whisper Turbo.
- Não alterar a identidade visual aprovada.
- Não modificar a logomarca geométrica verde.
- Não substituir os ícones atuais pelos ícones dos mockups.
- Preservar a ilustração de montanhas e sol da sidebar.
- Manter os quatro idiomas disponíveis.
- Preservar a extração de áudio, playlists, transcrição, histórico e funcionalidades existentes.
- Não antecipar a extensão de navegador planejada para a versão 0.9.
- Não alterar configurações globais do Windows.

O objetivo é melhorar a aplicação existente, não desenvolver outra interface independente.

---

## 2. CHECKPOINT E ECONOMIA DE CRÉDITOS

Antes de modificar qualquer arquivo:

1. Identificar a versão 0.8.1 mais recente e funcional.
2. Consultar o checkpoint Git aprovado.
3. Consultar AGENTS.md, PROJECT_STATE.md, BUILD.md e TESTS.md, caso existam.
4. Verificar o estado atual do repositório.
5. Criar uma branch ou checkpoint incremental seguro.
6. Trabalhar somente nos componentes envolvidos nesta atualização.

**Não executar nova auditoria integral do aplicativo caso a arquitetura já esteja documentada.**

Não duplicar desnecessariamente modelos Whisper, ambientes virtuais, instaladores ou pastas completas do projeto.

Preservar os arquivos e versões anteriores.

Não apagar ou mover backups existentes sem autorização.

---

# PARTE A — REDESIGN DA TELA BAIXAR

## 3. RESTAURAR A PRÉVIA COMPLETA DO VÍDEO

Uma das funcionalidades visualmente mais importantes das versões anteriores foi removida durante a reorganização da interface.

Quero restaurar o painel de prévia que exibia a thumbnail, o título e os dados do vídeo.

Após analisar um link válido, mostrar:

- Thumbnail original do vídeo.
- Título completo, com truncamento visual e tooltip quando necessário.
- Nome do canal ou autor, quando disponível.
- Duração.
- Plataforma.
- Tamanho estimado, quando disponível.
- Indicação de vídeo ou playlist.

**A prévia deve ficar na parte superior da tela Baixar, integrada ao fluxo de downloads.**

Utilizar como referência visual o layout aprovado que será anexado a esta solicitação.

A prévia deve ocupar um card compacto, sem reconstruir o card grande das versões antigas.

Não utilizar thumbnails genéricas quando a imagem real estiver disponível.

O download da thumbnail não deve bloquear a interface nem impedir o download caso a imagem falhe.

Reutilizar o mecanismo existente de obtenção de metadados, evitando consultas duplicadas ao provedor.

## 4. FLUXO PRINCIPAL DE DOWNLOAD

Manter a nova estrutura compacta:

**Região superior**
- Campo para colar link.
- Botão Adicionar à fila.
- Opção Colar vários links de uma vez.
- Ação secundária Analisar link.

**Região intermediária**
- Prévia do vídeo, quando analisado.
- Conteúdo.
- Resolução.
- Formato.
- Destino.

**Região inferior**
- Lista central dos downloads.

O usuário deverá conseguir baixar um vídeo ou adicionar vários links sem utilizar duas ferramentas diferentes.

Preservar dois caminhos:

**Download rápido**
Colar link → Adicionar à fila → Análise automática → Download.

**Download com conferência**
Colar link → Analisar → Visualizar thumbnail e informações → Escolher preferências → Adicionar à fila.

Ao adicionar um item analisado, reutilizar seus metadados em vez de repetir desnecessariamente toda a análise, quando tecnicamente possível.

Playlists devem continuar funcionando e seus itens devem ser integrados ao mesmo gerenciador de filas.

---

# PARTE B — ORGANIZAÇÃO E GERENCIAMENTO DA FILA

## 5. CORRIGIR A ORDEM VISUAL DOS DOWNLOADS

Atualmente, os novos downloads aparecem na parte inferior da lista, exigindo que o usuário role para encontrá-los.

Modificar a apresentação da fila para priorizar os itens recentes e ativos.

**Comportamento desejado:**

1. O item em download deve permanecer em posição de destaque no topo.
2. Os itens aguardando devem ficar facilmente visíveis, com os mais recentemente adicionados apresentados primeiro quando essa ordenação visual estiver selecionada.
3. Os downloads concluídos devem permanecer disponíveis abaixo ou no filtro correspondente.
4. Os downloads com erro devem ser identificados claramente.

**Importante:** a ordenação visual não deve alterar silenciosamente a ordem real de processamento.

A fila continuará sequencial, com um download ativo por vez e processamento FIFO, salvo quando houver uma ação explícita de reordenação já suportada.

Se necessário, mostrar a posição real de execução dos itens aguardando.

Novos itens devem aparecer imediatamente na interface, sem exigir atualização manual.

## 6. MELHORAR O VISUAL DOS ITENS DA FILA

Cada download deverá ocupar uma linha compacta, contendo:

- Checkbox de seleção.
- Thumbnail do vídeo, quando disponível.
- Título.
- Formato e resolução.
- Status.
- Progresso, quando estiver baixando.
- Ações contextuais compactas.

Reutilizar thumbnails e metadados já obtidos pelo aplicativo.

Não executar novas consultas ao YouTube apenas para redesenhar a lista.

Exibir estados claros:

- Aguardando.
- Analisando.
- Baixando.
- Processando.
- Concluído.
- Falhou.
- Cancelado.

Quando um download estiver concluído, permitir abrir o arquivo ou a pasta.

Quando falhar, permitir consultar os detalhes da falha e utilizar a opção de tentar novamente, se já suportada.

Manter ações secundárias discretas.

Os títulos longos não devem desorganizar a interface.

## 7. SELEÇÃO MÚLTIPLA DE DOWNLOADS

Adicionar checkboxes aos itens da lista.

Permitir:

- Selecionar um item.
- Selecionar vários itens.
- Desmarcar itens.
- Exibir quantidade selecionada.
- Remover os itens selecionados da lista.

Adicionar um botão:

**Remover selecionados (N)**

O botão deverá permanecer desabilitado quando não houver nenhum item selecionado.

Não remover automaticamente arquivos físicos do computador.

A remoção deverá afetar os registros correspondentes da fila ou da lista, sem excluir os vídeos baixados.

Itens atualmente em processamento não podem ser removidos de maneira insegura. Exigir cancelamento adequado ou impedir a remoção até a conclusão.

Se houver filtros ativos, deixar claro quais itens estão selecionados, evitando remoções inesperadas de itens ocultos.

## 8. LIMPAR CONCLUÍDOS

Preservar a ação "Limpar concluídos".

Ela deverá remover os registros concluídos da visualização da fila, sem excluir arquivos físicos.

Não alterar indevidamente o histórico persistente se ele for mantido separadamente.

Exibir confirmação quando necessário.

Atualizar a interface imediatamente após a ação.

## 9. LIMPAR HISTÓRICO

Adicionar uma função de limpeza na aba Histórico.

O usuário deverá poder limpar os registros do histórico, preferencialmente com:

- Limpar histórico.
- Confirmação da ação.
- Informação explícita de que os arquivos baixados não serão apagados.

**Regra importante:**

Limpar o histórico não deve excluir vídeos, áudios, transcrições ou outros arquivos salvos no computador.

Preservar as configurações do aplicativo.

Não confundir a limpeza da fila com a limpeza do histórico persistente.

Executar a operação de forma segura e atualizar imediatamente a interface.

---

# PARTE C — CORREÇÃO DOS DROPDOWNS

## 10. PROBLEMA IDENTIFICADO

Os menus de seleção estão apresentando comportamento visual incorreto.

Foram observados problemas nos campos:

**Tela Baixar**
- Conteúdo.
- Resolução.
- Formato.

**Tela Transcrever**
- Idioma.
- Processamento.
- Exportar como.

Verificar também os seletores existentes em Configurações.

Atualmente alguns menus:

- Mostram apenas uma opção por vez.
- Exigem movimentos de mouse ou rolagem para revelar opções ocultas.
- Apresentam áreas vazias e faixas escuras.
- Podem abrir em posições inadequadas.
- Não exibem corretamente a lista completa.

## 11. CORREÇÃO DOS COMPONENTES

Investigar a configuração atual dos componentes QComboBox/PySide6 e seus estilos.

Verificar:

- Altura do popup.
- Configurações da view interna.
- Quantidade máxima de itens visíveis.
- Comportamento da barra de rolagem.
- QSS aplicado aos controles.
- Clipping.
- Restrições de geometria.
- Posicionamento em relação à janela.
- Escala DPI do Windows.

**Resultado esperado:**

Ao clicar em um seletor, as opções devem aparecer em uma lista vertical legível, com altura adequada.

O menu deverá:

1. Mostrar múltiplas opções simultaneamente quando houver espaço.
2. Utilizar rolagem somente quando necessária.
3. Destacar claramente a opção selecionada.
4. Funcionar com mouse e teclado.
5. Não exibir faixas escuras ou áreas vazias inexplicáveis.
6. Não ultrapassar indevidamente os limites da tela.
7. Ajustar a posição de abertura quando estiver próximo à borda inferior da janela.

Não reconstruir manualmente todos os dropdowns se o problema puder ser corrigido na configuração ou estilização do componente existente.

Preservar os ícones, cores e comportamento funcional dos seletores.

## 12. RESPONSIVIDADE

Testar os menus e demais componentes em:

- 1920×1080.
- 1366×768.
- Escala Windows de 100%.
- Escala de 125%.
- Escala de 150%.

Verificar também o comportamento em janelas redimensionadas.

Não corrigir esses problemas simplesmente aumentando a janela mínima.

---

# PARTE D — PRESERVAÇÃO DA TELA TRANSCREVER

## 13. NÃO ALTERAR O MOTOR DE IA

A transcrição com Whisper Turbo já está funcional.

Preservar integralmente:

- Transcrição por URL.
- Transcrição por arquivo local.
- Processamento GPU/CPU.
- Seleção de idioma.
- Exportação TXT/SRT.
- Cancelamento e retomada.
- Arquivos temporários.
- Barras de progresso.

A alteração na tela Transcrever deverá se limitar à correção dos menus de seleção que apresentam problemas.

Preservar o redesign compacto aprovado anteriormente.

Não modificar o pipeline de transcrição.

---

# PARTE E — ESTABILIDADE DOS DOWNLOADS

## 14. PRESERVAR A INTEGRAÇÃO COM YT-DLP

Não alterar desnecessariamente:

- yt-dlp.
- FFmpeg.
- EJS/Node.
- Extratores.
- Gerenciamento de formatos.
- Lógica de fila.
- Integração com Whisper.

Recentemente foi identificado um bloqueio temporário de solicitações do YouTube associado à conexão utilizada nos testes.

O acesso voltou a funcionar após um intervalo, sem evidência de necessidade de alteração no código.

Portanto:

- Não implementar autenticação ou cookies nesta atualização.
- Não atualizar dependências sem justificativa técnica.
- Não adicionar tentativas automáticas agressivas.
- Não repetir dezenas de testes reais no YouTube.
- Utilizar mídias e servidores HTTP locais nos testes automatizados.
- Reservar poucos testes reais autorizados para a validação final.

Preservar o tratamento de erros já existente.

Não alterar o comportamento de outros provedores que estejam funcionando.

---

# PARTE F — TESTES

## 15. TESTES DE INTERFACE

Validar:

- Prévia com thumbnail.
- Título e metadados.
- Campo de link.
- Botões principais.
- Preferências rápidas.
- Menus de conteúdo, resolução e formato.
- Menus de idioma, processamento e exportação.
- Lista central compacta.
- Responsividade.
- Layout aprovado.

Sempre que possível, comparar visualmente os resultados com a imagem de referência fornecida.

## 16. TESTES DE FILA

Validar:

- Download individual.
- Múltiplos links.
- Playlist.
- Ordem real de processamento.
- Ordem de exibição.
- Adição de novos itens durante um download.
- Item ativo destacado.
- Conclusão.
- Falha.
- Cancelamento.
- Seleção por checkbox.
- Remoção de vários registros.
- Limpeza de concluídos.
- Persistência após reiniciar o programa, conforme o comportamento previsto.

Garantir que ações de limpeza não apaguem arquivos físicos.

## 17. TESTES DE HISTÓRICO

Validar:

- Exibição de registros existentes.
- Limpeza de histórico.
- Confirmação da ação.
- Preservação dos arquivos baixados.
- Persistência correta após reiniciar o aplicativo.

## 18. TESTES DE REGRESSÃO

Executar testes proporcionais às alterações realizadas.

Priorizar automações locais e mocks.

Verificar:

- Downloads.
- Extração de áudio.
- Playlists.
- Transcrição por URL.
- Transcrição por arquivo local.
- Configurações.
- Quatro idiomas.
- Histórico.

Não considerar um teste aprovado caso não tenha sido executado.

Registrar claramente pendências e limitações.

---

# PARTE G — COMPILAÇÃO

## 19. GERAR VERSÃO 0.8.2

Depois das correções:

1. Atualizar a identificação para Horizonte Downloader 0.8.2.
2. Compilar o aplicativo a partir do código correto.
3. Verificar que os novos recursos estão no executável.
4. Gerar o instalador Windows.
5. Preservar os builds e checkpoints anteriores.
6. Não instalar automaticamente por cima da versão aprovada.
7. Confirmar que os modelos Whisper e dependências permanecem intactos.
8. Não duplicar arquivos de vários gigabytes sem necessidade.
9. Atualizar os documentos técnicos e checkpoint Git após a validação.

## 20. RELATÓRIO FINAL

Entregar um relatório breve contendo:

- Arquivos modificados.
- Alterações visuais.
- Correções funcionais.
- Resultado dos testes.
- Bugs encontrados.
- Pendências.
- Localização do executável.
- Localização do instalador.
- Estado do checkpoint Git.

Não produzir relatórios extensos ou repetir diagnósticos já documentados sem necessidade.

---

# CRITÉRIO FINAL DE APROVAÇÃO

A versão **Horizonte Downloader 0.8.2** deverá apresentar:

- Interface de download baseada no redesign aprovado.
- Thumbnail e metadados novamente disponíveis.
- Fila compacta com itens ativos e recentes facilmente visíveis.
- Ordem de processamento preservada.
- Seleção múltipla por checkbox.
- Remoção de registros selecionados.
- Limpeza de downloads concluídos.
- Limpeza segura do histórico.
- Dropdowns funcionando corretamente.
- Preservação do visual e dos ícones atuais.
- Nenhuma regressão nos downloads ou transcrições.

**Prioridade absoluta: corrigir a experiência de uso sem comprometer o funcionamento existente.**

Execute as correções, testes e compilação necessários, respeitando o escopo e evitando consumo desnecessário de créditos e armazenamento.