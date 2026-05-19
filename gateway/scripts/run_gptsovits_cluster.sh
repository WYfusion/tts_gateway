#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
GATEWAY_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
GPTSOVITS_REPO="${GPTSOVITS_REPO:-/home/rtx5090/data/wy/LLM/GPT-SoVITS}"
API_SCRIPT="${API_SCRIPT:-api_v2.py}"

# 服务清单格式：
# enabled|service_name|host|port|config_path|python_bin|note
# 想临时停用某项时，直接把 enabled 从 1 改成 0，或者整行注释掉。
SERVICES=(
  "1|gpt_sovits_s2proplus_20speaker|127.0.0.1|9881|GPT_SoVITS/configs/tts_infer_20speaker.yaml|/home/rtx5090/program/miniconda3/envs/GPTSoVits/bin/python|Gateway voice_id: gpt_sovits_s2proplus_20speaker"
  "1|gsv_cold_pool_0|127.0.0.1|9890|GPT_SoVITS/configs/tts_infer_cold.yaml|/home/rtx5090/program/miniconda3/envs/GPTSoVits/bin/python|Gateway cold pool for gpt_sovits_s2proplus_20speaker_cold"
)

usage() {
  cat <<'EOF'
用法:
  bash scripts/run_gptsovits_cluster.sh list
  bash scripts/run_gptsovits_cluster.sh start <service_name>
  bash scripts/run_gptsovits_cluster.sh start all

说明:
  - 这是前台脚本。start <service_name> 会直接占用当前终端。
  - start all 只会打印所有已启用服务的启动命令，因为前台模式无法在一个终端里同时持有多个长期进程。
  - 要同时运行多个 GPT-SoVITS 服务，请开多个终端分别执行 start <service_name>。
EOF
}

service_rows() {
  printf '%s\n' "${SERVICES[@]}"
}

list_services() {
  echo "GPT-SoVITS repo: $GPTSOVITS_REPO"
  echo "Gateway config reference:"
  echo "  - hot voice endpoint:  gateway/configs/voices.yaml -> gpt_sovits_s2proplus_20speaker -> http://127.0.0.1:9881"
  echo "  - cold pool endpoint:  gateway/configs/voices.yaml -> cold_pools.gsv_cold_pool_0 -> http://127.0.0.1:9890"
  echo
  printf '%-8s %-38s %-18s %-52s %s\n' "enabled" "service" "bind" "config" "python"
  echo "--------------------------------------------------------------------------------------------------------------------------------"
  while IFS='|' read -r enabled name host port config_path python_bin note; do
    printf '%-8s %-38s %-18s %-52s %s\n' "$enabled" "$name" "${host}:${port}" "$config_path" "$python_bin"
    printf '  note: %s\n' "$note"
  done < <(service_rows)
}

find_service() {
  local target="$1"
  while IFS='|' read -r enabled name host port config_path python_bin note; do
    if [[ "$name" == "$target" ]]; then
      printf '%s|%s|%s|%s|%s|%s|%s\n' "$enabled" "$name" "$host" "$port" "$config_path" "$python_bin" "$note"
      return 0
    fi
  done < <(service_rows)
  return 1
}

print_start_command() {
  local name="$1"
  local host="$2"
  local port="$3"
  local config_path="$4"
  local python_bin="$5"
  echo "cd $GPTSOVITS_REPO && \"$python_bin\" \"$API_SCRIPT\" -a \"$host\" -p \"$port\" -c \"$config_path\""
}

start_service() {
  local target="$1"
  local service
  if ! service="$(find_service "$target")"; then
    echo "未找到服务: $target" >&2
    echo >&2
    list_services >&2
    exit 1
  fi

  IFS='|' read -r enabled name host port config_path python_bin note <<<"$service"
  if [[ "$enabled" != "1" ]]; then
    echo "服务已禁用: $name" >&2
    echo "如需启用，请把脚本里的 enabled 改成 1。" >&2
    exit 1
  fi
  if [[ ! -d "$GPTSOVITS_REPO" ]]; then
    echo "GPT-SoVITS repo 不存在: $GPTSOVITS_REPO" >&2
    exit 1
  fi
  if [[ ! -x "$python_bin" ]]; then
    echo "Python 不可执行: $python_bin" >&2
    exit 1
  fi

  cd "$GPTSOVITS_REPO"
  echo "启动服务: $name"
  echo "说明: $note"
  echo "命令: $python_bin $API_SCRIPT -a $host -p $port -c $config_path"
  exec "$python_bin" "$API_SCRIPT" -a "$host" -p "$port" -c "$config_path"
}

print_all_start_commands() {
  echo "前台模式下无法在一个终端里同时保活多个 GPT-SoVITS 进程。"
  echo "请为每个已启用服务各开一个终端，分别执行下面的命令："
  echo
  while IFS='|' read -r enabled name host port config_path python_bin note; do
    [[ "$enabled" == "1" ]] || continue
    echo "# $name"
    print_start_command "$name" "$host" "$port" "$config_path" "$python_bin"
    echo
  done < <(service_rows)
}

main() {
  local action="${1:-list}"
  local target="${2:-}"

  case "$action" in
    list)
      list_services
      ;;
    start)
      if [[ -z "$target" ]]; then
        usage
        exit 1
      fi
      if [[ "$target" == "all" ]]; then
        print_all_start_commands
      else
        start_service "$target"
      fi
      ;;
    help|-h|--help)
      usage
      ;;
    *)
      usage
      exit 1
      ;;
  esac
}

main "$@"
