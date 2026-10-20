# Horizonte Downloader 0.9.6 — revisão, seleção e sincronização

Base preservada: dcc88e6 / v0.9.5-transcription-review-candidate. Nova entrega sequencial: pasta dist/HorizonteDownloader-0.9.6, EXE HorizonteDownloader-0.9.6.exe; produto 0.9.6, arquivo 0.9.6.0. Sem instalador novo. Política permanente em AGENTS.md e RELEASE_VERSIONS.md; não sobrescrever entregas, nem excluir builds sem autorização. As candidatas antigas consideradas obsoletas para os novos testes estão relacionadas nesse documento, preservadas.

## Diagnóstico e correção

Dois comportamentos confirmados no código anterior explicavam a discrepância: contexto automático de dois segundos e associação do clique/seleção a uma fala interna, enquanto o cabeçalho mostrava o intervalo agregado do parágrafo. A seleção era reduzida a IDs de segmentos e não conservava as posições dos caracteres, portanto não permitia corrigir exclusivamente as palavras destacadas.

O cálculo do offset de 300s do recorte já seguia a referência original. Ele foi mantido e testado amostra por amostra, sem introduzir deslocamento arbitrário. Também já se usava a fonte do projeto carregado: esse vínculo foi preservado, testado contra a troca da URL de entrada e reforçado com verificação de identidade quando o projeto a possui. Não se deve atribuir todas as diferenças ao backend ou declarar um erro de offset não reproduzido.

O player agora prepara exatamente o intervalo selecionado, por padrão sem contexto. O dispositivo Windows recebe início e fim explícitos em milissegundos; o fim não depende da frequência do timer da interface. Pausar conserva a posição real consultada no dispositivo. Áudio incompleto não é apresentado como se cobrisse todo o intervalo. Mídia alterada/ausente não é substituída pela URL ou arquivo atual do formulário.

## Revisão

- **Timecode completo:** clicar no cabeçalho seleciona o intervalo integral ali exibido, do início ao fim, independentemente da quebra visual de linhas. Retornar a esse modo restaura o destaque completo.
- **Trecho selecionado:** posições UTF-16 reais identificam cada região do corpo, inclusive emoji, palavras repetidas, acentos e seleções entre segmentos/parágrafos. Somente essas regiões são substituídas. Cabeçalhos, locutores, originais e tempos permanecem separados/protegidos.
- **Falas internas:** lista secundária expansível, preservada; não é um terceiro modo principal. Permite revisar um segmento técnico sem redefinir o intervalo agregado do cabeçalho.
- A reprodução da seleção usa as palavras alinhadas quando os dados são utilizáveis. Ausência de tempos, score abaixo do limiar conservador, palavras sem alinhamento ou texto já corrigido resultam em aviso e intervalo aproximado das falas. Esse limiar não garante precisão perceptiva. Não se cria alinhamento novo para palavras editadas; selecionar parte de uma palavra utiliza seus limites temporais integrais.
- Edição entre segmentos é uma revisão única/desfazível: insere a substituição na primeira região, remove apenas os demais caracteres selecionados e mantém prefixos/sufixos de todos os segmentos. Os IDs e timestamps originais sobrevivem. Trechos totalmente removidos podem ficar com texto editado vazio; não se apagam segmentos do documento original.
- Salvar, reabrir e exportar TXT/SRT/VTT/JSON utilizam a camada de revisão, sem invocar modelos. Resultados anteriores da 0.9.5 são carregados sem migração destrutiva. Uma revisão nova com segmento esvaziado deve ser aberta na 0.9.6; o validador antigo da 0.9.5 não aceita esse caso, embora os originais e o desfazer permaneçam disponíveis na nova versão.

## Apresentação e mídia

Timecodes exclusivamente #62C5E8, itálicos e peso médio. Locutor 1 #E98ACF; locutor 2 #E6B65E; demais cores distintas, associadas aos IDs estáveis. Identidades indefinidas permanecem neutras com candidatos/sobreposição visíveis; corpo neutro em um único documento contínuo.

Waveform funcional de amplitude real do PCM: amostragem limitada por coluna para baixo consumo, indicador ligado ao relógio do dispositivo, região selecionada, parte reproduzida e navegação por clique. Não representa uma análise exaustiva de cada pico de arquivos longos. A imagem superior continua sendo quadro local/waveform, não vídeo contínuo. Prévia de vídeo exige o arquivo associado disponível.

Contexto opcional de dois segundos, limitado à mídia; o painel distingue seleção e reprodução efetiva. Reprodução contínua é explícita e termina no fim da mídia disponível, que pode ser apenas o recorte em cache, não o episódio inteiro.

Novos resultados por URL guardam sua referência de origem no projeto. Quando reconhecida, Abrir na origem utiliza o ponto de partida no navegador, por ação do usuário, preservando parâmetros de acesso. Não há controle de parada automática externa. Resultados antigos sem essa referência não usam a URL atual do formulário como substituta. O navegador/plataforma decide disponibilidade e autenticação; não há contorno de restrições, cookies ou credenciais.

Referências oficiais dos links de início: [Vimeo](https://help.vimeo.com/hc/en-us/articles/12425821012497-Start-playback-at-a-specific-timecode), [YouTube](https://help.youtube.com/support/youtube/bin/answer.py?answer=57741&topic=16647). Foram consultadas somente documentações; não se executaram downloads/testes públicos.

## Arquivos alterados

- app/review_player.py: limites nativos, contexto opcional, contínuo, waveform, identidade e link externo.
- app/review_selection.py: posições reais, mapeamento conservador de palavras e correção transacional.
- app/transcription_review.py: dois modos, falas internas, destaque, seleção livre e cores.
- app/transcription_project.py: cabeçalhos com formatos separados e revisões com trechos esvaziados.
- app/advanced_controls.py: edição de seleção/persistência e correção preservadas.
- app/advanced_engine.py e app/transcription.py: somente uma referência URL adicionada aos metadados da fonte; parâmetros/modelos de reconhecimento e extração inalterados.
- app/interface.py e app/ui.py: identificação 0.9.6; main.py e app/review_check_096.py: QA opt-in.
- tools/build_code_update.py: nome/versão 0.9.6 e recusa de diretório existente; não redistribuir host antigo com configuração incompatível.
- Traduções nos quatro idiomas, testes, política e documentos/checkpoint.

## Validação e limites

Evidências detalhadas em checkpoints/v0.9.6/validation.json; arquivos temporários, áudio e screenshots apenas em data/review-096, ignorados pelo Git. A suíte final e o EXE final foram testados separadamente. Resultados automáticos não substituem aprovação humana do áudio/layout, nem medem WER/DER.

O QA reproduziu 12 segundos completos no dispositivo Windows e comparou PCM exato no início/meio/fim e com offset de 300s. O resultado já existente do podcast foi reaberto sobre sua cópia, sem repetir Whisper/pyannote, e o recorte preparado foi comparado à mídia em cache associada. O vídeo original não estava disponível no caminho salvo nesta sessão; não foi substituído por outro arquivo, nem se declara teste de vídeo contínuo. O áudio em cache existente permitiu a revisão correta.

Os testes por URL usam HTTP em 127.0.0.1, nunca consultas repetidas ao YouTube. Abertura externa do navegador foi validada por construção do endereço em testes locais, sem abrir a plataforma pública. O alinhador avançado continua validado para português; os quatro idiomas são da interface. Monitores físicos/DPI variados e precisão audiovisual perceptiva continuam pendentes.

Ambientes, modelos, recursos imutáveis e caches reutilizados. Companion/Native Messaging, extratores, download/fila/histórico e registros instalados não foram alterados. Esta candidata possui estado isolado e não promove/instala um novo Companion. O host histórico exige o basename 0.9.3; por isso ele não é copiado com uma configuração incompatível nem se disfarça o EXE novo com o nome antigo. Integração promovida com novo nome exigirá etapa própria de atualização/teste do host, preservando protocolo/IDs. Não houve teste manual de envio pelo Brave nesta etapa.

## Abrir

Abra Abrir Horizonte 0.9.6.cmd na pasta dist/HorizonteDownloader-0.9.6. Feche a candidata anterior para distinguir as janelas. Dependência avançada aponta aos ambientes/modelos já existentes neste computador; não é pacote independente para outro PC. Sem execução em segundo plano, atualização automática ou instalador novo. Checkpoint técnico v0.9.6-candidate; aprovação humana pendente.

## Resultado final

289 testes aprovados e um ignorado (290 executados). EXE final: cinco cenários reais de transcrição, download normal local de 1.638.486 bytes, falha de dependência controlada; player/revisão em 16 combinações de idioma/tamanho. Trecho de 12s: parada nativa em 12.000 ms, erro de limite observado 0 ms. As comparações PCM são exatas para as amostras testadas, sem promessa de precisão perceptiva absoluta.

| Cenário no EXE | Tempo (s) |
|---|---:|
| simple-url | 3.73 |
| advanced-url | 19.20 |
| simple-local | 2.72 |
| advanced-local | 17.73 |
| cancel-resume | 21.36 |

SHA-256 do EXE: 1db417d4d7cf778094db3a0bd70ca29cdba1872ce706521e9c1c4a094fa5abc2.
