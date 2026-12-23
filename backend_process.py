"""Safely inspect and stop the Decky backend identified by its PID file."""

import os
import select
import signal
import subprocess
import sys
import tempfile
from pathlib import Path


def _identity(pid_file: Path) -> tuple[int, str | None] | None:
    try:
        values = pid_file.read_text(encoding="ascii").split()
    except FileNotFoundError:
        return None
    if (
        len(values) not in (1, 2)
        or any(not value.isascii() or not value.isdecimal() for value in values)
        or not 0 < int(values[0]) < 2**31
    ):
        return None
    return int(values[0]), values[1] if len(values) == 2 else None


def _start_time(pid: int) -> str:
    text = Path(f"/proc/{pid}/stat").read_text(encoding="ascii")
    fields = text.rsplit(")", 1)
    if len(fields) != 2 or len(fields[1].split()) < 20:
        raise ValueError(f"Invalid process stat for PID {pid}")
    return fields[1].split()[19]


def _open_owned(pid_file: Path, executables: list[Path]) -> tuple[int, int] | None:
    identity = _identity(pid_file)
    if identity is None:
        return None
    pid, started = identity
    if not hasattr(os, "pidfd_open") or not hasattr(signal, "pidfd_send_signal"):
        raise RuntimeError(
            "Linux pidfd support is required to manage the backend safely"
        )
    try:
        descriptor = os.pidfd_open(pid)
    except ProcessLookupError:
        return None
    try:
        try:
            executable = os.readlink(f"/proc/{pid}/exe")
            allowed = {os.path.realpath(path) for path in executables}
            if executable.removesuffix(" (deleted)") not in allowed:
                os.close(descriptor)
                return None
            current_start = _start_time(pid) if started is not None else None
        except FileNotFoundError:
            if _exited(descriptor, 0):
                os.close(descriptor)
                return None
            raise
        if started is None or current_start != started:
            raise RuntimeError(
                f"PID {pid} belongs to an unverified backend process; stop it manually"
            )
        return pid, descriptor
    except BaseException:
        os.close(descriptor)
        raise


def _exited(descriptor: int, timeout: int) -> bool:
    poller = select.poll()
    poller.register(descriptor, select.POLLIN)
    return bool(poller.poll(timeout))


def start(pid_file: Path, log_file: Path, executable: Path, token: Path) -> None:
    if not hasattr(os, "pidfd_open") or not hasattr(signal, "pidfd_send_signal"):
        raise RuntimeError(
            "Linux pidfd support is required to manage the backend safely"
        )
    descriptor = os.pidfd_open(os.getpid())
    os.close(descriptor)
    with log_file.open("ab") as log:
        process = subprocess.Popen(
            [str(executable), "--control-token-file", str(token)],
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=log,
            start_new_session=True,
        )
    try:
        started = _start_time(process.pid)
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="ascii", dir=pid_file.parent, delete=False
        ) as file:
            temporary = Path(file.name)
            try:
                file.write(f"{process.pid} {started}\n")
                file.flush()
                os.replace(temporary, pid_file)
            finally:
                temporary.unlink(missing_ok=True)
    except BaseException:
        if process.poll() is None:
            process.terminate()
        process.wait()
        raise


def stop(pid_file: Path, executables: list[Path]) -> None:
    owned = _open_owned(pid_file, executables)
    if owned is not None:
        _, descriptor = owned
        try:
            try:
                signal.pidfd_send_signal(descriptor, signal.SIGTERM)
                # Leave room in Decky's five-second unload budget for the caller.
                if not _exited(descriptor, 2000):
                    print(
                        "Backend did not exit after SIGTERM; sending SIGKILL",
                        flush=True,
                    )
                    signal.pidfd_send_signal(descriptor, signal.SIGKILL)
                    if not _exited(descriptor, 1000):
                        raise RuntimeError("Backend did not exit after SIGKILL")
            except ProcessLookupError:
                pass
        finally:
            os.close(descriptor)
    elif pid_file.exists():
        print("Ignoring stale or unrelated backend PID", file=sys.stderr)
    pid_file.unlink(missing_ok=True)


def main() -> int:
    if len(sys.argv) < 4 or sys.argv[1] not in {"start", "stop", "status"}:
        print("Usage: backend_process.py {start|stop|status} ...", file=sys.stderr)
        return 2
    command = sys.argv[1]
    pid_file = Path(sys.argv[2])
    executables = [Path(path) for path in sys.argv[3:]]
    try:
        if command == "start" and len(executables) == 3:
            start(pid_file, *executables)
        elif command == "start":
            raise ValueError("start requires LOG, EXECUTABLE and TOKEN")
        elif command == "stop":
            stop(pid_file, executables)
        else:
            owned = _open_owned(pid_file, executables)
            if owned is None:
                return 1
            pid, descriptor = owned
            os.close(descriptor)
            print(pid)
    except (OSError, RuntimeError, UnicodeError, ValueError) as error:
        print(f"Backend process check failed: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
