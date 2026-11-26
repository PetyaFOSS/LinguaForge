#!/usr/bin/env bash
# Pares de idioma soportados por el lanzador.
# Formato: "source|target|renpy_language|label".
# Solo se listan pares probados; hoy únicamente en a es.
# shellcheck disable=SC2034
LF_LANG_PAIRS=(
  "en|es|spanish|Inglés a Español"
)

lf_pair_label() {
  local pair src tgt lang label
  for pair in "${LF_LANG_PAIRS[@]}"; do
    IFS='|' read -r src tgt lang label <<<"$pair"
    if [[ "$src" == "$1" && "$tgt" == "$2" ]]; then
      printf '%s\n' "$label"
      return 0
    fi
  done
  return 1
}

lf_renpy_language() {
  local pair src tgt lang label
  for pair in "${LF_LANG_PAIRS[@]}"; do
    IFS='|' read -r src tgt lang label <<<"$pair"
    if [[ "$tgt" == "$1" ]]; then
      printf '%s\n' "$lang"
      return 0
    fi
  done
  return 1
}

lf_pair_exists() {
  local pair src tgt lang label
  for pair in "${LF_LANG_PAIRS[@]}"; do
    IFS='|' read -r src tgt lang label <<<"$pair"
    if [[ "$src" == "$1" && "$tgt" == "$2" ]]; then
      return 0
    fi
  done
  return 1
}

lf_lang_tags() {
  local pair src tgt lang label
  for pair in "${LF_LANG_PAIRS[@]}"; do
    IFS='|' read -r src tgt lang label <<<"$pair"
    printf '%s|%s|%s|%s\n' "$src" "$tgt" "$lang" "$label"
  done
}
