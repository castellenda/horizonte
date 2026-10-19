param([string]$Destination = 'data\diarization-095\fixtures')
$ErrorActionPreference = 'Stop'
$pocDestination = [System.IO.Path]::GetFullPath((Join-Path (Get-Location) $Destination))
New-Item -ItemType Directory -Force -Path $pocDestination | Out-Null
# Existing installed voices only. SetId reads an existing voice token; no
# registry entries, browser sessions or Windows settings are changed.
$pocVoices = @{
  A = 'HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Speech_OneCore\Voices\Tokens\MSTTS_V110_ptBR_DanielM'
  B = 'HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Speech_OneCore\Voices\Tokens\MSTTS_V110_ptBR_MariaM'
  C = 'HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Speech\Voices\Tokens\TTS_MS_EN-US_ZIRA_11.0'
}
$pocPhrases = @(
  @{id='a1'; speaker='A'; text='Bom dia. Hoje vamos testar a identificação automática de locutores. Eu vou falar primeiro e depois escutar a resposta.'},
  @{id='b1'; speaker='B'; text='Olá. Estou participando deste teste de transcrição. É importante preservar as palavras e verificar os tempos de cada fala.'},
  @{id='a2'; speaker='A'; text='Agora voltei a falar. A mesma voz deve continuar no mesmo grupo, mesmo depois da participação de outra pessoa.'},
  @{id='b2'; speaker='B'; text='Sim. Esta é uma resposta curta.'},
  @{id='c1'; speaker='C'; text='Hello. This is a third synthetic voice. The recording is a local test, not a real conversation.'},
  @{id='a3'; speaker='A'; text='Terminamos a demonstração. O resultado precisa informar quando existe dúvida ou sobreposição de vozes.'}
)
$pocSynth = New-Object -ComObject SAPI.SpVoice
foreach ($pocPhrase in $pocPhrases) {
  $pocToken = New-Object -ComObject SAPI.SpObjectToken
  $pocToken.SetId($pocVoices[$pocPhrase.speaker])
  $pocSynth.Voice = $pocToken
  $pocStream = New-Object -ComObject SAPI.SpFileStream
  $pocStream.Format.Type = 22
  $pocPath = Join-Path $pocDestination ($pocPhrase.id+'.wav')
  if (Test-Path -LiteralPath $pocPath) { throw "Fixture already exists: $pocPath" }
  $pocStream.Open($pocPath, 3, $false)
  try {
    $pocSynth.AudioOutputStream = $pocStream
    $null = $pocSynth.Speak($pocPhrase.text)
  } finally { $pocStream.Close() }
  $pocPhrase.voice = $pocToken.GetDescription()
}
$pocPhrases | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $pocDestination 'phrases.json') -Encoding utf8
Write-Output $pocDestination
