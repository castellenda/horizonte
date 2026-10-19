# 0.9.5 — etapa 1, protótipo isolado

Estado: reconhecimento, alinhamento português, associação, TXT/JSON e retomada executados. **Diarização ainda não aprovada.** O Community-1 não foi executado porque falta uma cópia local obtida com aceite autorizado. O backend alternativo público foi avaliado e reprovado por fragmentar as vozes. Não integrar à interface nem distribuir como recurso pronto.

O aplicativo continua 0.9.4, com todos os arquivos de `app/`, Companion e dependências originais preservados. Este pacote não é importado pelo aplicativo. Nenhum instalador ou EXE novo.

## Uso local

Executar da raiz do repositório. Ambiente experimental: `data/diarization-095/env`; dados e modelos ficam em `data/diarization-095`, excluídos do Git. Nunca instalar estes requisitos em `.venv`, Python global ou outro aplicativo.

```powershell
data\diarization-095\env\Scripts\python.exe experiments\diarization095\pipeline.py --input "C:\caminho\gravacao.wav" --run data\diarization-095\runs\gravacao-1 --alignment-model data\diarization-095\models\alignment --diarization-model data\diarization-095\models\community-1 --device cuda
```

Esse comando é o caminho principal pretendido, **não validado com Community-1**. Aceite as condições na [página oficial](https://huggingface.co/pyannote/speaker-diarization-community-1). Pode fornecer uma cópia local já autorizada ou executar pessoalmente, em terminal interativo:

```powershell
data\diarization-095\env\Scripts\python.exe experiments\diarization095\prepare_community.py --conditions-already-accepted
```

O token de leitura é solicitado ocultamente pelo terminal, só para esse download, sem login persistente. Não colocar token em argumentos, conversa, arquivo, log ou instalador. Esse preparador ainda não foi exercido com credenciais. A inferência usa modelos locais e modo offline; não busca credenciais pessoais. Os pesos principais publicados somam aproximadamente 32,8 MB, além da documentação. Eles não foram baixados nesta etapa.

O caminho alternativo já testado usa `--backend experimental-embeddings --embedding-model data/diarization-095/models/embedding`. É somente uma comparação técnica com limitações conhecidas; não representa Community-1 nem identificação confiável de pessoas.

## Componentes e compatibilidade

Python 3.12.14, torch/torchaudio 2.8.0, torchvision 0.23.0, CUDA do wheel 12.8, torchcodec 0.7.0, WhisperX 3.8.6, pyannote.audio 4.0.7 e transformers 4.57.6. Versões completas em `requirements-resolved.txt`. `pip check` passou e CUDA foi detectado na RTX 4090/24 GB. Nenhum toolkit ou PATH global foi instalado/alterado.

O reconhecimento chama **o `app.transcription.execute` existente, sem mudanças**, no Python original e com armazenamento isolado. Reutiliza o mesmo Turbo CTranslate2 de 1,618 GB. O áudio é convertido pelo FFmpeg já disponível. WhisperX só faz alinhamento, sem substituir o reconhecimento. PyTorch e CTranslate2 rodam em processos separados para evitar conflitos de DLLs CUDA.

TorchCodec não conseguiu carregar seu decodificador compartilhado neste Windows. Não modificamos o FFmpeg: o áudio PCM 16 kHz mono é enviado como tensor, alternativa suportada pelo pyannote e efetivamente testada com o WeSpeaker. Isso não comprova ainda a execução do Community-1.

Tamanho medido: ambiente novo aproximadamente 8,41 GB; alinhador português 1,262 GB; WeSpeaker 26,65 MB. O Turbo existente não foi duplicado. Temporários de instalação já concluída/interrompida foram removidos apenas de `data/diarization-095/tmp`. Modelos têm revisão e SHA-256 em `data/diarization-095/models/provenance.json` e no checkpoint compacto.

## Dados, progresso e recuperação

JSON independente de Qt: falas com início/fim em segundos, texto original do ASR, tempos originais do Whisper, palavras alinhadas, locutor/candidatos, ambiguidades e sobreposição. Palavras ausentes/incompatíveis ficam sem intervalo; não interpolamos um tempo como se fosse medido. `alignment_score` é escore bruto do alinhador, não probabilidade ou confiança percentual. Se todas as palavras têm alinhamento, o intervalo da fala usa seus limites; caso contrário, mantém o intervalo original identificado como fallback.

IDs são locais à gravação. `confirmed_name` e `name_hypotheses` são campos distintos. `document.rename` altera um único cadastro e todos os segmentos passam a exibir esse nome na exportação, sem retranscrever. Não há identificação biométrica entre arquivos nem sugestões de nomes implementadas.

Progresso real por etapa; carga do modelo e operações sem contador permanecem indeterminadas. A associação conserva múltiplos candidatos; não atribui a voz mais próxima no silêncio. O backend alternativo exporta `overlap: null`, pois não sabe detectar sobreposição. Community-1 tem adaptador para anotações normais e exclusivas, preservando a anotação normal para não esconder sobreposição; adaptador ainda sem inferência real.

Para cancelar, criar um arquivo `cancel` na pasta da execução. Somente o subprocesso pertencente ao protótipo é encerrado, com prazo para gravar resultados. ASR mantém seus blocos; alinhamento mantém palavras de segmentos já concluídos. Para retomar explicitamente, remover esse marcador e repetir o mesmo comando. Identidade da entrada, configuração, modelos e implementação, além dos hashes de cada etapa, impedem reutilizar dados incompatíveis. Não existe cancelamento instantâneo garantido dentro de um kernel GPU. Resultados e áudio ficam na pasta da execução para revisão; não há limpeza de dados pessoais ou do aplicativo.

## Licenças e fontes

- [WhisperX](https://github.com/m-bain/whisperX/blob/main/LICENSE): BSD-2-Clause; preservar avisos na distribuição.
- [pyannote.audio](https://github.com/pyannote/pyannote-audio/blob/develop/LICENSE): MIT; modelo e biblioteca têm condições distintas.
- [Alinhador português](https://huggingface.co/jonatasgrosman/wav2vec2-large-xlsr-53-portuguese): Apache-2.0 declarado no model card, baseado em XLSR/Common Voice.
- [WeSpeaker](https://huggingface.co/pyannote/wespeaker-voxceleb-resnet34-LM): CC-BY-4.0 declarado no model card; atribuição e termos da origem devem acompanhar futura redistribuição.
- [Community-1](https://huggingface.co/pyannote/speaker-diarization-community-1): CC-BY-4.0 e acesso condicionado a aceite/compartilhamento de contato pelo titular da conta. Nenhum aceite foi feito em nome do usuário.

Estas verificações não liberam um futuro instalador: conferir avisos de todas as dependências e condições dos modelos/datasets antes de redistribuir. As pendências anteriores de distribuição não foram alteradas.

## Testes e próximos passos

19 testes unitários locais; seis execuções preliminares reais em amostras TTS controladas (1/2/3 vozes, retorno da mesma voz, sobreposição e repetição de 406 s), duas execuções finais CPU/GPU e cancelamento/retomada. Resultados e limites em `checkpoints/v0.9.5-stage1/validation.json` e `RELEASE-0.9.5-STAGE1.md`.

Exemplos reais do teste sintético: `data/diarization-095/runs/final-two-cuda/transcript.txt` e `transcript.json`. Contêm sete grupos estimados para duas vozes reais: são evidência da falha do backend alternativo, não uma demonstração aprovada de precisão. Nenhuma mídia, transcrição, credencial, venv ou peso foi versionado.

Após obter o Community-1 autorizado: executar a mesma matriz, acrescentar uma conversa natural local autorizada e anotação humana para precisão temporal/erros de locutor. Comparar CPU/GPU e sobreposição sem fixar artificialmente o número de pessoas para atingir o resultado esperado. Só promover após resultados adequados.

Integração futura: acrescentar opções funcionais na coluna esquerda, reaproveitar os eventos reais e mostrar o texto/tempos/locutores na direita. Renomear usa o cadastro por ID; revisão não refaz ASR. TXT/SRT simples atuais permanecem intactos; SRT/VTT estruturados podem consumir os intervalos em segundos. Sugestões contextuais e identificação por voz entre arquivos são trabalhos separados. Nenhum controle novo de interface foi criado.
