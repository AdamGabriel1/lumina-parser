#!/usr/bin/env bash
# Paridade entre o parser OFS (lib/lumina_parse.ofs) e o parser Python do Lumina.
# Uso: bash tests/run.sh [RAIZ_DO_LUMINA]   (padrao: ../Lumina ao lado deste repositorio)
# Para cada tests/casos/*.lm compara a arvore (uma linha por instrucao) token a token na S-expressao.
# Mensagens de ERRO podem diferir entre os dois; compara-se so a linha, a coluna e a tag ERRO.
set -u
here="$(cd "$(dirname "$0")" && pwd)"
lum="${1:-$here/../../Lumina}"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
fail=0; ok=0
norm() { awk -F'\t' 'BEGIN{OFS="\t"} $1=="ERRO"{$2="*"} {print}' "$1"; }
for f in "$here"/casos/*.lm; do
    nome="$(basename "$f")"
    python3 -I "$here/dump_ast.py" "$lum" "$f" > "$tmp/py.txt" 2>"$tmp/pyerr.txt" || {
        echo "FAIL $nome (python falhou: $(head -c 200 "$tmp/pyerr.txt"))"; fail=$((fail+1)); continue; }
    if ! env -i HOME="$HOME" PATH=/usr/bin:/bin TERM=dumb NO_COLOR=1 OFS_CRYSTALLIZE=0 OFS_PROGRESS=plain \
         LEX_FILE="$f" timeout 300 /usr/bin/ofs run "$here/../tools/ast_dump.ofs" > "$tmp/ofs.txt" 2>"$tmp/err.txt"; then
        echo "FAIL $nome (ofs falhou: $(head -c 200 "$tmp/err.txt"))"; fail=$((fail+1)); continue
    fi
    if diff -q <(norm "$tmp/py.txt") <(norm "$tmp/ofs.txt") >/dev/null; then
        if grep -q "^ERRO" "$tmp/py.txt"; then
            echo "PASS $nome (erro na mesma posicao: $(grep '^ERRO' "$tmp/py.txt" | cut -f3,4); $(wc -l < "$tmp/py.txt") linhas)"
        else
            echo "PASS $nome ($(wc -l < "$tmp/py.txt") instrucoes)"
        fi
        ok=$((ok+1))
    else
        echo "FAIL $nome (primeira diferenca:)"; diff <(norm "$tmp/py.txt") <(norm "$tmp/ofs.txt") | head -6; fail=$((fail+1))
    fi
done
echo "resumo: $ok iguais, $fail diferentes"
[ $fail -eq 0 ]
