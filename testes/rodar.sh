#!/usr/bin/env bash
# Roda todos os testes em paralelo, cada um com o próprio serviço temporário do usuário.
# Não altera o Ollama real: dele, só lê o estado, os modelos e os logs.
set -u
cd "$(dirname "$0")" || exit 1
unidades="$XDG_RUNTIME_DIR/systemd/user"
registros=$(mktemp -d)
testes=()
for arquivo in *.py; do
  [ "$arquivo" = comum.py ] || testes+=("${arquivo%.py}")
done

limpar() {
  for t in "${testes[@]}"; do
    systemctl --user disable -q --now "ollama-monitor-teste-$t.service" 2>/dev/null
    rm -f "$unidades/ollama-monitor-teste-$t.service"
  done
  systemctl --user daemon-reload
  rm -rf "$registros"
}
trap limpar EXIT

mkdir -p "$unidades"
for t in "${testes[@]}"; do
  printf '[Service]\nExecStart=/bin/sh -c "echo linha de teste; exec sleep 300"\n[Install]\nWantedBy=default.target\n' \
    >"$unidades/ollama-monitor-teste-$t.service"
done
systemctl --user daemon-reload

for t in "${testes[@]}"; do
  (
    timeout 55 python3 -Bu "$t.py" >"$registros/$t" 2>&1
    echo $? >"$registros/$t.saida"
  ) &
done
wait

resultado=0
for t in "${testes[@]}"; do
  echo "$t: $(grep -c '^OK' "$registros/$t") OK, saída $(cat "$registros/$t.saida")"
  if [ "$(cat "$registros/$t.saida")" != 0 ] || grep -qE 'WARNING|CRITICAL|Traceback' "$registros/$t"; then
    resultado=1
    grep -v '^OK' "$registros/$t"
  fi
done
exit $resultado
