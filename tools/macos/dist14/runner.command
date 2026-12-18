#!/bin/zsh
# Horizon v1.0.1 build runner: waits for steps Claude writes to builds/dist14/next.sh and runs
# them one at a time (log: logs/dist14/<step>.log). Close this window (or create
# builds/dist14/stop) to end it. It never runs anything outside this project's own steps.
ROOT="${0:A:h:h:h}"; cd "$ROOT" || exit 1
mkdir -p builds/dist14 logs/dist14; rm -f builds/dist14/stop
echo "Executor do Claude ativo em $ROOT — pode minimizar esta janela; não feche até o fim."
date +%s > logs/dist14/runner.alive
while [ ! -f builds/dist14/stop ]; do
  date +%s > logs/dist14/runner.alive
  S=builds/dist14/next.sh
  if [ -f "$S" ]; then
    NAME=$(sed -n 's/^# step: //p' "$S" | head -1); [ -n "$NAME" ] || NAME=step
    mv "$S" "builds/dist14/running-$NAME.sh"; echo "$(date '+%H:%M:%S') etapa: $NAME"
    ( while true; do date +%s > logs/dist14/runner.alive; sleep 5; done ) & HB=$!
    zsh "builds/dist14/running-$NAME.sh" > "logs/dist14/$NAME.log" 2>&1; code=$?
    kill $HB 2>/dev/null
    echo "STEP_EXIT $code" >> "logs/dist14/$NAME.log"; mv "builds/dist14/running-$NAME.sh" "builds/dist14/done-$NAME.sh"
    echo "$(date '+%H:%M:%S') $NAME terminou (código $code)"
  fi
  sleep 2
done
echo "Executor encerrado. Pode fechar esta janela."
