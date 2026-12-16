#!/usr/bin/env bash
# 把 skills/* 软链到各 agent 的全局 skills 目录。可重复运行。
# 用法：./install.sh [claude] [codex] [antigravity]   （不带参数 = 全部）
# 只新建软链，或更新已经指向本仓库的软链和失效软链；别的包装的同名 skill 不覆盖。
# skill 改名或删除后留下的、指向本仓库的失效软链会被清掉。
set -euo pipefail

src="$(cd "$(dirname "$0")/skills" && pwd)"
targets=("$@")
[ ${#targets[@]} -eq 0 ] && targets=(claude codex antigravity)

for t in "${targets[@]}"; do
  case "$t" in
    claude)      dest="$HOME/.claude/skills" ;;
    codex)       dest="$HOME/.codex/skills" ;;
    antigravity) dest="$HOME/.gemini/config/skills" ;;
    *) echo "未知目标: $t" >&2; exit 1 ;;
  esac
  mkdir -p "$dest"

  for link in "$dest"/*; do
    [ -L "$link" ] || continue
    case "$(readlink "$link")" in
      "$src"/*)
        if [ ! -e "$link" ]; then
          rm "$link"
          echo "清理 ${link}：指向的 skill 已不存在"
        fi ;;
    esac
  done

  for skill in "$src"/*/; do
    name="$(basename "$skill")"
    link="$dest/$name"
    if [ -L "$link" ]; then
      case "$(readlink "$link")" in
        "$src"/*) ;;
        *)
          if [ -e "$link" ]; then
            echo "跳过 ${link}：已指向别处（$(readlink "$link")）" >&2
            continue
          fi ;;
      esac
    elif [ -e "$link" ]; then
      echo "跳过 ${link}：已存在且不是软链" >&2
      continue
    fi
    ln -sfn "${skill%/}" "$link"
    echo "$link -> ${skill%/}"
  done
done
