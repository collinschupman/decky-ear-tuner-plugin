#!/bin/bash

SCRIPT_DIR="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" && pwd)"
if [[ "$(basename "${SCRIPT_DIR}")" == "bin" && -f "${SCRIPT_DIR}/../main.py" ]]; then
    SCRIPT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
fi

DEVELOPMENT_BACKEND_BIN="${SCRIPT_DIR}/native/build-current/decky_ear_tuner_backend"
RELEASE_BACKEND_BIN="${SCRIPT_DIR}/shared/ear-tuner/native/build/decky_ear_tuner_backend"
if [[ -x "${DEVELOPMENT_BACKEND_BIN}" ]]; then
    BACKEND_BIN="${DEVELOPMENT_BACKEND_BIN}"
elif [[ -f "${SCRIPT_DIR}/bin/decky_ear_tuner_backend" ]]; then
    BACKEND_BIN="${SCRIPT_DIR}/bin/decky_ear_tuner_backend"
else
    BACKEND_BIN="${RELEASE_BACKEND_BIN}"
fi
HTTP_PORT=19285
CONTROL_API_URL="http://127.0.0.1:${HTTP_PORT}/api/v1/control"
DIAGNOSTICS_API_URL="http://127.0.0.1:${HTTP_PORT}/api/v1/diagnostics"

run_host() {
    if [[ -n "${FLATPAK_ID:-}" ]] && command -v flatpak-spawn > /dev/null 2>&1; then
        flatpak-spawn --host "$@"
    else
        "$@"
    fi
}

CREDENTIALS_HELPER="${SCRIPT_DIR}/shared/ear-tuner/src/ear_tuner/control_credentials.py"
if [[ ! -f "${CREDENTIALS_HELPER}" ]]; then
    CREDENTIALS_HELPER="${SCRIPT_DIR}/py_modules/ear_tuner/control_credentials.py"
fi
if [[ ! -f "${CREDENTIALS_HELPER}" ]]; then
    CREDENTIALS_HELPER="${SCRIPT_DIR}/ear_tuner/control_credentials.py"
fi
PROCESS_HELPER="${SCRIPT_DIR}/backend_process.py"
if [[ ! -f "${PROCESS_HELPER}" ]]; then
    PROCESS_HELPER="${SCRIPT_DIR}/bin/backend_process.py"
fi
# shellcheck disable=SC2016 # Expanded by the host shell.
_runtime=$(run_host sh -c 'printf "%s" "${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"')
BACKEND_LOG="${_runtime}/ear-tuner-backend.log"
BACKEND_PID_FILE="${_runtime}/ear-tuner-backend.pid"

control_request() {
    run_host python3 "${CREDENTIALS_HELPER}" request "$1"
}

start_backend() {
    stop_backend || return 1
    if [[ ! -f "${BACKEND_BIN}" ]]; then
        echo "ERROR: ${BACKEND_BIN} not found" >&2
        return 1
    fi
    if [[ ! -x "${BACKEND_BIN}" ]] && ! run_host chmod u+x "${BACKEND_BIN}"; then
        echo "ERROR: ${BACKEND_BIN} is not executable" >&2
        return 1
    fi
    local token_file
    token_file=$(run_host python3 "${CREDENTIALS_HELPER}" ensure) || return 1
    echo "Starting native PipeWire backend..."
    run_host python3 "${PROCESS_HELPER}" start "${BACKEND_PID_FILE}" \
        "${BACKEND_LOG}" "${BACKEND_BIN}" "${token_file}" || return 1
    echo "Backend launch requested"
}

stop_backend() {
    run_host python3 "${PROCESS_HELPER}" stop "${BACKEND_PID_FILE}" \
        "${DEVELOPMENT_BACKEND_BIN}" "${SCRIPT_DIR}/bin/decky_ear_tuner_backend" \
        "${RELEASE_BACKEND_BIN}"
}

remove_legacy_alert_policy() {
    local config_home policy_file
    # shellcheck disable=SC2016 # Expanded by the host shell.
    config_home=$(run_host sh -c 'printf "%s" "${XDG_CONFIG_HOME:-${HOME}/.config}"')
    policy_file="${config_home}/pipewire/pipewire-pulse.conf.d/90-ear-tuner-alert-routing.conf"
    if run_host test -f "${policy_file}"; then
        echo "Removing volume feedback routing policy..."
        run_host rm -f "${policy_file}"
        run_host systemctl --user restart pipewire-pulse.service
    fi
}

wait_for_http() {
    local timeout="${1:-10}"
    local elapsed=0
    echo "Waiting for backend HTTP..."
    while ! control_request "${CONTROL_API_URL}?left=0&right=0" > /dev/null 2>&1; do
        sleep 0.5
        elapsed=$((elapsed + 1))
        if ((elapsed >= timeout * 2)); then
            echo "ERROR: Backend not ready after ${timeout}s" >&2
            return 1
        fi
    done
    echo "Backend HTTP ready."
}

cmd_start() {
    echo "=== Starting Ear Tuner ==="
    if ! start_backend; then
        return 1
    fi
    if ! wait_for_http 10; then
        stop_backend
        return 1
    fi
    echo "=== Ear Tuner started ==="
}

cmd_stop() {
    echo "=== Stopping Ear Tuner ==="
    stop_backend || return 1
    echo "=== Ear Tuner stopped ==="
}

cmd_status() {
    echo "--- Ear Tuner status ---"
    local pid status
    pid=$(run_host python3 "${PROCESS_HELPER}" status "${BACKEND_PID_FILE}" \
        "${DEVELOPMENT_BACKEND_BIN}" "${SCRIPT_DIR}/bin/decky_ear_tuner_backend" \
        "${RELEASE_BACKEND_BIN}")
    status=$?
    if [[ "${status}" -eq 0 ]]; then
        echo "backend  : running (pid ${pid})"
        echo "scheduler: TID CLS RTPRIO PRI COMMAND (FF/RR indicates real-time)"
        run_host ps -L -p "${pid}" -o tid=,cls=,rtprio=,pri=,comm= || true
        local diagnostics
        diagnostics=$(control_request "${DIAGNOSTICS_API_URL}" 2> /dev/null || true)
        if [[ -n "${diagnostics}" ]]; then
            echo "audio    : ${diagnostics}"
        else
            echo "audio    : diagnostics unavailable"
        fi
    elif [[ "${status}" -ne 1 ]]; then
        echo "backend  : process check failed" >&2
        return "${status}"
    elif run_host test -f "${BACKEND_PID_FILE}"; then
        echo "backend  : stopped (stale pid file)"
    else
        echo "backend  : stopped"
    fi
    echo "---------------------------"
}

trap cmd_stop SIGINT SIGTERM

case "${1:-}" in
    start)
        cmd_start
        ;;
    stop)
        cmd_stop
        ;;
    status)
        cmd_status
        ;;
    output-id)
        run_host pactl get-default-sink
        ;;
    output-ready)
        run_host pw-cli info 0 > /dev/null 2>&1
        ;;
    uninstall)
        cmd_stop || exit $?
        remove_legacy_alert_policy
        ;;
    *)
        echo "Usage: $0 {start|stop|status|output-id|output-ready|uninstall}" >&2
        exit 1
        ;;
esac
