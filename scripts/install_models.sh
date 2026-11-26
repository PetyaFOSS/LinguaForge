#!/usr/bin/env bash
# Instalador de modelos OPUS-MT (en→es y ru→es) para LinguaForge.
# Único script de la fase que usa red; siempre pide confirmación salvo --yes.
set -Eeuo pipefail

MODEL="base"
DEST="${XDG_DATA_HOME:-$HOME/.local/share}/linguaforge/models/opus-mt"
ASSUME_YES=0
DRY_RUN=0
TMP_ROOT="${TMPDIR:-/tmp}"
TMP_DIR=""
VENV=""
LOG_FILE="${LF_MODELS_LOG:-$TMP_ROOT/linguaforge_install_models.log}"

usage() {
  cat <<'EOF'
Uso: install_models.sh [opciones]

  --model base|big|ru|all
                         Modelo(s) a instalar (por defecto: base).
                         base y big traducen en→es; ru traduce ru→es.
  --dir <destino>        Directorio destino (por defecto:
                         ${XDG_DATA_HOME:-$HOME/.local/share}/linguaforge/models/opus-mt).
  --yes                  No preguntar confirmación.
  --dry-run              Mostrar el plan sin descargar ni escribir nada.
  -h, --help             Mostrar esta ayuda.
EOF
}

say() {
  printf '%s\n' "$*" | tee -a "$LOG_FILE" >&2
}

progress() {
  printf 'PROGRESS %s %s\n' "$1" "$2" | tee -a "$LOG_FILE"
}

run_logged() {
  "$@" >>"$LOG_FILE" 2>&1
}

die() {
  local code="$1"
  shift
  say "ERROR: $*"
  exit "$code"
}

cleanup() {
  local rc=$?
  trap - EXIT INT TERM
  if [[ -n "$TMP_DIR" && -d "$TMP_DIR" ]]; then
    case "$TMP_DIR" in
      "$TMP_ROOT"/linguaforge-models.*)
        rm -rf -- "$TMP_DIR"
        ;;
      *)
        say "aviso: no se elimina $TMP_DIR (fuera de $TMP_ROOT)"
        ;;
    esac
  fi
  exit "$rc"
}

trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

while (($#)); do
  case "$1" in
    --model)
      [[ $# -ge 2 ]] || die 2 "--model requiere un valor"
      MODEL="$2"
      shift 2
      ;;
    --dir)
      [[ $# -ge 2 ]] || die 2 "--dir requiere un valor"
      DEST="$2"
      shift 2
      ;;
    --yes)
      ASSUME_YES=1
      shift
      ;;
    --dry-run)
      DRY_RUN=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      die 2 "opción desconocida: $1"
      ;;
  esac
done

case "$MODEL" in
  base|big|ru|all) ;;
  *) die 2 "--model debe ser base, big, ru o all" ;;
esac

if ((DRY_RUN)); then
  LOG_FILE="/dev/null"
else
  mkdir -p "$(dirname "$LOG_FILE")"
  : >"$LOG_FILE"
fi
say "LinguaForge · instalador de modelos OPUS-MT"
if ((DRY_RUN)); then
  say "dry-run: no se escribe log ni se descarga nada"
else
  say "log: $LOG_FILE"
fi

MODELS=()
case "$MODEL" in
  base) MODELS=(base) ;;
  big) MODELS=(big) ;;
  ru) MODELS=(ru) ;;
  all) MODELS=(base big ru) ;;
esac

repo_for() {
  case "$1" in
    base) printf '%s\n' "Helsinki-NLP/opus-mt-en-es" ;;
    big) printf '%s\n' "Helsinki-NLP/opus-mt-tc-big-en-es" ;;
    ru) printf '%s\n' "Helsinki-NLP/opus-mt-ru-es" ;;
  esac
}

name_for() {
  case "$1" in
    base) printf '%s\n' "opus-mt-en-es" ;;
    big) printf '%s\n' "opus-mt-tc-big-en-es" ;;
    ru) printf '%s\n' "opus-mt-ru-es" ;;
  esac
}

source_for() {
  case "$1" in
    ru) printf '%s\n' "Привет, как дела?" ;;
    *) printf '%s\n' "Hello, how are you?" ;;
  esac
}

nearest_dir() {
  local path="$1"
  while [[ ! -d "$path" && "$path" != "/" ]]; do
    path=$(dirname "$path")
  done
  printf '%s\n' "$path"
}

free_space() {
  df -Pk "$(nearest_dir "$DEST")" | awk 'NR == 2 { printf "%.1f GB", $4 / 1048576 }'
}

hf_size() {
  local repo="$1" bytes
  if [[ "${LF_MODELS_OFFLINE:-0}" == "1" ]]; then
    printf '%s\n' "desconocido"
    return 0
  fi
  if ! command -v curl >/dev/null 2>&1 || ! command -v jq >/dev/null 2>&1; then
    printf '%s\n' "desconocido"
    return 0
  fi
  if ! bytes=$(curl -fsSL --max-time 15 "https://huggingface.co/api/models/${repo}?blobs=true" 2>/dev/null | jq -r '[.siblings[]?.size // 0] | add // 0' 2>/dev/null); then
    printf '%s\n' "desconocido"
    return 0
  fi
  if [[ "$bytes" =~ ^[0-9]+$ ]] && (( bytes > 0 )); then
    awk -v b="$bytes" 'BEGIN { printf "%.1f MB", b / 1048576 }'
  else
    printf '%s\n' "desconocido"
  fi
}

check_space() {
  local size_str="$1" free_kb size_mb
  free_kb=$(df -Pk "$(nearest_dir "$DEST")" | awk 'NR == 2 { print $4 }')
  if [[ "$size_str" == *" MB" ]]; then
    size_mb="${size_str% MB}"
    if awk -v f="$free_kb" -v s="$size_mb" 'BEGIN { exit !(f < s * 1.15 * 1024) }'; then
      die 1 "espacio insuficiente: libres ${free_kb} KB, estimado ${size_str} (+15 %)"
    fi
  fi
}

big_token_hint() {
  local repo="$1" card="$TMP_DIR/README.md"
  if [[ "$TMP_DIR" == "" || ! -d "$TMP_DIR" ]]; then
    printf '%s\n' "unknown"
    return 0
  fi
  if [[ "${LF_MODELS_OFFLINE:-0}" == "1" ]] || ! command -v curl >/dev/null 2>&1; then
    printf '%s\n' "unknown"
    return 0
  fi
  if ! curl -fsSL --max-time 15 "https://huggingface.co/${repo}/raw/main/README.md" -o "$card" 2>/dev/null; then
    printf '%s\n' "unknown"
    return 0
  fi
  if grep -Eiq '>>[a-z]{2,3}<<' "$card"; then
    if grep -Eiq '>>es<<' "$card"; then
      printf '%s\n' ">>es<<"
    else
      printf '%s\n' "unknown"
    fi
  elif grep -Eiq 'target language token|language token' "$card"; then
    printf '%s\n' "unknown"
  else
    printf '%s\n' ""
  fi
}

plan() {
  local model repo name size free hint
  for model in "$@"; do
    repo=$(repo_for "$model")
    name=$(name_for "$model")
    size=$(hf_size "$repo")
    free=$(free_space)
    say "Modelo: $model"
    say "  repositorio: $repo"
    say "  licencia: CC-BY-4.0 (Helsinki-NLP, atribución en docs/CREDITS_MODELS.md)"
    say "  destino: $DEST/$name"
    say "  espacio libre: $free"
    say "  descarga estimada: $size"
    if [[ "$model" == "big" ]]; then
      hint=$(big_token_hint "$repo")
      case "$hint" in
        "") say "  model card: no requiere token de idioma destino" ;;
        ">>es<<") say "  model card: requiere token de idioma destino >>es<<";;
        *) say "  model card: no se pudo determinar el token (se probará sin y con >>es<<)" ;;
      esac
    fi
  done
}

valid_installed() {
  local final="$1"
  [[ -f "$final/model_info.json" ]] || return 1
  [[ -f "$final/model.bin" ]] || return 1
  command -v jq >/dev/null 2>&1 || return 1
  jq -e '.smoke_test == "ok"' "$final/model_info.json" >/dev/null 2>&1
}

write_smoke_script() {
  cat >"$TMP_DIR/smoke.py" <<'PY'
import os
import sys

import ctranslate2
import sentencepiece as spm

model_dir = sys.argv[1]
token = sys.argv[2] if len(sys.argv) > 2 else ""
source = sys.argv[3] if len(sys.argv) > 3 else "Hello, how are you?"
source_sp = spm.SentencePieceProcessor(
    model_file=os.path.join(model_dir, "source.spm")
)
target_sp = spm.SentencePieceProcessor(
    model_file=os.path.join(model_dir, "target.spm")
)
tokens = source_sp.encode(source, out_type=str)
if token:
    tokens = [token, *tokens]
tokens = [*tokens, "</s>"]
translator = ctranslate2.Translator(model_dir, device="cpu")
result = translator.translate_batch([tokens], beam_size=4)
hypothesis = list(result[0].hypotheses[0])
if hypothesis and hypothesis[-1] == "</s>":
    hypothesis = hypothesis[:-1]
output = target_sp.decode(hypothesis).strip()
if not output:
    print("SMOKE_FAIL empty")
    sys.exit(1)
if output == source:
    print("SMOKE_FAIL identical to input")
    sys.exit(1)
print("SMOKE_OK " + output)
PY
}

setup_toolchain() {
  progress 5 "creando venv temporal"
  say "creando venv temporal en $TMP_ROOT"
  if ! TMP_DIR=$(mktemp -d "$TMP_ROOT/linguaforge-models.XXXXXX"); then
    die 1 "no se pudo crear el directorio temporal en $TMP_ROOT"
  fi
  VENV="$TMP_DIR/venv"
  if ! run_logged python3 -m venv "$VENV"; then
    die 1 "no se pudo crear el venv temporal"
  fi
  if ! run_logged "$VENV/bin/pip" install --upgrade pip; then
    die 1 "falló la actualización de pip (¿sin red?)"
  fi
  progress 15 "instalando PyTorch (CPU si está disponible)"
  if curl -fsI --max-time 10 "https://download.pytorch.org/whl/cpu/" >/dev/null 2>&1; then
    say "PyTorch: índice CPU disponible"
    if ! run_logged "$VENV/bin/pip" install --index-url https://download.pytorch.org/whl/cpu torch; then
      die 1 "falló la instalación de PyTorch desde el índice CPU (¿sin red?)"
    fi
  else
    say "PyTorch: índice CPU no disponible; usando PyPI"
    if ! run_logged "$VENV/bin/pip" install torch; then
      die 1 "falló la instalación de PyTorch (¿sin red?)"
    fi
  fi
  progress 25 "instalando ctranslate2, transformers y sentencepiece"
  if ! run_logged "$VENV/bin/pip" install ctranslate2 transformers sentencepiece; then
    die 1 "falló la instalación de ctranslate2/transformers/sentencepiece (¿sin red?)"
  fi
  say "tamaño del venv temporal: $(du -sh "$VENV" | cut -f1)"
  write_smoke_script
}

smoke_test() {
  local model_dir="$1" token="$2" log="$3" source="$4"
  "$VENV/bin/python" "$TMP_DIR/smoke.py" "$model_dir" "$token" "$source" >>"$log" 2>&1
}

install_one() {
  local model="$1"
  local repo name final size hint token log smoke_log source
  repo=$(repo_for "$model")
  name=$(name_for "$model")
  final="$DEST/$name"
  source=$(source_for "$model")

  if valid_installed "$final"; then
    say "$name: ya instalado"
    progress 100 "$name: ya instalado"
    return 0
  fi

  if [[ -e "$final" ]]; then
    die 1 "existe $final pero no es una instalación válida; bórralo manualmente"
  fi

  size=$(hf_size "$repo")
  check_space "$size"
  if [[ "$size" == "desconocido" ]]; then
    say "aviso: tamaño de descarga desconocido; se continúa"
  fi

  progress 35 "$name: descargando y convirtiendo a int8"
  local model_out="$TMP_DIR/$name"
  if ! run_logged "$VENV/bin/ct2-transformers-converter" \
    --model "$repo" \
    --output_dir "$model_out" \
    --quantization int8 \
    --copy_files source.spm target.spm; then
    die 1 "descarga o conversión fallida para $name; revisa $LOG_FILE (¿sin red?)"
  fi

  token=""
  hint=""
  if [[ "$model" == "big" ]]; then
    hint=$(big_token_hint "$repo")
  fi
  smoke_log="$TMP_DIR/smoke_${name}.log"
  progress 80 "$name: prueba de humo"
  if [[ "$hint" == ">>es<<" ]]; then
    if smoke_test "$model_out" ">>es<<" "$smoke_log" "$source"; then
      token=">>es<<"
    else
      say "smoke test con >>es<< falló:"
      say "$(tail -n 5 "$smoke_log")"
      die 1 "el modelo $name no superó la prueba de humo"
    fi
  elif [[ "$hint" == "unknown" ]]; then
    if smoke_test "$model_out" "" "$smoke_log" "$source"; then
      token=""
    elif smoke_test "$model_out" ">>es<<" "$smoke_log" "$source"; then
      token=">>es<<"
    else
      say "smoke test falló (sin token y con >>es<<):"
      say "$(tail -n 5 "$smoke_log")"
      die 1 "el modelo $name no superó la prueba de humo"
    fi
  else
    if smoke_test "$model_out" "" "$smoke_log" "$source"; then
      token=""
    else
      say "smoke test falló:"
      say "$(tail -n 5 "$smoke_log")"
      die 1 "el modelo $name no superó la prueba de humo"
    fi
  fi
  say "$(tail -n 1 "$smoke_log")"

  mkdir -p "$DEST"
  mkdir -p "$final"
  cp -a "$model_out/." "$final/"
  local ct2_version installed_at
  ct2_version=$("$VENV/bin/python" -c 'import ctranslate2; print(ctranslate2.__version__)')
  installed_at=$(date -u +%Y-%m-%dT%H:%M:%SZ)
  jq -n \
    --arg origin "$repo" \
    --arg license "CC-BY-4.0" \
    --arg installed_at "$installed_at" \
    --arg ct2 "$ct2_version" \
    --arg quantization "int8" \
    --arg token "$token" \
    --arg name "$name" \
    '{
      origin: $origin,
      license: $license,
      installed_at: $installed_at,
      ctranslate2_version: $ct2,
      quantization: $quantization,
      target_token: (if $token == "" then null else $token end),
      model: $name,
      smoke_test: "ok"
    }' >"$final/model_info.json"
  progress 100 "$name: instalado en $final"
  say "$name instalado en $final"
}

plan "${MODELS[@]}"
if ((DRY_RUN)); then
  progress 0 "dry-run: plan mostrado"
  progress 100 "dry-run: no se descarga ni se escribe nada"
  exit 0
fi

if (( ! ASSUME_YES )); then
  read -r -p "¿Continuar con la descarga? [s/N] " answer
  case "$answer" in
    s|S|y|Y|si|sí|SI|SÍ) ;;
    *) say "cancelado"; exit 0 ;;
  esac
fi

NEED_INSTALL=0
for model in "${MODELS[@]}"; do
  name=$(name_for "$model")
  if ! valid_installed "$DEST/$name"; then
    NEED_INSTALL=1
  fi
done
if (( NEED_INSTALL == 0 )); then
  say "todos los modelos ya están instalados"
  progress 100 "ya instalado"
  exit 0
fi

command -v jq >/dev/null 2>&1 || die 1 "falta jq; instálalo con: sudo pacman -S jq"
setup_toolchain
for model in "${MODELS[@]}"; do
  install_one "$model"
done
say "instalación terminada; log: $LOG_FILE"
