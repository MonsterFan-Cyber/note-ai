#!/usr/bin/env sh
# 为 macOS / Linux 将 skills/<name> 软链接到 Harness 技能目录，行为对齐 install-skills.ps1。
set -u

usage() {
    cat <<'EOF'
用法: install-skills.sh [--skills-root DIR] [--dry-run]

  --skills-root DIR  目标技能目录，默认 $CODEX_HOME/skills，未设置时用 ~/.codex/skills
  -n, --dry-run      仅预览，不创建链接
  -h, --help         显示本帮助

逐个为 chat、note、note-reading、note-draw 创建指向本仓库 skills/<name> 的软链接。
已指向本仓库的链接会跳过，冲突项保留并报告名称。
EOF
}

skills_root=''
dry_run=0
while [ $# -gt 0 ]; do
    case "$1" in
        --skills-root)
            shift
            if [ $# -eq 0 ]; then
                printf '缺少 --skills-root 的参数值\n' >&2
                usage >&2
                exit 2
            fi
            skills_root=$1
            ;;
        --skills-root=*)
            skills_root=${1#*=}
            ;;
        -n|--dry-run)
            dry_run=1
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            printf '未知参数: %s\n' "$1" >&2
            usage >&2
            exit 2
            ;;
    esac
    shift
done

if [ -z "$skills_root" ]; then
    base=${CODEX_HOME:-$HOME/.codex}
    skills_root="$base/skills"
fi

script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P) || {
    printf '无法定位脚本所在目录\n' >&2
    exit 1
}
source_root=$(CDPATH= cd -- "$script_dir/../skills" && pwd -P) || {
    printf '无法定位仓库 skills 目录\n' >&2
    exit 1
}

failed=''
for name in chat note note-reading note-draw; do
    src="$source_root/$name"
    dst="$skills_root/$name"
    if [ ! -f "$src/SKILL.md" ]; then
        printf '警告: %s 缺少 SKILL.md\n' "$src" >&2
        failed="$failed $name"
        continue
    fi
    if [ -L "$dst" ]; then
        if [ "$(readlink "$dst")" = "$src" ]; then
            printf '已链接: %s -> %s\n' "$dst" "$src"
            continue
        fi
        printf '警告: %s 存在冲突链接（已保留）\n' "$dst" >&2
        failed="$failed $name"
        continue
    fi
    if [ -e "$dst" ]; then
        printf '警告: %s 已存在（已保留）\n' "$dst" >&2
        failed="$failed $name"
        continue
    fi
    if [ "$dry_run" -eq 1 ]; then
        printf '将链接: %s -> %s\n' "$dst" "$src"
        continue
    fi
    if [ ! -d "$skills_root" ]; then
        mkdir -p "$skills_root" || {
            printf '警告: 无法创建 %s\n' "$skills_root" >&2
            failed="$failed $name"
            continue
        }
    fi
    if ! ln -s "$src" "$dst"; then
        printf '警告: 创建链接失败 %s\n' "$dst" >&2
        failed="$failed $name"
        continue
    fi
    if [ ! -L "$dst" ] || [ "$(readlink "$dst")" != "$src" ] || [ ! -f "$dst/SKILL.md" ]; then
        printf '警告: 验证失败 %s\n' "$dst" >&2
        failed="$failed $name"
        continue
    fi
    printf '已链接: %s -> %s\n' "$dst" "$src"
done

if [ -n "$failed" ]; then
    printf '未安装:%s\n' "$failed" >&2
    exit 1
fi