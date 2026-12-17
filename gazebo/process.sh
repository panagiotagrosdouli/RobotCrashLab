#!/usr/bin/env bash
# Source this file in an orchestration script. The background PID is the
# actual exec'd process, not a shell that silently retains ignored SIGINT.
interruptible() {
  exec python3 -c 'import os,signal,sys; signal.signal(signal.SIGINT,signal.SIG_DFL); signal.signal(signal.SIGTERM,signal.SIG_DFL); os.execvp(sys.argv[1],sys.argv[1:])' "$@"
}
bounded_stop() {
  local pid="${1:-}" label="${2:-process}" i
  [[ -n "$pid" ]] || return 0
  if kill -0 "$pid" 2>/dev/null; then
    kill -INT "$pid" 2>/dev/null || true
    for i in $(seq 1 50); do
      kill -0 "$pid" 2>/dev/null || break
      sleep .2
    done
    if kill -0 "$pid" 2>/dev/null; then
      echo "$label did not finalize on SIGINT; terminating" >&2
      kill -TERM "$pid" 2>/dev/null || true
      for i in $(seq 1 15); do kill -0 "$pid" 2>/dev/null || break; sleep .2; done
      kill -KILL "$pid" 2>/dev/null || true
      wait "$pid" 2>/dev/null || true
      return 1
    fi
  fi
  wait "$pid" 2>/dev/null || true
}
