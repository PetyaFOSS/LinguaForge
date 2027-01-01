#!/usr/bin/env bash
set -Eeuo pipefail

SCRIPT_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
ROOT_DIR=$(cd -- "$SCRIPT_DIR/.." && pwd)
if [[ -d "$ROOT_DIR/src/linguaforge" ]]; then
  export PYTHONPATH="$ROOT_DIR/src${PYTHONPATH:+:$PYTHONPATH}"
fi
# shellcheck source=scripts/lib/langs.sh
source "$SCRIPT_DIR/lib/langs.sh"

HEADLESS=0
WIZARD=0
LIST_ENGINES=0
LIST_PAIRS=0
while (($#)); do
  case "$1" in
    --headless)
      HEADLESS=1
      shift
      ;;
    --wizard)
      WIZARD=1
      shift
      ;;
    --list-engines)
      LIST_ENGINES=1
      shift
      ;;
    --list-pairs)
      LIST_PAIRS=1
      shift
      ;;
    -h|--help)
      cat <<'EOF'
Uso: linguaforge_gui.sh [--wizard] [--headless] [--list-engines] [--list-pairs]

  --wizard         Usa el asistente zenity clásico (sin ventana Tk).
  --headless       Ejecuta sin interfaz usando LF_GAME, LF_SDK, LF_ENGINE y
                   LF_TARGET (opcionales: LF_PROJECT, LF_COPY, LF_CLI).
  --list-engines   Lista motores y estado (id|nombre|estado).
  --list-pairs     Lista pares probados (src|tgt|idioma|etiqueta).
EOF
      exit 0
      ;;
    *)
      printf 'Opción desconocida: %s\n' "$1" >&2
      exit 2
      ;;
  esac
done

TMP_ROOT="${TMPDIR:-/tmp}"
CONF_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/linguaforge"
CONF="$CONF_DIR/launcher.conf"
USE_SETSID=0
if command -v setsid >/dev/null 2>&1; then
  USE_SETSID=1
fi

CURRENT_PID=""
CLEANUP_DIR=""
FIFO=""
ZENITY_PID=""
LAST_PCT=0
LAST_PROGRESS_LINE=""
SPACE_DETAIL=""
LOG_FILE=""
STATE_LOG_DIR=""
GAME=""
SDK=""
LAST_GAME=""
LAST_SDK=""
CLI=""
ENGINE=""
TARGET=""
SRC=""
RENPY_LANG=""
CHAIN=""
PROJECT=""
COPY=""
COPY_CREATED=0
KEEP_COPY=0
RESUME=0
SKIP_COPY=0

SAMPLE_T=()
SAMPLE_D=()

die() {
  local code="$1"
  shift
  printf 'ERROR %s %s\n' "$code" "$*" >&2
  if [[ -n "$LOG_FILE" && "$LOG_FILE" != "/dev/null" ]]; then
    printf 'ERROR %s %s\n' "$code" "$*" >>"$LOG_FILE"
  fi
  exit "$code"
}

say() {
  printf '%s\n' "$*" >&2
  if [[ -n "$LOG_FILE" && "$LOG_FILE" != "/dev/null" ]]; then
    printf '%s\n' "$*" >>"$LOG_FILE"
  fi
}

sanitize_stream() {
  sed -E 's/(api[_-]?key|token|secret)[[:space:]]*[:=][[:space:]]*[^[:space:]]+/\1=<redacted>/Ig'
}

sanitize_log() {
  [[ -f "$LOG_FILE" ]] || return 0
  local tmp
  tmp=$(mktemp "$LOG_FILE.XXXXXX")
  sanitize_stream <"$LOG_FILE" \
    | sed -E 's/Full traceback:?//Ig' \
    | awk '!seen[$0]++' >"$tmp" || true
  mv "$tmp" "$LOG_FILE"
}

clean_sdk_detail() {
  [[ -f "$LOG_FILE" ]] || return 0
  grep -aiE 'error|exception|no module named|modulenotfounderror|traceback|\.py|\.rpy|line [0-9]+' \
    "$LOG_FILE" 2>/dev/null \
    | grep -avE '^(ERROR|LOG|PROGRESS) ' \
    | grep -avE '^error: El SDK (falló|superó)' \
    | sed -E 's/ El SDK no pudo cargar este juego.*$//' \
    | awk 'NF && !seen[$0]++' \
    | tail -n 20 || true
}

promote_log() {
  [[ -n "$LOG_FILE" && -f "$LOG_FILE" ]] || return 0
  [[ -n "$PROJECT" && -f "$PROJECT/linguaforge.toml" ]] || return 0
  local destination="$PROJECT/logs"
  mkdir -p "$destination"
  cp -f "$LOG_FILE" "$destination/$(basename "$LOG_FILE")"
}

exit_message() {
  case "$1" in
    0) printf '%s\n' "Éxito" ;;
    1) printf '%s\n' "Error general" ;;
    2) printf '%s\n' "Uso o argumentos inválidos" ;;
    3) printf '%s\n' "SDK no encontrado" ;;
    4) printf '%s\n' "Motor no reconocido" ;;
    5) printf '%s\n' "Proveedor no disponible" ;;
    6) printf '%s\n' "Placeholders o inyección inválidos" ;;
    7) printf '%s\n' "El extractor no obtuvo unidades" ;;
    8) printf '%s\n' "Reinicio bloqueado: hay trabajo sin respaldar" ;;
    9) printf '%s\n' "Juego no compatible" ;;
    10) printf '%s\n' "Espacio insuficiente" ;;
    126) printf '%s\n' "No se pudo ejecutar un componente del SDK (permiso o ruta)" ;;
    *) printf 'Error desconocido (%s)\n' "$1" ;;
  esac
}

progress_start() {
  LAST_PROGRESS_LINE=""
  if ((HEADLESS)); then
    return 0
  fi
  CLEANUP_DIR=$(mktemp -d "$TMP_ROOT/linguaforge-gui.XXXXXX")
  FIFO="$CLEANUP_DIR/progress"
  mkfifo "$FIFO"
  zenity --progress --title="LinguaForge" --text="Iniciando…" --percentage=0 <"$FIFO" &
  ZENITY_PID=$!
  exec 3<>"$FIFO"
}

progress_update() {
  local pct="$1" msg="$2" line
  if ((pct < LAST_PCT)); then
    pct=$LAST_PCT
  fi
  LAST_PCT=$pct
  line="PROGRESS $pct $msg"
  if [[ "$line" == "$LAST_PROGRESS_LINE" ]]; then
    return 0
  fi
  LAST_PROGRESS_LINE="$line"
  if [[ -n "$LOG_FILE" && "$LOG_FILE" != "/dev/null" ]]; then
    printf '%s\n' "$line" >>"$LOG_FILE"
  fi
  if ((HEADLESS)); then
    printf 'PROGRESS %s %s\n' "$pct" "$msg"
    return 0
  fi
  if [[ -n "$ZENITY_PID" ]] && ! kill -0 "$ZENITY_PID" 2>/dev/null; then
    return 1
  fi
  if ! printf '%s\n# %s\n' "$pct" "$msg" >&3 2>/dev/null; then
    return 1
  fi
  return 0
}

progress_stop() {
  if ((HEADLESS)); then
    return 0
  fi
  exec 3>&- || true
  if [[ -n "$ZENITY_PID" ]]; then
    wait "$ZENITY_PID" 2>/dev/null || true
    ZENITY_PID=""
  fi
  if [[ -n "$FIFO" && -p "$FIFO" ]]; then
    rm -f "$FIFO"
  fi
}

cleanup() {
  local rc=$?
  trap - EXIT INT TERM
  if [[ -n "$CURRENT_PID" ]]; then
    if ((USE_SETSID)); then
      kill -TERM -- "-$CURRENT_PID" 2>/dev/null || true
    else
      kill -TERM "$CURRENT_PID" 2>/dev/null || true
    fi
  fi
  if [[ -n "$CLEANUP_DIR" && -d "$CLEANUP_DIR" ]]; then
    case "$CLEANUP_DIR" in
      "$TMP_ROOT"/linguaforge-gui.*)
        rm -rf -- "$CLEANUP_DIR"
        ;;
      *)
        say "aviso: no se elimina $CLEANUP_DIR (fuera de $TMP_ROOT)"
        ;;
    esac
  fi
  if ((COPY_CREATED && ! KEEP_COPY)); then
    remove_created_copy || true
  fi
  promote_log || true
  exit "$rc"
}

handle_cancel() {
  trap - INT TERM
  if [[ -n "$CURRENT_PID" ]]; then
    if ((USE_SETSID)); then
      kill -TERM -- "-$CURRENT_PID" 2>/dev/null || true
    else
      kill -TERM "$CURRENT_PID" 2>/dev/null || true
    fi
    wait "$CURRENT_PID" 2>/dev/null || true
    CURRENT_PID=""
  fi
  progress_stop || true
  say "Cancelado por el usuario"
  exit 130
}

cancel_user() {
  progress_stop || true
  say "Cancelado por el usuario"
  if [[ -n "$LOG_FILE" && "$LOG_FILE" != "/dev/null" ]]; then
    say "Log: $LOG_FILE"
  fi
  exit 130
}

handle_error() {
  local code="$1" msg text tail15 hint="" detail=""
  if ((code == 0)); then
    code=1
  fi
  sanitize_log || true
  hint=$(sdk_module_hint)
  if [[ -n "$hint" && "$code" != "8" && "$code" != "130" ]]; then
    code=9
  fi
  msg=$(exit_message "$code")
  if [[ "$code" == "10" && -n "$SPACE_DETAIL" ]]; then
    msg="$msg: $SPACE_DETAIL"
  fi
  detail=$(clean_sdk_detail)
  if [[ -n "$detail" ]]; then
    tail15="$detail"
  else
    tail15=$(tail -n 15 "$LOG_FILE" 2>/dev/null | sanitize_stream | tail -n 15)
  fi
  progress_stop || true
  if ((HEADLESS)); then
    printf 'ERROR %s %s\n' "$code" "$msg" >&2
    if [[ -n "$hint" ]]; then
      printf '%s\n' "$hint" >&2
    fi
    if [[ -n "$detail" ]]; then
      printf '%s\n' "$detail" >&2
    fi
    printf 'LOG %s\n' "$LOG_FILE" >&2
  else
    if [[ "$code" == "9" ]]; then
      text=$(printf '%s\n\n%s\n\n%s\n\nLog: %s' "$msg" "$hint" "$tail15" "$LOG_FILE")
    elif [[ -n "$hint" ]]; then
      text=$(printf 'Error %s: %s\n\n%s\n\n%s\n\nLog: %s' "$code" "$msg" "$hint" "$tail15" "$LOG_FILE")
    else
      text=$(printf 'Error %s: %s\n\n%s\n\nLog: %s' "$code" "$msg" "$tail15" "$LOG_FILE")
    fi
    zenity --error --title="LinguaForge" --text="$text" --width=640
  fi
  exit "$code"
}

trap cleanup EXIT
trap handle_cancel INT TERM

ui_info() {
  if ((HEADLESS)); then
    printf 'INFO %s\n' "$1" >&2
  else
    zenity --info --title="LinguaForge" --text="$1" --width=560
  fi
}

ui_error() {
  if ((HEADLESS)); then
    printf 'ERROR %s\n' "$1" >&2
  else
    zenity --error --title="LinguaForge" --text="$1" --width=560
  fi
}

ui_question() {
  if ((HEADLESS)); then
    return 0
  fi
  zenity --question --title="LinguaForge" --text="$1" --width=560
}

escape_markup() {
  printf '%s' "$1" | sed 's/&/\&amp;/g; s/</\&lt;/g; s/>/\&gt;/g'
}

default_dir() {
  local candidate="${1:-}"
  if [[ -n "$candidate" && -d "$candidate" ]]; then
    printf '%s\n' "$candidate"
  elif [[ -d "$HOME/proyectos" ]]; then
    printf '%s\n' "$HOME/proyectos"
  else
    printf '%s\n' "$HOME"
  fi
}

show_step() {
  local step="$1" text="$2" body
  printf 'Paso %s de 7. %s\n' "$step" "$text" >&2
  if (( ! HEADLESS )); then
    body=$(printf "<span size='x-large'>Paso %s de 7</span>\n\n%s" "$step" "$text")
    zenity --info --title="LinguaForge - Paso $step de 7" --text="$body" --width=720
  fi
}

ui_choice() {
  local title="$1" text="$2"
  shift 2
  zenity --list --title="$title" --text="$text" --column="Acción" "$@" \
    --width=720 --height=260 --print-column=1
}

choose_folder() {
  local step="$1" kind="$2" default="$3"
  local instruction title selected method method_text entry_text
  if [[ "$kind" == "game" ]]; then
    instruction="En la ventana que se abrirá, elige la CARPETA DEL JUEGO: la que contiene la carpeta 'game'. Haz clic una vez sobre ella (sin entrar) y pulsa Seleccionar."
    title="Carpeta del juego"
  else
    instruction="En la ventana que se abrirá, elige la CARPETA DEL SDK: la que contiene el archivo renpy.sh. Haz clic una vez sobre ella (sin entrar) y pulsa Seleccionar."
    title="Carpeta del SDK de Ren'Py"
  fi
  show_step "$step" "$instruction"
  method_text=$(printf '¿Cómo quieres indicar la carpeta?\n\n%s' "$instruction")
  method=$(ui_choice "Paso $step de 7: Método" "$method_text" \
    "Abrir selector" "Escribir la ruta a mano") || return 1
  case "$method" in
    "Escribir la ruta a mano")
      entry_text=$(printf '%s\n\nEscribe la ruta completa:' "$instruction")
      selected=$(zenity --entry --title="Paso $step de 7: $title" \
        --text="$entry_text" --entry-text="$default" --width=720) || return 1
      ;;
    *)
      selected=$(zenity --file-selection --directory \
        --title="Paso $step de 7: $title" \
        --filename="$default/" --width=900) || return 1
      ;;
  esac
  printf '%s\n' "$selected"
}

game_root_for() {
  local path="$1" candidate
  candidate="$path"
  while [[ "$candidate" != "/" && "$candidate" != "." ]]; do
    if [[ -d "$candidate/game" ]]; then
      printf '%s\n' "$candidate"
      return 0
    fi
    candidate=$(dirname "$candidate")
  done
  if [[ -d "/game" ]]; then
    printf '/\n'
    return 0
  fi
  return 1
}

select_game() {
  local attempts=0 choice root engine_name detected text folder answer
  if [[ -n "$LAST_GAME" && ! -d "$LAST_GAME/game" ]]; then
    say "La ruta recordada del juego no contiene game/; se descarta: $LAST_GAME"
    LAST_GAME=""
  fi
  while ((attempts < 3)); do
    choice=$(choose_folder 2 "game" "$(default_dir "$LAST_GAME")") || cancel_user
    choice="${choice%/}"
    if [[ -z "$choice" ]]; then
      attempts=$((attempts + 1))
      continue
    fi
    root=$(game_root_for "$choice") || root=""
    if [[ -n "$root" && "$root" != "$choice" ]]; then
      text=$(printf 'La ruta elegida está dentro de una carpeta game/:\n%s\n\n¿Usar la carpeta que contiene game/?\n%s' "$choice" "$root")
      answer=$(ui_choice "Corregir carpeta" "$text" \
        "Usar la carpeta contenedora" "Elegir otra") || cancel_user
      if [[ "$answer" == "Usar la carpeta contenedora" ]]; then
        choice="$root"
      else
        attempts=$((attempts + 1))
        continue
      fi
    fi
    if [[ ! -d "$choice/game" ]]; then
      text=$(printf 'La carpeta elegida no contiene una carpeta game/:\n%s\n\nElige la carpeta que contiene game/.' "$choice")
      zenity --error --title="Carpeta del juego no válida" --text="$text" \
        --no-markup --width=720 || true
      attempts=$((attempts + 1))
      continue
    fi
    detected=$("$CLI" detect "$choice" 2>/dev/null) || detected=""
    if [[ "$detected" != renpy* ]]; then
      text=$(printf "No se reconoció Ren'Py en:\n%s\n\nElige otra carpeta." "$choice")
      zenity --error --title="Motor no reconocido" --text="$text" \
        --no-markup --width=720 || true
      attempts=$((attempts + 1))
      continue
    fi
    engine_name="${detected%% *}"
    folder="$choice"
    text=$(printf 'Carpeta del juego:\n%s\n\nMotor: %s ✔' "$folder" "$engine_name")
    answer=$(ui_choice "Confirmar carpeta del juego" "$text" \
      "Continuar" "Elegir otra") || cancel_user
    if [[ "$answer" == "Continuar" ]]; then
      GAME="$folder"
      LAST_GAME="$folder"
      save_conf
      return 0
    fi
    attempts=$((attempts + 1))
  done
  die 4 "no se eligió una carpeta de juego válida tras 3 intentos"
}

select_sdk() {
  local attempts=0 choice folder text answer
  if [[ -n "$LAST_SDK" && ! -x "$LAST_SDK/renpy.sh" ]]; then
    say "La ruta recordada del SDK no contiene renpy.sh; se descarta: $LAST_SDK"
    LAST_SDK=""
    save_conf
  fi
  while ((attempts < 3)); do
    choice=$(choose_folder 3 "sdk" "$(default_dir "$LAST_SDK")") || cancel_user
    choice="${choice%/}"
    if [[ -z "$choice" ]]; then
      attempts=$((attempts + 1))
      continue
    fi
    if [[ "$choice" == "$GAME" ]]; then
      text=$(printf 'La carpeta del SDK no puede ser la misma que la carpeta del juego:\n%s\n\nElige la carpeta que contiene renpy.sh.' "$choice")
      zenity --error --title="Carpetas iguales" --text="$text" \
        --no-markup --width=720 || true
      attempts=$((attempts + 1))
      continue
    fi
    if [[ ! -x "$choice/renpy.sh" ]]; then
      text=$(printf 'La carpeta elegida no contiene un archivo renpy.sh ejecutable:\n%s\n\nElige la carpeta que contiene renpy.sh.' "$choice")
      zenity --error --title="SDK no válido" --text="$text" \
        --no-markup --width=720 || true
      attempts=$((attempts + 1))
      continue
    fi
    folder="$choice"
    text=$(printf 'Carpeta del SDK:\n%s\n\nSDK: renpy.sh ✔' "$folder")
    answer=$(ui_choice "Confirmar SDK" "$text" "Continuar" "Elegir otra") || cancel_user
    if [[ "$answer" == "Continuar" ]]; then
      SDK="$folder"
      LAST_SDK="$folder"
      save_conf
      return 0
    fi
    attempts=$((attempts + 1))
  done
  die 3 "no se eligió un SDK válido tras 3 intentos"
}

check_deps() {
  local missing=() tool pkg
  if ! command -v python3 >/dev/null 2>&1; then
    missing+=(python3)
  fi
  if (( ! HEADLESS )); then
    if ! command -v zenity >/dev/null 2>&1; then
      missing+=(zenity)
    fi
  fi
  if ((${#missing[@]})); then
    for tool in "${missing[@]}"; do
      case "$tool" in
        python3) pkg="python" ;;
        *) pkg="$tool" ;;
      esac
      printf 'Falta %s. Instálalo con: sudo pacman -S %s\n' "$tool" "$pkg" >&2
    done
    exit 1
  fi
}

find_cli() {
  if [[ -n "${LF_CLI:-}" && -x "${LF_CLI}" ]]; then
    printf '%s\n' "$LF_CLI"
    return 0
  fi
  if [[ -x "$ROOT_DIR/.venv/bin/linguaforge" ]] \
    && "$ROOT_DIR/.venv/bin/linguaforge" --help >/dev/null 2>&1; then
    printf '%s\n' "$ROOT_DIR/.venv/bin/linguaforge"
    return 0
  fi
  if [[ -x "$SCRIPT_DIR/linguaforge_cli.sh" ]]; then
    printf '%s\n' "$SCRIPT_DIR/linguaforge_cli.sh"
    return 0
  fi
  if command -v linguaforge >/dev/null 2>&1; then
    command -v linguaforge
    return 0
  fi
  return 1
}

sdk_module_hint() {
  local module=""
  module=$(grep -oE "No module named ['\"]?[A-Za-z0-9_.]+" "$LOG_FILE" 2>/dev/null \
    | head -n 1 | sed -E "s/.*named ['\"]?//")
  if [[ -n "$module" ]]; then
    printf 'El SDK no pudo cargar este juego: usa módulos propios (%s). Este juego no es compatible con esta versión.' "$module"
  elif grep -qE 'No module named|ModuleNotFoundError' "$LOG_FILE" 2>/dev/null; then
    printf 'El SDK no pudo cargar este juego: usa módulos propios. Este juego no es compatible con esta versión.'
  fi
}

load_conf() {
  LAST_GAME=""
  LAST_SDK=""
  if [[ -f "$CONF" ]]; then
    LAST_GAME=$(sed -n 's/^GAME=//p' "$CONF" | head -n 1 | tr -d '\r')
    LAST_SDK=$(sed -n 's/^SDK=//p' "$CONF" | head -n 1 | tr -d '\r')
  fi
}

save_conf() {
  mkdir -p "$CONF_DIR"
  printf 'GAME=%s\nSDK=%s\n' "${GAME:-}" "${SDK:-}" >"$CONF"
}

provider_registered() {
  local provider="$1" doctor
  doctor=$("$CLI" doctor 2>/dev/null) || return 1
  grep -q "${provider}(" <<<"$doctor"
}

opus_model_name() {
  case "$1" in
    base) printf '%s\n' "opus-mt-en-es" ;;
    big) printf '%s\n' "opus-mt-tc-big-en-es" ;;
  esac
}

opus_model_root() {
  local base="${XDG_DATA_HOME:-$HOME/.local/share}"
  printf '%s\n' "$base/linguaforge/models/opus-mt"
}

opus_model_installed() {
  local variant="$1" dir
  dir="$(opus_model_root)/$(opus_model_name "$variant")"
  [[ -f "$dir/model.bin" ]] || return 1
  [[ -f "$dir/source.spm" ]] || return 1
  [[ -f "$dir/target.spm" ]] || return 1
  [[ -f "$dir/shared_vocabulary.json" || -f "$dir/shared_vocabulary.txt" ]]
}

engine_available() {
  local engine="$1"
  case "$engine" in
    argos)
      grep -q "Argos en.*es: sí" < <("$CLI" doctor 2>/dev/null)
      ;;
    opus_base|opus_big)
      provider_registered opus_mt || return 1
      if [[ "${SRC:-en}" == "ru" ]]; then
        opus_model_installed ru
      else
        opus_model_installed "${engine#opus_}"
      fi
      ;;
    *) return 1 ;;
  esac
}

list_engines() {
  local cli doctor argos_state opus_state variant
  cli=$(find_cli) || {
    printf 'error: no se encontró linguaforge\n' >&2
    return 1
  }
  doctor=$("$cli" doctor 2>/dev/null) || doctor=""
  if grep -q "Argos en.*es: sí" <<<"$doctor"; then
    argos_state="instalado"
  elif grep -q "Argos en.*es: no" <<<"$doctor"; then
    argos_state="no instalado"
  else
    argos_state="no disponible"
  fi
  printf 'argos|Argos (local, CPU)|%s\n' "$argos_state"
  if grep -q "opus_mt(" <<<"$doctor"; then
    for variant in base big; do
      if opus_model_installed "$variant"; then
        opus_state="instalado"
      else
        opus_state="no instalado"
      fi
      printf 'opus_%s|OPUS-MT %s|%s\n' "$variant" "$variant" "$opus_state"
    done
  else
    printf 'opus_base|OPUS-MT base|no disponible\n'
    printf 'opus_big|OPUS-MT big|no disponible\n'
  fi
}

has_graphical_env() {
  [[ -n "${DISPLAY:-}" || -n "${WAYLAND_DISPLAY:-}" ]]
}

tk_python() {
  local candidate
  for candidate in "${LF_TK_PYTHON:-}" "$ROOT_DIR/.venv/bin/python" python3; do
    [[ -n "$candidate" ]] || continue
    if "$candidate" -c 'import tkinter' >/dev/null 2>&1; then
      printf '%s\n' "$candidate"
      return 0
    fi
  done
  return 1
}

tk_missing_hint() {
  local os_id="" os_like="" id_line like_line
  if [[ -r /etc/os-release ]]; then
    id_line=$(sed -n 's/^ID=//p' /etc/os-release | head -n 1 | tr -d '"')
    like_line=$(sed -n 's/^ID_LIKE=//p' /etc/os-release | head -n 1 | tr -d '"')
    os_id="$id_line"
    os_like="$like_line"
  fi
  case " $os_id $os_like " in
    *" arch "*|*" cachyos "*) printf '%s\n' "sudo pacman -S tk" ;;
    *" debian "*|*" ubuntu "*) printf '%s\n' "sudo apt install python3-tk" ;;
    *" fedora "*|*" rhel "*) printf '%s\n' "sudo dnf install python3-tkinter" ;;
    *" suse "*|*" opensuse "*) printf '%s\n' "sudo zypper install python3-tk" ;;
    *) printf '%s\n' "instala Tkinter (paquete python3-tk o tk de tu distribución)" ;;
  esac
}

choose_language() {
  local chosen="" src tgt lang label
  if ((HEADLESS)); then
    SRC="${LF_SRC:-en}"
    TARGET="${LF_TARGET:-es}"
    lf_pair_exists "$SRC" "$TARGET" || die 2 "par no soportado: $SRC a $TARGET"
    RENPY_LANG=$(lf_renpy_language "$TARGET")
    return 0
  fi
  local labels=()
  while IFS='|' read -r src tgt lang label; do
    labels+=("$label")
  done < <(lf_lang_tags)
  chosen=$(zenity --list --title="Idioma" --column="Par" "${labels[@]}" --width=440) || cancel_user
  while IFS='|' read -r src tgt lang label; do
    if [[ "$label" == "$chosen" ]]; then
      SRC=$src
      TARGET=$tgt
      RENPY_LANG=$lang
      return 0
    fi
  done < <(lf_lang_tags)
  die 2 "idioma no reconocido"
}

choose_engine() {
  if ((HEADLESS)); then
    ENGINE="${LF_ENGINE:-argos}"
    if ! engine_available "$ENGINE"; then
      case "$ENGINE" in
        opus_base|opus_big) die 5 "OPUS-MT no disponible (requiere Fase 10.1)" ;;
        *) die 5 "motor no disponible: $ENGINE" ;;
      esac
    fi
    return 0
  fi
  local rows=() choice="" attempts=0 opus_registered=0 variant install_log question
  rows=(TRUE "argos" "Argos (local, CPU)")
  if ! engine_available argos; then
    rows[0]=FALSE
    rows[2]="Argos - no disponible"
  fi
  if provider_registered opus_mt; then
    opus_registered=1
  fi
  if ((opus_registered)); then
    local model_base="base" model_big="big"
    if [[ "${SRC:-en}" == "ru" ]]; then
      model_base="ru"
      model_big="ru"
    fi
    if opus_model_installed "$model_base"; then
      rows+=(FALSE "opus_base" "OPUS-MT $model_base - disponible")
    else
      rows+=(FALSE "opus_base" "OPUS-MT $model_base - no instalado (se puede instalar)")
    fi
    if opus_model_installed "$model_big"; then
      rows+=(FALSE "opus_big" "OPUS-MT $model_big - disponible")
    else
      rows+=(FALSE "opus_big" "OPUS-MT $model_big - no instalado (se puede instalar)")
    fi
  else
    rows+=(FALSE "opus_base" "OPUS-MT base - no disponible (requiere Fase 10.1)")
    rows+=(FALSE "opus_big" "OPUS-MT big - no disponible (requiere Fase 10.1)")
  fi
  while ((attempts < 3)); do
    choice=$(zenity --list --radiolist --title="Motor" \
      --column="Sel" --column="Motor" --column="Estado" --print-column=2 \
      "${rows[@]}" --width=660) || cancel_user
    if engine_available "$choice"; then
      ENGINE=$choice
      return 0
    fi
    if [[ "$choice" == "opus_base" || "$choice" == "opus_big" ]] && ((opus_registered)); then
      variant="${choice#opus_}"
      if [[ "${SRC:-en}" == "ru" ]]; then
        variant="ru"
      fi
      question=$(printf 'El modelo %s no está instalado.\n\n¿Ejecutar scripts/install_models.sh --model %s ahora? Puede tardar y requiere red.' "$choice" "$variant")
      if zenity --question --title="Instalar modelo OPUS-MT" \
        --text="$question" --width=680; then
        install_log="${TMPDIR:-/tmp}/linguaforge_install_models_gui.log"
        if "$SCRIPT_DIR/install_models.sh" --model "$variant" --yes >"$install_log" 2>&1; then
          if engine_available "$choice"; then
            ENGINE=$choice
            return 0
          fi
          ui_error "La instalación terminó pero el modelo $choice no está disponible. Revisa $install_log"
        else
          ui_error "La instalación falló. Revisa $install_log"
        fi
      fi
    elif [[ "$choice" == "TRUE" || "$choice" == "FALSE" || -z "$choice" ]]; then
      ui_error "No se pudo leer el motor seleccionado. Inténtalo de nuevo."
    elif ((opus_registered)); then
      ui_error "El modelo $choice no está instalado. Puedes instalarlo desde la lista."
    else
      ui_error "Motor no disponible: $choice. Los OPUS-MT requieren la Fase 10.1."
    fi
    attempts=$((attempts + 1))
  done
  die 5 "no se seleccionó un motor disponible"
}

units_total() {
  python3 -I -c 'import json,sys
try:
    data = json.load(open(sys.argv[1], encoding="utf-8"))
    print(len(data.get("units", [])))
except Exception:
    print(0)' "$PROJECT/units.json" 2>/dev/null || printf '0\n'
}

units_done() {
  python3 -I -c 'import json,sys
try:
    data = json.load(open(sys.argv[1], encoding="utf-8"))
    print(sum(1 for unit in data.get("units", []) if unit.get("status") != "pending"))
except Exception:
    print(0)' "$PROJECT/units.json" 2>/dev/null || printf '0\n'
}

project_generated_dir() {
  printf '%s\n' "$PROJECT/workspace/tl_generated/$RENPY_LANG"
}

project_is_complete() {
  [[ -f "$PROJECT/linguaforge.toml" && -f "$PROJECT/units.json" ]] || return 1
  [[ -d "$(project_generated_dir)" ]] || return 1
  (( $(units_total) > 0 ))
}

units_have_work() {
  local file="$PROJECT/units.json"
  if [[ ! -f "$file" ]]; then
    printf '0\n'
    return 0
  fi
  python3 -I -c 'import json,sys
try:
    data = json.load(open(sys.argv[1], encoding="utf-8"))
    units = data.get("units", [])
    print(1 if any(unit.get("target") is not None or unit.get("status") == "reviewed" for unit in units) else 0)
except Exception:
    print(1)' "$file" 2>/dev/null || printf '1\n'
}

tm_has_human() {
  local db="$PROJECT/tm.sqlite"
  if [[ ! -f "$db" ]]; then
    printf '0\n'
    return 0
  fi
  python3 -I -c 'import sqlite3,sys
connection = None
try:
    connection = sqlite3.connect(sys.argv[1])
    row = connection.execute("SELECT 1 FROM entries WHERE quality = ? LIMIT 1", ("human",)).fetchone()
    print(1 if row else 0)
except Exception:
    print(1)
finally:
    if connection is not None:
        connection.close()' "$db" 2>/dev/null || printf '1\n'
}

project_has_valuable_work() {
  if [[ "$(units_have_work)" == "1" ]]; then
    return 0
  fi
  if [[ "$(tm_has_human)" == "1" ]]; then
    return 0
  fi
  return 1
}

backup_path_for() {
  local stamp candidate n=1
  stamp=$(date +%Y%m%d-%H%M%S)
  candidate="${PROJECT}.bak-${stamp}"
  while [[ -e "$candidate" ]]; do
    candidate="${PROJECT}.bak-${stamp}-${n}"
    n=$((n + 1))
  done
  printf '%s\n' "$candidate"
}

remove_created_copy() {
  [[ "$COPY_CREATED" == "1" && -n "$COPY" ]] || return 0
  local copy_real game_real project_real home_real
  copy_real=$(realpath -m "$COPY")
  game_real=$(realpath -m "$GAME")
  project_real=$(realpath -m "$PROJECT")
  home_real=$(realpath -m "$HOME")
  [[ "$copy_real" != "/" && "$copy_real" != "$game_real" ]] || return 1
  [[ "$copy_real" != "$project_real" && "$copy_real" != "$home_real" ]] || return 1
  case "$copy_real/" in
    "$game_real/"*) return 1 ;;
  esac
  say "aviso: se elimina la copia incompleta creada por esta ejecución: $COPY"
  rm -rf -- "$COPY"
  COPY_CREATED=0
}

check_copy_space() {
  local game_kb project_kb needed_kb free_kb destination need_gb free_gb
  game_kb=$(du -sk "$GAME" 2>/dev/null | awk '{print $1}')
  project_kb=$(du -sk "$PROJECT" 2>/dev/null | awk '{print $1}')
  game_kb=${game_kb:-0}
  project_kb=${project_kb:-0}
  needed_kb=$(( (game_kb * 11 + 9) / 10 + project_kb ))
  destination=$(dirname "$COPY")
  if [[ "${LF_FAKE_FREE_KB:-}" =~ ^[0-9]+$ ]]; then
    free_kb=$LF_FAKE_FREE_KB
  else
    free_kb=$(df -Pk "$destination" 2>/dev/null | awk 'NR == 2 {print $4}')
    free_kb=${free_kb:-0}
  fi
  if ((free_kb < needed_kb)); then
    need_gb=$(awk -v k="$needed_kb" 'BEGIN {printf "%.1f", k / 1048576}')
    free_gb=$(awk -v k="$free_kb" 'BEGIN {printf "%.1f", k / 1048576}')
    SPACE_DETAIL="necesario ${need_gb} GB, libre ${free_gb} GB, destino ${destination}"
    say "espacio insuficiente: $SPACE_DETAIL"
    handle_error 10
  fi
}

reset_project() {
  local backup="" message
  if project_has_valuable_work; then
    backup=$(backup_path_for)
    message=$(printf 'El proyecto contiene trabajo (unidades traducidas o revisadas, o TM humana).\n\nSe guardará una copia de seguridad en:\n%s\n\n¿Reiniciar el proyecto de todos modos?' "$backup")
    if ((HEADLESS)); then
      if [[ "${LF_FORCE_RESET:-0}" != "1" ]]; then
        say "El proyecto contiene trabajo (unidades traducidas o revisadas, o TM humana)."
        say "No se reinició. Define LF_FORCE_RESET=1 para forzar el reinicio con copia."
        handle_error 8
      fi
    else
      if ! ui_question "$message"; then
        cancel_user
      fi
    fi
    if ! cp -a "$PROJECT" "$backup" 2>>"$LOG_FILE"; then
      say "No se pudo crear la copia de seguridad: $backup"
      handle_error 8
    fi
    say "copia de seguridad: $backup"
  fi
  rm -rf "$PROJECT/workspace"
  rm -f \
    "$PROJECT/linguaforge.toml" \
    "$PROJECT/units.json" \
    "$PROJECT/tm.sqlite" \
    "$PROJECT/tm.sqlite-wal" \
    "$PROJECT/tm.sqlite-shm" \
    "$PROJECT/glossary.csv"
}

handle_no_units() {
  local warnings hint="" message
  warnings=$(grep -E '^(aviso|warning|ERROR|error):' "$LOG_FILE" 2>/dev/null \
    | tail -n 8 | sanitize_stream | tail -n 8)
  hint=$(sdk_module_hint)
  if [[ -n "$hint" ]]; then
    handle_error 9
  fi
  message="El extractor no obtuvo unidades."
  if [[ -n "$hint" ]]; then
    message="$message $hint"
  fi
  if [[ -n "$warnings" ]]; then
    message=$(printf '%s\n\nAvisos:\n%s' "$message" "$warnings")
  fi
  message=$(printf '%s\n\nLog: %s' "$message" "$LOG_FILE")
  progress_stop || true
  if ((HEADLESS)); then
    printf 'ERROR 7 El extractor no obtuvo unidades\n' >&2
    printf '%s\n' "$message" >&2
  else
    zenity --error --title="LinguaForge" --text="$message" --width=640
  fi
  exit 7
}

add_sample() {
  SAMPLE_T+=("$1")
  SAMPLE_D+=("$2")
  if ((${#SAMPLE_T[@]} > 5)); then
    SAMPLE_T=("${SAMPLE_T[@]:1}")
    SAMPLE_D=("${SAMPLE_D[@]:1}")
  fi
}

eta_from_samples() {
  local total="$1" n=${#SAMPLE_T[@]} t0 d0 t1 d1
  if ((n < 2)); then
    printf '%s\n' "--:--"
    return 0
  fi
  t0=${SAMPLE_T[0]}
  d0=${SAMPLE_D[0]}
  t1=${SAMPLE_T[n - 1]}
  d1=${SAMPLE_D[n - 1]}
  awk -v t0="$t0" -v d0="$d0" -v t1="$t1" -v d1="$d1" -v total="$total" '
    BEGIN {
      dt = t1 - t0; dd = d1 - d0
      if (dt <= 0 || dd <= 0) { print "--:--"; exit }
      rate = dd / dt
      rem = (total - d1) / rate
      if (rem < 0) rem = 0
      printf "%02d:%02d", int(rem / 60), int(rem) % 60
    }'
}

run_monitored() {
  local pct="$1" msg="$2" rc=0
  shift 2
  if ! progress_update "$pct" "$msg"; then
    handle_cancel
  fi
  if ((USE_SETSID)); then
    setsid "$@" >>"$LOG_FILE" 2>&1 &
  else
    "$@" >>"$LOG_FILE" 2>&1 &
  fi
  CURRENT_PID=$!
  while kill -0 "$CURRENT_PID" 2>/dev/null; do
    if ! progress_update "$pct" "$msg"; then
      handle_cancel
    fi
    sleep 1
  done
  wait "$CURRENT_PID" || rc=$?
  CURRENT_PID=""
  return "$rc"
}

run_stage() {
  local pct="$1" msg="$2" rc=0
  shift 2
  run_monitored "$pct" "$msg" "$@" || rc=$?
  if ((rc != 0)); then
    handle_error "$rc"
  fi
  return 0
}

run_translate() {
  local total translated elapsed start pct eta rc=0
  total=$(units_total)
  if ((total == 0)); then
    handle_no_units
  fi
  start=$(date +%s)
  SAMPLE_T=()
  SAMPLE_D=()
  if ! progress_update 40 "Etapa 3 de 5: traduciendo"; then
    handle_cancel
  fi
  local translate_cmd=(translate --project "$PROJECT" --chain "$CHAIN" --offline)
  translate_cmd+=(--profile "${LF_PERFORMANCE:-default}")
  case "$ENGINE" in
    opus_big)
      if [[ "$SRC" == "ru" ]]; then
        translate_cmd+=(--opus-variant ru)
      else
        translate_cmd+=(--opus-variant big)
      fi
      ;;
    opus_base)
      if [[ "$SRC" == "ru" ]]; then
        translate_cmd+=(--opus-variant ru)
      else
        translate_cmd+=(--opus-variant base)
      fi
      ;;
  esac
  if ((USE_SETSID)); then
    setsid "$CLI" "${translate_cmd[@]}" >>"$LOG_FILE" 2>&1 &
  else
    "$CLI" "${translate_cmd[@]}" >>"$LOG_FILE" 2>&1 &
  fi
  CURRENT_PID=$!
  while kill -0 "$CURRENT_PID" 2>/dev/null; do
    translated=$(units_done)
    elapsed=$(( $(date +%s) - start ))
    add_sample "$elapsed" "$translated"
    eta=$(eta_from_samples "$total")
    if ((total > 0)); then
      pct=$((40 + 40 * translated / total))
    else
      pct=40
    fi
    if ((pct > 80)); then
      pct=80
    fi
    if ! progress_update "$pct" "Etapa 3 de 5 - traduciendo - Traducidas $translated de $total - quedan ~$eta"; then
      handle_cancel
    fi
    sleep 1
  done
  wait "$CURRENT_PID" || rc=$?
  CURRENT_PID=""
  if ! progress_update 80 "Etapa 3 de 5: traducción terminada"; then
    handle_cancel
  fi
  return "$rc"
}

verification_duplicate_backups() {
  if compgen -G "$COPY/game/tl/*.bak-*" >/dev/null 2>&1; then
    return 0
  fi
  grep -aiE 'A translation for .* already exists|already exists at .*game/tl/.*\.bak-' "$LOG_FILE" 2>/dev/null \
    | head -n 1 >/dev/null
}

verification_parse_error() {
  local lang="${RENPY_LANG:-spanish}"
  grep -aiE 'ParseError|SyntaxError|invalid syntax|unexpected token|parse error|leading zeros|expected .* at' "$LOG_FILE" 2>/dev/null \
    | grep -aiE "zz_linguaforge_|tl/${lang}(_lf[0-9]*)?/" \
    | head -n 1 >/dev/null
}

verification_base_parse_error() {
  local lang="${RENPY_LANG:-spanish}"
  grep -aiE 'ParseError|SyntaxError|invalid syntax|unexpected token|parse error|leading zeros|expected .* at' "$LOG_FILE" 2>/dev/null \
    | grep -avE "zz_linguaforge_|tl/${lang}(_lf[0-9]*)?/" \
    | head -n 1 >/dev/null
}

verification_nonconclusive() {
  if [[ "${LF_TOLERANT_IMPORTS:-0}" == "1" ]]; then
    return 0
  fi
  if [[ -n "$(sdk_module_hint)" ]]; then
    return 0
  fi
  grep -aiE 'No module named|ModuleNotFoundError|Could not find|FileNotFoundError|No such file|missing asset|not found' "$LOG_FILE" 2>/dev/null \
    | head -n 1 >/dev/null
}

find_native_launcher() {
  local copy="$1" candidate
  NATIVE_LAUNCHER=""
  while IFS= read -r -d '' candidate; do
    if [[ -z "$NATIVE_LAUNCHER" ]]; then
      NATIVE_LAUNCHER=$candidate
    fi
    if [[ "$(basename "$candidate" .sh)" == "$(basename "$copy")" ]]; then
      NATIVE_LAUNCHER=$candidate
      return 0
    fi
  done < <(find "$copy" -maxdepth 1 -type f -name '*.sh' ! -name 'jugar_es.sh' -print0 2>/dev/null)
  [[ -n "$NATIVE_LAUNCHER" ]]
}

repair_native_perms() {
  local copy="$1" launcher="${2:-}"
  if [[ -n "$launcher" ]]; then
    chmod +x "$launcher" 2>/dev/null || true
  fi
  if [[ -d "$copy/lib" ]]; then
    find "$copy/lib" -maxdepth 2 -type f -path '*/linux-*/*' \
      -exec chmod +x {} + 2>/dev/null || true
  fi
}

create_wrapper() {
  local launcher="" candidate launcher_name="" exe_launcher=""
  find_native_launcher "$COPY" || true
  launcher="$NATIVE_LAUNCHER"
  repair_native_perms "$COPY" "$launcher"
  while IFS= read -r -d '' candidate; do
    if [[ -z "$exe_launcher" ]]; then
      exe_launcher=$candidate
    fi
    if [[ "$(basename "$candidate" .exe)" == "$(basename "$COPY")" ]]; then
      exe_launcher=$candidate
      break
    fi
  done < <(find "$COPY" -maxdepth 1 -type f -name '*.exe' ! -name 'jugar_es.exe' -print0 2>/dev/null)
  local quoted_launcher=""
  if [[ -n "$launcher" ]]; then
    launcher_name=$(basename "$launcher")
    quoted_launcher=$(python3 -I -c 'import shlex,sys; print(shlex.quote(sys.argv[1]))' "./$launcher_name")
  fi
  local wrapper_lang="$RENPY_LANG"
  local forced="$COPY/game/zz_linguaforge_language.rpy"
  if [[ -f "$forced" ]]; then
    wrapper_lang=$(sed -n 's/.*RENPY_LANGUAGE"\] = "\([^"]*\)".*/\1/p' "$forced" | head -n 1)
    wrapper_lang=${wrapper_lang:-$RENPY_LANG}
  fi
  if [[ -n "$exe_launcher" ]]; then
    local exe_name
    exe_name=$(basename "$exe_launcher")
    {
      printf '%s\n' '#!/bin/sh'
      printf '%s\n' 'set -eu'
      # shellcheck disable=SC2016
      printf '%s\n' 'cd "$(dirname "$0")"'
      printf 'export RENPY_LANGUAGE=%s\n' "$wrapper_lang"
      printf '%s\n' 'if command -v wine >/dev/null 2>&1; then'
      printf '  exec wine "./%s" "$@"\n' "$exe_name"
      printf '%s\n' 'fi'
      printf '%s\n' 'echo "Este juego es de Windows: instala Wine o usa jugar_es.bat en Windows." >&2'
      printf '%s\n' 'exit 1'
    } >"$COPY/jugar_es.sh"
    chmod +x "$COPY/jugar_es.sh"
    {
      printf '@echo off\r\n'
      printf 'set "RENPY_LANGUAGE=%s"\r\n' "$wrapper_lang"
      printf 'start "" "%%~dp0%s" %%*\r\n' "$exe_name"
    } >"$COPY/jugar_es.bat"
  fi
  if [[ -n "$launcher_name" ]]; then
    {
      printf '%s\n' '#!/bin/sh'
      printf '%s\n' 'set -eu'
      # shellcheck disable=SC2016
      printf '%s\n' 'cd "$(dirname "$0")"'
      printf 'export RENPY_LANGUAGE=%s\n' "$wrapper_lang"
      printf 'chmod +x %s 2>/dev/null || true\n' "$quoted_launcher"
      printf '%s\n' "if [ -d ./lib ]; then"
      printf '%s\n' "  find ./lib -maxdepth 2 -type f -path '*/linux-*/*' -exec chmod +x {} + 2>/dev/null || true"
      printf '%s\n' "fi"
      printf 'exec %s "$@"\n' "$quoted_launcher"
    } >"$COPY/jugar_es.sh"
    chmod +x "$COPY/jugar_es.sh"
  elif [[ -z "$exe_launcher" ]]; then
    {
      printf '%s\n' '#!/bin/sh'
      printf '%s\n' 'set -eu'
      # shellcheck disable=SC2016
      printf '%s\n' 'cd "$(dirname "$0")"'
      printf 'export RENPY_LANGUAGE=%s\n' "$wrapper_lang"
      printf '%s\n' 'if [ -x ./renpy.sh ]; then exec ./renpy.sh "$@"; fi'
      printf '%s\n' 'echo "No se encontró el lanzador del juego." >&2'
      printf '%s\n' 'exit 1'
    } >"$COPY/jugar_es.sh"
    chmod +x "$COPY/jugar_es.sh"
  fi
}

main() {
  check_deps
  CLI=$(find_cli) || die 1 "no se encontró linguaforge (define LF_CLI o usa el venv)"
  load_conf

  if ((HEADLESS)); then
    GAME="${LF_GAME:-}"
    SDK="${LF_SDK:-}"
    [[ -n "$GAME" ]] || die 2 "LF_GAME no está definido"
    [[ -n "$SDK" ]] || die 2 "LF_SDK no está definido"
    GAME="${GAME%/}"
    SDK="${SDK%/}"
    [[ -d "$GAME/game" ]] || die 4 "no se encontró game/ en $GAME"
    [[ -x "$SDK/renpy.sh" ]] || die 3 "no se encontró renpy.sh en $SDK"
    [[ "$GAME" != "$SDK" ]] || die 3 "la carpeta del SDK no puede ser la del juego"
    local detected
    if ! detected=$("$CLI" detect "$GAME" 2>/dev/null); then
      die 4 "no se pudo detectar el motor del juego"
    fi
    case "$detected" in
      renpy*) ;;
      *) die 4 "motor no reconocido: $detected" ;;
    esac
  else
    local argos_status opus_status models
    if engine_available argos; then
      argos_status="disponible"
    else
      argos_status="no disponible"
    fi
    if engine_available opus_base; then
      opus_status="disponible"
    else
      opus_status="no disponible (requiere Fase 10.1)"
    fi
    models=$(printf 'Argos en a es: %s\nOPUS-MT: %s' "$argos_status" "$opus_status")
    show_step 1 "$(printf 'Comprobación previa de zenity, CLI, SDK y modelos instalados.\n%s' "$models")"
    select_game
    select_sdk
  fi

  export RENPY_SDK="$SDK"
  choose_language
  choose_engine

  local safe
  safe=$(printf '%s' "$(basename "$GAME")" | LC_ALL=C sed -E 's/[^A-Za-z0-9_-]+/_/g')
  COPY="${LF_COPY:-$(dirname "$GAME")/${safe}_linguaforge_es}"
  PROJECT="${LF_PROJECT:-$HOME/proyectos/linguaforge_${safe}}"

  local game_real copy_real project_real home_real
  game_real=$(realpath -m "$GAME")
  copy_real=$(realpath -m "$COPY")
  project_real=$(realpath -m "$PROJECT")
  home_real=$(realpath -m "$HOME")
  [[ "$copy_real" != "$game_real" ]] || die 2 "la copia no puede ser el juego original"
  case "$copy_real/" in
    "$game_real/"*) die 2 "la copia no puede estar dentro del juego original" ;;
  esac
  case "$project_real/" in
    "$game_real/"*) die 2 "el proyecto no puede estar dentro del juego original" ;;
  esac
  [[ "$project_real" != "$game_real" ]] || die 2 "el proyecto no puede ser el juego original"
  [[ "$project_real" != "/" && "$project_real" != "$home_real" ]] || die 2 "la carpeta del proyecto no es válida: $PROJECT"
  if [[ -e "$PROJECT" && ! -d "$PROJECT" ]]; then
    die 2 "la ruta del proyecto existe pero no es un directorio: $PROJECT"
  fi
  [[ "$copy_real" != "/" && "$copy_real" != "$home_real" ]] || die 2 "la carpeta de la copia no es válida: $COPY"
  [[ "$copy_real" != "$project_real" ]] || die 2 "la copia no puede ser la carpeta del proyecto"
  case "$copy_real/" in
    "$project_real/"*) die 2 "la copia no puede estar dentro del proyecto" ;;
  esac
  case "$project_real/" in
    "$copy_real/"*) die 2 "la copia no puede contener la carpeta del proyecto" ;;
  esac

  STATE_LOG_DIR="${XDG_STATE_HOME:-$HOME/.local/state}/linguaforge/logs"
  mkdir -p "$STATE_LOG_DIR"
  LOG_FILE="$STATE_LOG_DIR/linguaforge_gui_$(date +%Y%m%d-%H%M%S)-$$.log"
  : >"$LOG_FILE"

  local copy_complete=0 project_ready=0
  if [[ -f "$COPY/.linguaforge_copy_ok" && -d "$COPY/game" ]]; then
    copy_complete=1
  fi
  if project_is_complete; then
    project_ready=1
  fi

  if [[ -e "$COPY" ]] && (( ! copy_complete )); then
    if ! ui_question "La copia jugable existe pero está incompleta:\n\n$COPY\n\n¿Reiniciarla?"; then
      cancel_user
    fi
    rm -rf "$COPY"
  fi

  if ((project_ready)); then
    RESUME=1
    if ((copy_complete)); then
      SKIP_COPY=1
    fi
    ui_info "Reanudando desde el último checkpoint: se conservarán las unidades ya traducidas."
  else
    if [[ -d "$PROJECT" ]]; then
      reset_project
    fi
    if ((copy_complete)); then
      SKIP_COPY=1
    fi
  fi

  local size summary
  size=$(du -sh "$GAME" | cut -f1)
  summary=$(printf 'Juego: %s\nSDK: %s\nIdioma: %s a %s (%s)\nMotor: %s\nProyecto: %s\nCopia jugable: %s\nTamaño del juego: %s\n\nEl juego original NUNCA se modifica.' \
    "$GAME" "$SDK" "$SRC" "$TARGET" "$RENPY_LANG" "$ENGINE" "$PROJECT" "$COPY" "$size")
  if ((HEADLESS)); then
    printf 'INFO %s\n' "$summary" >&2
  else
    zenity --info --title="Resumen" --text="$summary" --width=680
    if ! ui_question "¿Crear la copia jugable y continuar?"; then
      say "Cancelado por el usuario"
      exit 0
    fi
  fi

  case "$ENGINE" in
    argos) CHAIN="glossary,tm,argos,manual" ;;
    *) CHAIN="glossary,tm,opus_mt,manual" ;;
  esac

  progress_start
  if (( ! RESUME )); then
    run_stage 10 "Etapa 1 de 5: iniciando proyecto" "$CLI" init "$GAME" --project "$PROJECT" --src "$SRC" --tgt "$TARGET"
    local extract_rc=0
    local extract_cmd=(extract --project "$PROJECT")
    local extract_label="Etapa 2 de 5: extrayendo"
    if [[ "${LF_GAME_ENGINE:-0}" == "1" ]]; then
      extract_cmd+=(--game-engine)
    else
      extract_cmd+=(--sdk "$SDK")
    fi
    if [[ "${LF_TOLERANT_IMPORTS:-0}" == "1" ]]; then
      extract_cmd+=(--tolerant-imports)
      extract_label="Etapa 2 de 5: extrayendo - Extracción tolerante: puede ser parcial"
    fi
    run_monitored 15 "$extract_label" \
      "$CLI" "${extract_cmd[@]}" \
      || extract_rc=$?
    if ((extract_rc != 0)); then
      handle_error "$extract_rc"
    fi
    local extracted_units extraction_summary
    extracted_units=$(units_total)
    if (( extracted_units == 0 )); then
      handle_no_units
    fi
    extraction_summary=$(grep -aE '^(estrategia|tipos):' "$LOG_FILE" 2>/dev/null \
      | tail -n 2 | tr '\n' ' ' || true)
    progress_update 15 "Etapa 2 de 5: extracción terminada - ${extracted_units} unidades ${extraction_summary}"
    if [[ ! -d "$(project_generated_dir)" ]]; then
      handle_no_units
    fi
  else
    if ! progress_update 15 "Etapa 1 de 5: reanudando desde el último checkpoint"; then
      handle_cancel
    fi
    if (( $(units_total) == 0 )); then
      handle_no_units
    fi
  fi

  local rc=0
  run_translate || rc=$?
  if ((rc != 0)); then
    handle_error "$rc"
  fi

  if (( ! SKIP_COPY )); then
    if [[ -e "$COPY" ]]; then
      die 2 "el destino de la copia ya existe: $COPY"
    fi
    check_copy_space
    mkdir -p "$COPY"
    COPY_CREATED=1
    run_stage 82 "Etapa 4 de 5: copiando juego" cp -a "$GAME"/. "$COPY"/
    : >"$COPY/.linguaforge_copy_ok"
  fi
  local inject_cmd=(inject --project "$PROJECT" --game-path "$COPY" --set-default-language)
  local inject_label="Etapa 5 de 5: inyectando"
  if [[ "${LF_CAPTURE:-0}" == "1" ]]; then
    inject_cmd+=(--capture)
    inject_label="Etapa 5 de 5: inyectando con modo de captura"
  fi
  if [[ -n "${LF_PUBLISH_LANGUAGE:-}" ]]; then
    inject_cmd+=(--publish-language "$LF_PUBLISH_LANGUAGE")
  fi
  if [[ -n "${LF_ALIAS_LANGUAGE:-}" ]]; then
    inject_cmd+=(--alias-language "$LF_ALIAS_LANGUAGE")
  fi
  run_stage 88 "$inject_label" "$CLI" "${inject_cmd[@]}"
  local published="${LF_PUBLISH_LANGUAGE:-$RENPY_LANG}"
  if [[ ! -d "$COPY/game/tl/$published" && ! -d "$COPY/game/tl/${published}_lf" ]]; then
    handle_error 6
  fi
  KEEP_COPY=1
  local verify_rc=0
  local final_warning=""
  local images_warning=""
  if [[ "${LF_IMAGES:-0}" == "1" ]]; then
    if ! run_monitored 90 "Etapa 5 de 5: escaneando imágenes (beta)" \
      "$CLI" images scan --project "$PROJECT" --game-path "$COPY" --offline; then
      images_warning="No se pudieron analizar las imágenes; la traducción del texto sigue instalada."
    elif ! run_monitored 93 "Etapa 5 de 5: aplicando imágenes (beta)" \
      "$CLI" images apply --project "$PROJECT" --game-path "$COPY"; then
      images_warning="No se pudieron aplicar las imágenes; la copia conserva las originales."
    fi
  fi
  local verify_cmd=("$SDK/renpy.sh" "$COPY" lint)
  local verify_engine="sdk"
  if [[ "${LF_GAME_ENGINE:-0}" == "1" ]]; then
    find_native_launcher "$COPY" || true
    if [[ -n "$NATIVE_LAUNCHER" ]]; then
      repair_native_perms "$COPY" "$NATIVE_LAUNCHER"
      verify_cmd=("$NATIVE_LAUNCHER" "$COPY" lint)
      verify_engine="game"
    fi
  fi
  run_monitored 95 "Etapa 5 de 5: verificando" "${verify_cmd[@]}" \
    || verify_rc=$?
  if (( verify_rc == 126 || verify_rc == 127 )) && [[ "$verify_engine" == "game" ]]; then
    verify_rc=0
    run_monitored 95 "Etapa 5 de 5: verificando" "$SDK/renpy.sh" "$COPY" lint \
      || verify_rc=$?
  fi
  if ((verify_rc != 0)); then
    if verification_parse_error; then
      handle_error "$verify_rc"
    elif verification_duplicate_backups; then
      final_warning="La verificación encontró traducciones duplicadas por respaldos dentro de game/tl. La copia se conserva; ejecuta inject --overwrite para retirarlos."
    elif verification_nonconclusive; then
      if [[ -n "$(sdk_module_hint)" ]]; then
        final_warning="No se pudo verificar la copia con el SDK: el juego usa módulos propios. La traducción se instaló; pruébala jugando."
      elif [[ "${LF_TOLERANT_IMPORTS:-0}" == "1" ]]; then
        final_warning="No se pudo verificar la copia con el SDK tras la extracción tolerante. La traducción se instaló; pruébala jugando."
      else
        final_warning="No se pudo verificar la copia con el SDK: faltan assets o no son accesibles. La traducción se instaló; pruébala jugando."
      fi
    elif verification_base_parse_error; then
      final_warning="No se pudo verificar la copia: el SDK no es compatible con la versión de Ren'Py del juego. La traducción se instaló; pruébala jugando."
    else
      handle_error "$verify_rc"
    fi
  fi
  if [[ -n "$images_warning" ]]; then
    final_warning="${final_warning:+$final_warning }$images_warning"
  fi
  create_wrapper
  if [[ -n "$final_warning" ]]; then
    if ! progress_update 100 "Terminado con avisos"; then
      handle_cancel
    fi
  elif ! progress_update 100 "Etapa 5 de 5: listo"; then
    handle_cancel
  fi
  progress_stop
  sanitize_log || true
  if [[ -n "$final_warning" ]]; then
    printf 'WARN %s\n' "$final_warning" >>"$LOG_FILE"
  fi

  if ((HEADLESS)); then
    if [[ -n "$final_warning" ]]; then
      printf 'WARN %s\n' "$final_warning"
    fi
    printf 'RESULT game=%s copy=%s project=%s wrapper=%s\n' \
      "$GAME" "$COPY" "$PROJECT" "$COPY/jugar_es.sh"
  else
    if [[ -n "$final_warning" ]]; then
      ui_info "Terminado con avisos.\n\n$final_warning\n\nCopia: $COPY"
    fi
    if ui_question "Listo. ¿Abrir el juego ahora?"; then
      nohup "$COPY/jugar_es.sh" >/dev/null 2>&1 &
    fi
  fi
}

if ((LIST_PAIRS)); then
  lf_lang_tags
  exit 0
fi

if ((LIST_ENGINES)); then
  list_engines
  exit $?
fi

if (( ! HEADLESS && ! WIZARD )); then
  if has_graphical_env; then
    if tk_py=$(tk_python); then
      exec "$tk_py" "$SCRIPT_DIR/lf_gui_tk.py"
    fi
    hint=$(tk_missing_hint)
    printf 'Tkinter no está disponible. Instálalo con: %s\n' "$hint" >&2
    printf 'El comando no se ejecuta automáticamente. Se usará el asistente --wizard.\n' >&2
  else
    printf 'Sin entorno gráfico; se usará el asistente --wizard.\n' >&2
  fi
fi

main "$@"
