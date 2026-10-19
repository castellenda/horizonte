# 0.9.5 — etapa 1, protótipo isolado

Estado atual: **Community-1 executado e prova de conceito funcional**, com seis casos sintéticos CPU/GPU e o recorte autorizado 05:00–10:00 de um podcast natural. Consulte RELEASE-0.9.5-COMMUNITY1.md e checkpoints/v0.9.5-community1. Qualidade natural ainda depende de revisão humana; não integrar à interface nem distribuir como recurso pronto. O backend alternativo WeSpeaker anterior permanece reprovado por fragmentar as vozes.

O aplicativo continua 0.9.4, com todos os arquivos de `app/`, Companion e dependências originais preservados. Este pacote não é importado pelo aplicativo. Nenhum instalador ou EXE novo.

## Uso local

Executar da raiz do repositório. Ambiente experimental: `data/diarization-095/env`; dados e modelos ficam em `data/diarization-095`, excluídos do Git. Nunca instalar estes requisitos em `.venv`, Python global ou outro aplicativo.

```powershell
data\diarization-095\env\Scripts\python.exe experiments\diarization095\pipeline.py --input "C:\caminho\gravacao.wav" --run data\diarization-095\runs\gravacao-1 --alignment-model data\diarization-095\models\alignment --diarization-model data\diarization-095\models\community-1 --device cuda
```

Esse é o caminho principal agora exercido com Community-1. O titular da conta já aceitou as condições na [página oficial](https://huggingface.co/pyannote/speaker-diarization-community-1), confirmou o login e autorizou o download. Para outro ambiente, pode fornecer uma cópia local já autorizada ou executar pessoalmente, em terminal interativo:

```powershell
data\diarization-095\env\Scripts\python.exe experiments\diarization095\prepare_community.py --conditions-already-accepted
```

Esse preparador solicita token ocultamente, só para o download, sem login persistente; ele próprio não foi exercido com credenciais. Na máquina atual o login foi feito pela biblioteca oficial numa janela de senha local e confirmado com hf.exe auth whoami, com cache dedicado do usuário fora do projeto. O download autorizado usou esse cache e confirmou acesso ao repositório. Foram baixados 32.832.557 bytes com revisão/hashes registrados. Não colocar token em argumentos, conversa, código, logs ou instalador. A inferência usa modelos locais/offline e não precisa do cache de login nos workers.

O caminho alternativo já testado usa `--backend experimental-embeddings --embedding-model data/diarization-095/models/embedding`. É somente uma comparação técnica com limitações conhecidas; não representa Community-1 nem identificação confiável de pessoas.

## Componentes e compatibilidade

Python 3.12.14, torch/torchaudio 2.8.0, torchvision 0.23.0, CUDA do wheel 12.8, torchcodec 0.7.0, WhisperX 3.8.6, pyannote.audio 4.0.7 e transformers 4.57.6. Versões completas em `requirements-resolved.txt`. `pip check` passou e CUDA foi detectado na RTX 4090/24 GB. Nenhum toolkit ou PATH global foi instalado/alterado.

O reconhecimento chama **o `app.transcription.execute` existente, sem mudanças**, no Python original e com armazenamento isolado. Reutiliza o mesmo Turbo CTranslate2 de 1,618 GB. O áudio é convertido pelo FFmpeg já disponível. WhisperX só faz alinhamento, sem substituir o reconhecimento. PyTorch e CTranslate2 rodam em processos separados para evitar conflitos de DLLs CUDA.

TorchCodec não conseguiu carregar seu decodificador compartilhado neste Windows. Não modificamos o FFmpeg: o áudio PCM 16 kHz mono é enviado como tensor, alternativa suportada pelo pyannote e efetivamente testada com o WeSpeaker. Isso não comprova ainda a execução do Community-1.

Tamanho medido: ambiente aproximadamente 8,41 GB; alinhador português 1,262 GB; WeSpeaker 26,65 MB; Community-1 adicional 32,83 MB. O Turbo existente não foi duplicado. Temporários de instalação já concluída/interrompida foram removidos apenas de `data/diarization-095/tmp`. Modelos têm revisão e SHA-256 nos respectivos arquivos provenance.json e checkpoints compactos. Nenhum pacote foi alterado para liberar o acesso ao Community-1.

## Dados, progresso e recuperação

JSON independente de Qt: falas com início/fim em segundos, texto original do ASR, tempos originais do Whisper, palavras alinhadas, locutor/candidatos, ambiguidades e sobreposição. Palavras ausentes/incompatíveis ficam sem intervalo; não interpolamos um tempo como se fosse medido. `alignment_score` é escore bruto do alinhador, não probabilidade ou confiança percentual. Se todas as palavras têm alinhamento, o intervalo da fala usa seus limites; caso contrário, mantém o intervalo original identificado como fallback.

IDs são locais à gravação. `confirmed_name` e `name_hypotheses` são campos distintos. `document.rename` altera um único cadastro e todos os segmentos passam a exibir esse nome na exportação, sem retranscrever. Não há identificação biométrica entre arquivos nem sugestões de nomes implementadas.

Progresso real por etapa; carga do modelo e operações sem contador permanecem indeterminadas. Contadores NumPy do Community-1 são convertidos para números JSON nativos. A associação conserva múltiplos candidatos; não atribui a voz mais próxima no silêncio. O backend alternativo exporta `overlap: null`, pois não sabe detectar sobreposição. Community-1 fornece anotações normais e exclusivas, preservando a anotação normal para não esconder sobreposição; esse caminho foi executado em inferência real.

Para cancelar, criar um arquivo `cancel` na pasta da execução. Somente o subprocesso pertencente ao protótipo é encerrado, com prazo para gravar resultados. ASR mantém seus blocos; alinhamento mantém palavras de segmentos já concluídos. Para retomar explicitamente, remover esse marcador e repetir o mesmo comando. Identidade da entrada, configuração, modelos e implementação, além dos hashes de cada etapa, impedem reutilizar dados incompatíveis. Não existe cancelamento instantâneo garantido dentro de um kernel GPU. Resultados e áudio ficam na pasta da execução para revisão; não há limpeza de dados pessoais ou do aplicativo.

## Licenças e fontes

- [WhisperX](https://github.com/m-bain/whisperX/blob/main/LICENSE): BSD-2-Clause; preservar avisos na distribuição.
- [pyannote.audio](https://github.com/pyannote/pyannote-audio/blob/develop/LICENSE): MIT; modelo e biblioteca têm condições distintas.
- [Alinhador português](https://huggingface.co/jonatasgrosman/wav2vec2-large-xlsr-53-portuguese): Apache-2.0 declarado no model card, baseado em XLSR/Common Voice.
- [WeSpeaker](https://huggingface.co/pyannote/wespeaker-voxceleb-resnet34-LM): CC-BY-4.0 declarado no model card; atribuição e termos da origem devem acompanhar futura redistribuição.
- [Community-1](https://huggingface.co/pyannote/speaker-diarization-community-1): CC-BY-4.0 e acesso condicionado a aceite/compartilhamento de contato pelo titular da conta. Nenhum aceite foi feito em nome do usuário.

Estas verificações não liberam um futuro instalador: conferir avisos de todas as dependências e condições dos modelos/datasets antes de redistribuir. As pendências anteriores de distribuição não foram alteradas.

## Testes e próximos passos

20 testes unitários locais. Além do histórico inicial, seis execuções Community-1 e o recorte natural de cinco minutos foram concluídos. O cancelamento/retomada anterior continua preservado, mas não foi exercido novo cancelamento no meio do Community-1. Resultados atuais em checkpoints/v0.9.5-community1/validation.json e RELEASE-0.9.5-COMMUNITY1.md; evidências iniciais não foram reescritas.

Exemplos reais do teste sintético: `data/diarization-095/runs/final-two-cuda/transcript.txt` e `transcript.json`. Contêm sete grupos estimados para duas vozes reais: são evidência da falha do backend alternativo, não uma demonstração aprovada de precisão. Nenhuma mídia, transcrição, credencial, venv ou peso foi versionado.

Exemplo natural Community-1 atual: data/diarization-095/runs/podcast-pedro-paulo-gpu/Pedro Paulo - teste 05m00-10m00.txt e .json, com tempos do episódio original. Dois locutores estimados e 17 segmentos ambíguos/sobrepostos precisam de revisão; identidades não foram inventadas. Os transcript.* internos são relativos ao recorte. Próximo passo de qualidade: revisão/anotação humana e teste de cancelamento durante inferência Community-1, antes de integrar à interface. Não fixamos artificialmente a quantidade de pessoas para atingir a contagem esperada.

Integração futura: acrescentar opções funcionais na coluna esquerda, reaproveitar os eventos reais e mostrar o texto/tempos/locutores na direita. Renomear usa o cadastro por ID; revisão não refaz ASR. TXT/SRT simples atuais permanecem intactos; SRT/VTT estruturados podem consumir os intervalos em segundos. Sugestões contextuais e identificação por voz entre arquivos são trabalhos separados. Nenhum controle novo de interface foi criado.
