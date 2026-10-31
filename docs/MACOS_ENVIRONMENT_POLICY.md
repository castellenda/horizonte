# Ambiente macOS — política vigente em 31/10/2026

Esta política substitui as rotinas anteriores de snapshots integrais a cada atualização e poda automática. A versão instalada continua **Horizon Downloader macOS v1.0**. Esta mudança organiza ferramentas de desenvolvimento; não altera downloader, interface, motores, protocolo ou identidade do Companion.

## Estado e diretórios

- Ativa: `/Applications/Horizon Downloader.app`, tag de produto `macos-v1.0.0`, código de referência `eb93a07`.
- Código e histórico: `~/Developer/Horizonte-Downloader/source/RC6-macos/`.
- Estado do gerenciador: `management/state.json`; catálogo de recursos: `management/resources.json`.
- Candidata de desenvolvimento: `candidates/<identificador>/source/`, com worktree Git pequeno; `build/` só é criado quando se solicita compilação. Uma candidata pendente por vez.
- Distribuição: `releases/Horizon-Downloader-macOS-v1.0/`, contendo DMG, ZIP e guias. Não manter outro `.app` expandido nessa pasta.
- Recuperação atual r4: `backups-rotativos/20261028T100844Z-28016592/`, preservada. Para próximas promoções gerenciadas, `recovery/<identificador>/Horizon Downloader.app` conserva a instalação imediatamente anterior, movida, não copiada.
- Original Windows: `backup/RC6-recebido-20261027/`, permanentemente protegido, fora de qualquer limpeza.
- Relatórios: `logs/`. Checkpoint leve da organização: `management/checkpoints/environment-20261031T193007Z/`, com fonte versionada e não versionada recuperável, manifesto e bundle Git; extração e restauração do Git verificadas. Ambientes/modelos não foram duplicados.

Os arquivos históricos não versionados permanecem no projeto e também no checkpoint leve. Nenhum deles foi descartado. Os dados em `~/Library/Application Support/Horizonte Downloader/`, downloads, áudios, transcrições, preferências e projetos pessoais não participam da limpeza.

## Recursos e armazenamento

Os três ambientes atuais ficam em seus caminhos originais: `.venv`, `data/mlx-whisper/env` e `data/diarization-095/env`. Os modelos ficam em `models` e `data/diarization-095/models`. Não foram mesclados ambientes nem mudadas versões de bibliotecas. A candidata referencia esses recursos de desenvolvimento por links, evitando novos downloads/cópias. Os hashes dos modelos, metadados dos pacotes e manifests de dependências precisam coincidir antes de reutilizá-los.

Os dados NLTK de desenvolvimento são compartilhados entre candidatas compatíveis. Caches da instalação e cache global de pip são preservados: não são lixo exclusivo de build. Não executar pip install nos ambientes compartilhados para tentar atualizar uma candidata. Dependências diferentes exigem recursos separados e uma revisão específica; o gerenciador recusa a reutilização automática nesse caso.

A construção incremental usa clones APFS, com inodes independentes, e recompila código/recursos próprios no clone. **Não usa hardlinks para arquivos mutáveis.** Alterar uma candidata não altera a instalação. Em filesystem sem clone há fallback para cópia normal, com maior consumo. A distribuição continua completa e independente: os links internos do bundle são auditados; não se distribuem links para ambientes/modelos de desenvolvimento.

DMG usa staging temporário com clone APFS e o ZIP é feito diretamente da candidata aprovada. A verificação lê o ZIP em fluxo e monta o DMG em leitura, sem deixar um aplicativo extraído permanente. Fontes/licenças de terceiros e a instalação LGPL necessária ao build foram preservadas. As receitas recusam sobrescrever uma entrega existente.

## Três operações

Executar com Python 3.12 no diretório do código:

```sh
cd ~/Developer/Horizonte-Downloader/source/RC6-macos
.venv/bin/python -B tools/macos/manage_environment.py diagnosticar
```

**Diagnosticar** não cria arquivos nem limpa dados. Informa categorias, caminhos, tamanhos, estado Git e versões registradas. O Git é consultado sem atualização opcional do índice.

**Preparar atualização** cria uma candidata a partir do código registrado e protege a instalação existente:

```sh
.venv/bin/python -B tools/macos/manage_environment.py preparar-atualizacao correcao-exemplo --versao 1.0.1
```

O identificador e a versão são exemplos para uma atualização futura, não uma versão criada nesta tarefa. Edite somente a fonte da candidata, registre suas alterações no Git, mantenha a identificação pública coerente com a versão e documente a paridade Windows. Depois:

```sh
.venv/bin/python -B tools/macos/manage_environment.py preparar-atualizacao correcao-exemplo --compilar
.venv/bin/python -B tools/macos/manage_environment.py preparar-atualizacao correcao-exemplo --validar
.venv/bin/python -B tools/macos/manage_environment.py preparar-atualizacao correcao-exemplo --empacotar
```

Antes de compilar, prepare e registre também os guias em docs/distribution-v<VERSÃO>. O passo --empacotar cria DMG/ZIP em uma pasta nova e verifica a recuperação; sem esses pacotes vinculados à candidata, a promoção é recusada.

A validação executa diagnóstico do bundle, download de mídia de teste própria, transcrição real CPU/MLX e Native Messaging em estado privado. Verifica dados do usuário antes/depois e vincula o resultado ao hash do aplicativo e ao commit candidato. Os recursos avançados, recursos alterados e cenários adicionais exigem os testes pertinentes e revisão humana; o smoke test não substitui uma regressão completa. Relatórios e código da candidata ficam disponíveis para análise.

**Aprovar atualização**, sem confirmação, apenas mostra o plano:

```sh
.venv/bin/python -B tools/macos/manage_environment.py aprovar-atualizacao correcao-exemplo
```

O plano mostra instalação, recuperação, eventuais caminhos completos/tamanhos/categorias de recuperação antiga a mover para o Lixo e um token vinculado ao estado atual. Apresente os relatórios ao proprietário e aguarde sua **autorização explícita**. A aprovação da limpeza de 31/10 não autoriza futuras promoções.

Somente após a autorização, encerre normalmente o Horizon, salvando o trabalho, e use os parâmetros `--confirmar TOKEN_DO_PLANO --autorizacao "registro da aprovação recebida"`. Esses parâmetros são um registro operacional; não autenticam a pessoa que opera o Terminal. O agente não deve fornecê-los sem a autorização humana correspondente.

O gerenciador recusa candidata sem testes completos, arquivos/recursos alterados depois da validação, código não registrado, token desatualizado, symlinks em raízes gerenciadas e aplicativo ainda aberto. Uma trava impede operações simultâneas pela CLI.

## Promoção, recuperação e retenção

Após autorização, a instalação anterior é movida para recuperação e a candidata é movida para Aplicativos. A recuperação anterior é executada para diagnóstico e a nova instalação passa novamente pelos testes reais. Se houver falha antes de concluir, a instalação anterior é restaurada e a candidata que falhou é preservada para investigação. Nenhum processo do usuário é encerrado à força.

Apenas depois dos testes é criada uma tag nova e imutável `macos-approved-<identificador>`. A recuperação gerenciada mais antiga e os pacotes antigos substituídos, se estiverem identificados no plano autorizado, são movidos para o Lixo. Uma pasta de distribuição com arquivos desconhecidos ou modificados é preservada para revisão. **O script não esvazia o Lixo, não faz exclusão permanente automática e não poda os backups legados/originais.** Uma limpeza definitiva posterior exige revisar caminhos e receber autorização específica. Se a limpeza reversível falhar, a nova versão validada permanece ativa e o aviso é registrado; a segurança prevalece sobre o espaço.

Não acumular candidatas sem revisão. Uma candidata falhada é preservada, bloqueando uma nova candidata até análise/limpeza autorizada. A fonte registrada e os relatórios são pequenos e podem permanecer; não há outra cópia do aplicativo no build após promoção por movimento. O backup r4 legado só será reconsiderado com autorização específica, após haver uma nova recuperação comprovada.

O comando legado `tools/backup_macos.py create/finalize` foi desativado para impedir que instruções antigas dupliquem ambientes ou eliminem backups. Os arquivos existentes e suas instruções históricas de restauração foram preservados.

## Verificação e limites desta etapa

Em 31/10 foram removidas somente as quatro cópias aprovadas. Soma nos diretórios: 29.572.530.176 bytes. Aumento imediatamente medido no espaço disponível do volume: 7.435.538.432 bytes, aproximadamente **7,44 GB**. O APFS compartilhava blocos; somar tamanhos de pastas não mede economia física. Atividade de outros programas e snapshots também pode afetar o espaço livre.

Passaram testes reais de inicialização, download MP4, transcrição CPU e MLX, host Companion e preservação dos dados. O DMG foi montado em leitura, o ZIP lido sem extração persistente, os arquivos/modos/links comparados com a instalação e o diagnóstico executado a partir da recuperação. Os 25 testes de segurança do gerenciador usam repositórios pequenos e aplicativos fictícios em pastas temporárias: ensaiam aprovação, rejeições e rollback sem promover uma nova versão real. Uma compilação completa nova não foi feita nesta tarefa; as receitas foram ajustadas e a compilação de código próprio é conferida separadamente, evitando regenerar pacotes grandes sem necessidade.

A versão do produto continua 1.0.0; mínimo macOS 27.0.1, ARM64, assinatura ad hoc. Limitações de Gatekeeper e compatibilidade continuam as descritas na distribuição. Nada foi alterado ou compilado no Windows.
