import importlib.util
import os
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[2]
SERVICE_SCRIPT = ROOT / "service.sh"
SPEC = importlib.util.spec_from_file_location(
    "backend_process", ROOT / "backend_process.py"
)
backend_process = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(backend_process)


class BackendProcessTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)
        self.pid_file = Path(self.tempdir.name) / "backend.pid"
        self.pid_file.write_text("1234 999\n", encoding="utf-8")
        self.backend = Path(self.tempdir.name) / "backend"
        self.backend.touch()

    def test_stale_pid_never_signals_an_unrelated_process(self):
        with (
            patch.object(
                backend_process.os, "pidfd_open", return_value=42, create=True
            ),
            patch.object(backend_process.os, "readlink", return_value="/unrelated"),
            patch.object(backend_process.os.path, "realpath", side_effect=os.fspath),
            patch.object(backend_process.os, "close"),
            patch.object(
                backend_process.signal, "pidfd_send_signal", create=True
            ) as send,
        ):
            backend_process.stop(self.pid_file, [self.backend])
        send.assert_not_called()
        self.assertFalse(self.pid_file.exists())

    def test_owned_backend_is_signaled_using_its_pidfd(self):
        poller = Mock()
        poller.poll.return_value = [(42, 1)]
        with (
            patch.object(
                backend_process.os, "pidfd_open", return_value=42, create=True
            ),
            patch.object(
                backend_process.os, "readlink", return_value=str(self.backend)
            ),
            patch.object(backend_process.os.path, "realpath", side_effect=os.fspath),
            patch.object(backend_process, "_start_time", return_value="999"),
            patch.object(backend_process.os, "close"),
            patch.object(backend_process.select, "poll", return_value=poller),
            patch.object(
                backend_process.signal, "pidfd_send_signal", create=True
            ) as send,
        ):
            backend_process.stop(self.pid_file, [self.backend])
        send.assert_called_once_with(42, signal.SIGTERM)
        self.assertFalse(self.pid_file.exists())

    def test_failure_to_signal_keeps_pid_file(self):
        with (
            patch.object(
                backend_process.os, "pidfd_open", return_value=42, create=True
            ),
            patch.object(
                backend_process.os, "readlink", return_value=str(self.backend)
            ),
            patch.object(backend_process.os.path, "realpath", side_effect=os.fspath),
            patch.object(backend_process, "_start_time", return_value="999"),
            patch.object(backend_process.os, "close"),
            patch.object(
                backend_process.signal,
                "pidfd_send_signal",
                side_effect=PermissionError("denied"),
                create=True,
            ),
        ):
            with self.assertRaises(PermissionError):
                backend_process.stop(self.pid_file, [self.backend])
        self.assertTrue(self.pid_file.exists())

    def test_backend_exit_during_inspection_is_treated_as_stale(self):
        with (
            patch.object(
                backend_process.os, "pidfd_open", return_value=42, create=True
            ),
            patch.object(
                backend_process.os, "readlink", return_value=str(self.backend)
            ),
            patch.object(backend_process.os.path, "realpath", side_effect=os.fspath),
            patch.object(backend_process, "_start_time", side_effect=FileNotFoundError),
            patch.object(backend_process, "_exited", return_value=True),
            patch.object(backend_process.os, "close"),
            patch.object(
                backend_process.signal, "pidfd_send_signal", create=True
            ) as send,
        ):
            backend_process.stop(self.pid_file, [self.backend])
        send.assert_not_called()
        self.assertFalse(self.pid_file.exists())

    def test_reused_pid_of_same_executable_is_not_signaled(self):
        with (
            patch.object(
                backend_process.os, "pidfd_open", return_value=42, create=True
            ),
            patch.object(
                backend_process.os, "readlink", return_value=str(self.backend)
            ),
            patch.object(backend_process.os.path, "realpath", side_effect=os.fspath),
            patch.object(backend_process, "_start_time", return_value="1000"),
            patch.object(backend_process.os, "close"),
            patch.object(
                backend_process.signal, "pidfd_send_signal", create=True
            ) as send,
        ):
            with self.assertRaises(RuntimeError):
                backend_process.stop(self.pid_file, [self.backend])
        send.assert_not_called()
        self.assertTrue(self.pid_file.exists())

    def test_legacy_backend_pid_requires_manual_stop(self):
        self.pid_file.write_text("1234\n", encoding="utf-8")
        with (
            patch.object(
                backend_process.os, "pidfd_open", return_value=42, create=True
            ),
            patch.object(
                backend_process.os, "readlink", return_value=str(self.backend)
            ),
            patch.object(backend_process.os.path, "realpath", side_effect=os.fspath),
            patch.object(backend_process.os, "close"),
            patch.object(
                backend_process.signal, "pidfd_send_signal", create=True
            ) as send,
        ):
            with self.assertRaises(RuntimeError):
                backend_process.stop(self.pid_file, [self.backend])
        send.assert_not_called()
        self.assertTrue(self.pid_file.exists())

    def test_unresponsive_owned_backend_is_killed_using_same_pidfd(self):
        poller = Mock()
        poller.poll.side_effect = [[], [(42, 1)]]
        with (
            patch.object(
                backend_process.os, "pidfd_open", return_value=42, create=True
            ),
            patch.object(
                backend_process.os, "readlink", return_value=str(self.backend)
            ),
            patch.object(backend_process.os.path, "realpath", side_effect=os.fspath),
            patch.object(backend_process, "_start_time", return_value="999"),
            patch.object(backend_process.os, "close"),
            patch.object(backend_process.select, "poll", return_value=poller),
            patch.object(
                backend_process.signal, "pidfd_send_signal", create=True
            ) as send,
        ):
            backend_process.stop(self.pid_file, [self.backend])
        self.assertEqual(
            [call.args for call in send.call_args_list],
            [(42, signal.SIGTERM), (42, signal.SIGKILL)],
        )

    def test_start_records_pid_and_kernel_start_time(self):
        process = Mock(pid=1234)
        with (
            patch.object(
                backend_process.os, "pidfd_open", return_value=42, create=True
            ),
            patch.object(backend_process.os, "close"),
            patch.object(backend_process.signal, "pidfd_send_signal", create=True),
            patch.object(backend_process.subprocess, "Popen", return_value=process),
            patch.object(backend_process, "_start_time", return_value="999"),
        ):
            backend_process.start(
                self.pid_file,
                self.pid_file.parent / "backend.log",
                self.backend,
                Path("/token"),
            )
        self.assertEqual(self.pid_file.read_text(), "1234 999\n")


@unittest.skipUnless(sys.platform == "linux", "Requires Linux pidfds")
class LinuxBackendProcessTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)
        self.pid_file = Path(self.tempdir.name) / "backend.pid"
        self.process = subprocess.Popen(
            [sys.executable, "-c", "import time; time.sleep(60)"]
        )
        self.addCleanup(self._stop_process)

    def _stop_process(self):
        if self.process.poll() is None:
            self.process.terminate()
        self.process.wait(timeout=5)

    def test_owned_process_is_stopped_via_pidfd(self):
        started = backend_process._start_time(self.process.pid)
        self.pid_file.write_text(f"{self.process.pid} {started}\n", encoding="ascii")

        backend_process.stop(self.pid_file, [Path(sys.executable)])

        self.assertEqual(self.process.wait(timeout=5), -signal.SIGTERM)
        self.assertFalse(self.pid_file.exists())

    def test_unresponsive_owned_process_leaves_time_for_plugin_unload(self):
        started = backend_process._start_time(self.process.pid)
        self.pid_file.write_text(f"{self.process.pid} {started}\n", encoding="ascii")
        self.process.send_signal(signal.SIGSTOP)
        try:
            os.waitpid(self.process.pid, os.WUNTRACED)
            before = time.monotonic()
            backend_process.stop(self.pid_file, [Path(sys.executable)])
            self.assertLess(time.monotonic() - before, 3)
            self.assertEqual(self.process.wait(timeout=1), -signal.SIGKILL)
            self.assertFalse(self.pid_file.exists())
        finally:
            if self.process.poll() is None:
                self.process.kill()

    def test_mismatched_start_time_does_not_stop_process(self):
        started = int(backend_process._start_time(self.process.pid)) + 1
        self.pid_file.write_text(f"{self.process.pid} {started}\n", encoding="ascii")

        with self.assertRaises(RuntimeError):
            backend_process.stop(self.pid_file, [Path(sys.executable)])

        self.assertIsNone(self.process.poll())
        self.assertTrue(self.pid_file.exists())


class SmartFilterServiceTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.root = Path(self.tempdir.name).resolve()
        self.runtime = self.root / "runtime"
        self.runtime.mkdir(mode=0o700)
        self.service_script = self.root / "service.sh"
        self.service_script.write_text(
            SERVICE_SCRIPT.read_text(encoding="utf-8"), encoding="utf-8"
        )
        self.service_script.chmod(
            self.service_script.stat().st_mode
            | stat.S_IXUSR
            | stat.S_IXGRP
            | stat.S_IXOTH
        )
        shutil.copyfile(ROOT / "backend_process.py", self.root / "backend_process.py")
        self.backend = (
            self.root / "native" / "build-current" / "decky_ear_tuner_backend"
        )
        self.backend.parent.mkdir(parents=True)
        self._write_executable(
            self.backend,
            '#!/bin/bash\nprintf \'backend development %s\\n\' "$*" >> "$FAKE_COMMAND_LOG"\n',
        )
        self.release_backend = (
            self.root
            / "shared"
            / "ear-tuner"
            / "native"
            / "build"
            / "decky_ear_tuner_backend"
        )
        self.bin = self.root / "bin"
        self.bin.mkdir()
        self.command_log = self.root / "commands.log"
        self.config_home = self.root / "config"
        self.env = os.environ.copy()
        self.env.update(
            {
                "PATH": f"{self.bin}:{self.env['PATH']}",
                "XDG_RUNTIME_DIR": str(self.runtime),
                "XDG_CONFIG_HOME": str(self.config_home),
                "FLATPAK_ID": "",
                "FAKE_COMMAND_LOG": str(self.command_log),
            }
        )
        helper = (
            self.root
            / "shared"
            / "ear-tuner"
            / "src"
            / "ear_tuner"
            / "control_credentials.py"
        )
        helper.parent.mkdir(parents=True)
        shutil.copyfile(
            ROOT / "shared/ear-tuner/src/ear_tuner/control_credentials.py", helper
        )
        self._write_fake_commands()

    def tearDown(self):
        self.tempdir.cleanup()

    def _write_executable(self, path: Path, content: str):
        path.write_text(content, encoding="utf-8")
        path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

    def _write_fake_commands(self):
        self._write_executable(
            self.bin / "python3",
            "#!/bin/bash\n"
            'if [[ "$1" == *backend_process.py ]]; then\n'
            '    printf \'process %s\\n\' "$2" >> "$FAKE_COMMAND_LOG"\n'
            '    if [[ "${FAKE_PROCESS_STATUS:-0}" != 0 ]]; then exit "$FAKE_PROCESS_STATUS"; fi\n'
            '    if [[ "$2" == start ]]; then\n'
            '        "$5" --control-token-file "$6" > "$4" 2>&1 &\n'
            '        printf "%s 999\\n" "$!" > "$3"\n'
            "    fi\n"
            '    if [[ "$2" == stop ]]; then rm -f "$3"; fi\n'
            '    if [[ "$2" == status ]]; then cut -d " " -f 1 "$3"; fi\n'
            "    exit 0\n"
            "fi\n"
            f'if [[ "$2" != request ]]; then exec "{sys.executable}" "$@"; fi\n'
            "shift 2\n"
            'printf \'control-request %s\\n\' "$*" >> "$FAKE_COMMAND_LOG"\n'
            'if [[ "${FAKE_CURL_STATUS:-0}" != 0 ]]; then\n'
            '    exit "$FAKE_CURL_STATUS"\n'
            "fi\n"
            'if [[ "$*" == *"/api/v1/diagnostics"* ]]; then\n'
            "    printf '%s\\n' '{\"ingress\":{\"deadline_misses\":0}}'\n"
            "    exit 0\n"
            "fi\n"
            "for _attempt in {1..100}; do\n"
            "    grep -q '^backend ' \"$FAKE_COMMAND_LOG\" && exit 0\n"
            "    /usr/bin/sleep 0.01\n"
            "done\n"
            "exit 1\n",
        )
        self._write_executable(
            self.bin / "pw-cli",
            "#!/bin/bash\n"
            'printf \'pw-cli %s\\n\' "$*" >> "$FAKE_COMMAND_LOG"\n'
            'exit "${FAKE_PW_CLI_STATUS:-0}"\n',
        )
        self._write_executable(
            self.bin / "pactl",
            "#!/bin/bash\n"
            'printf \'pactl %s\n\' "$*" >> "$FAKE_COMMAND_LOG"\n'
            "printf '%s\n' \"${FAKE_DEFAULT_SINK:-test-headphones}\"\n",
        )
        self._write_executable(
            self.bin / "flatpak-spawn",
            "#!/bin/bash\n"
            'printf \'flatpak-spawn %s\\n\' "$*" >> "$FAKE_COMMAND_LOG"\n'
            'if [[ "$1" == "--host" ]]; then\n'
            "    shift\n"
            '    export XDG_CONFIG_HOME="${HOST_XDG_CONFIG_HOME:-${XDG_CONFIG_HOME:-}}"\n'
            "fi\n"
            '"$@"\n',
        )
        self._write_executable(self.bin / "sleep", "#!/bin/bash\nexit 0\n")
        self._write_executable(
            self.bin / "systemctl",
            '#!/bin/bash\nprintf \'systemctl %s\\n\' "$*" >> "$FAKE_COMMAND_LOG"\n',
        )
        self._write_executable(
            self.bin / "ps",
            "#!/bin/bash\n"
            'printf \'ps %s\\n\' "$*" >> "$FAKE_COMMAND_LOG"\n'
            "printf '%s\\n' '1234  FF     88 128 data-loop'\n",
        )

    def _run_service(self, command: str, **environment):
        env = self.env.copy()
        env.update(environment)
        return subprocess.run(
            ["bash", str(self.service_script), command],
            capture_output=True,
            text=True,
            env=env,
            check=False,
        )

    def _commands(self) -> str:
        if not self.command_log.exists():
            return ""
        return self.command_log.read_text(encoding="utf-8")

    def test_start_launches_backend_and_waits_for_control_api(self):
        completed = self._run_service("start")

        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("Ear Tuner started", completed.stdout)
        self.assertTrue((self.runtime / "ear-tuner-backend.pid").exists())
        self.assertIn(
            "control-request http://127.0.0.1:19285/api/v1/control?left=0&right=0",
            self._commands(),
        )
        self.assertIn("backend development", self._commands())
        token_path = self.runtime / "ear-tuner" / "control.token"
        self.assertIn(f"--control-token-file {token_path}", self._commands())
        self.assertNotIn(token_path.read_text().strip(), self._commands())

    def test_start_fails_closed_when_credentials_cannot_be_provisioned(self):
        self.runtime.chmod(0o755)
        completed = self._run_service("start")

        self.assertNotEqual(completed.returncode, 0)
        self.assertIn("private permissions", completed.stderr)
        self.assertNotIn("backend development", self._commands())
        self.assertFalse((self.runtime / "ear-tuner-backend.pid").exists())

    def test_start_uses_packaged_credentials_helper_when_source_is_excluded(self):
        source = (
            self.root
            / "shared"
            / "ear-tuner"
            / "src"
            / "ear_tuner"
            / "control_credentials.py"
        )
        packaged = self.root / "py_modules" / "ear_tuner" / "control_credentials.py"
        packaged.parent.mkdir(parents=True)
        source.rename(packaged)

        completed = self._run_service("start")

        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertTrue((self.runtime / "ear-tuner" / "control.token").exists())
        self.assertIn("Ear Tuner started", completed.stdout)

    def test_store_layout_starts_packaged_backend_and_helper(self):
        (self.root / "main.py").touch()
        packaged_script = self.root / "bin" / "service.sh"
        self.service_script.rename(packaged_script)
        self.service_script = packaged_script
        (self.root / "backend_process.py").rename(
            self.root / "bin" / "backend_process.py"
        )
        packaged_backend = self.root / "bin" / "decky_ear_tuner_backend"
        self.backend.rename(packaged_backend)
        packaged_script.chmod(0o644)
        packaged_backend.chmod(0o644)
        source = (
            self.root
            / "shared"
            / "ear-tuner"
            / "src"
            / "ear_tuner"
            / "control_credentials.py"
        )
        packaged = self.root / "py_modules" / "ear_tuner" / "control_credentials.py"
        packaged.parent.mkdir(parents=True)
        source.rename(packaged)

        completed = self._run_service("start")

        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("Ear Tuner started", completed.stdout)
        self.assertIn("backend development", self._commands())
        self.assertTrue((self.runtime / "ear-tuner" / "control.token").exists())
        self.assertTrue(os.access(packaged_backend, os.X_OK))

    def test_start_leaves_output_selection_to_wireplumber(self):
        completed = self._run_service("start")

        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertNotIn("pactl", self._commands())
        self.assertIn("backend development", self._commands())

    def test_start_falls_back_to_release_backend(self):
        self.backend.unlink()
        self.release_backend.parent.mkdir(parents=True)
        self._write_executable(
            self.release_backend,
            "#!/bin/bash\nprintf 'backend release\\n' >> \"$FAKE_COMMAND_LOG\"\n",
        )

        completed = self._run_service("start")

        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("backend release", self._commands())

    def test_start_fails_when_no_backend_is_installed(self):
        self.backend.unlink()

        completed = self._run_service("start")

        self.assertNotEqual(completed.returncode, 0)
        self.assertIn("not found", completed.stderr)
        self.assertFalse((self.runtime / "ear-tuner-backend.pid").exists())

    def test_start_does_not_mutate_audio_routes(self):
        completed = self._run_service("start")

        self.assertEqual(completed.returncode, 0, completed.stderr)
        commands = self._commands()
        self.assertNotIn("wpctl", commands)
        self.assertNotIn("pw-link", commands)
        self.assertNotIn("systemctl", commands)

    def test_start_restarts_an_existing_backend(self):
        completed = self._run_service("start")

        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("process stop", self._commands())

    def test_start_failure_removes_pid_file_and_stops_backend(self):
        completed = self._run_service("start", FAKE_CURL_STATUS="1")

        self.assertNotEqual(completed.returncode, 0)
        self.assertIn("Backend not ready", completed.stderr)
        self.assertFalse((self.runtime / "ear-tuner-backend.pid").exists())
        self.assertIn("process stop", self._commands())

    def test_stop_terminates_backend_and_removes_pid_file(self):
        pid_file = self.runtime / "ear-tuner-backend.pid"
        pid_file.write_text("999999\n", encoding="utf-8")

        completed = self._run_service("stop")

        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertFalse(pid_file.exists())
        commands = self._commands()
        self.assertIn("process stop", commands)

    def test_uninstall_uses_the_stop_lifecycle(self):
        policy_file = (
            self.config_home
            / "pipewire"
            / "pipewire-pulse.conf.d"
            / "90-ear-tuner-alert-routing.conf"
        )
        policy_file.parent.mkdir(parents=True)
        policy_file.write_text("legacy policy\n", encoding="utf-8")

        completed = self._run_service("uninstall")

        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("Ear Tuner stopped", completed.stdout)
        self.assertIn("process stop", self._commands())
        self.assertFalse(policy_file.exists())
        self.assertIn(
            "systemctl --user restart pipewire-pulse.service", self._commands()
        )

    def test_status_reports_stopped_without_pid_file(self):
        completed = self._run_service("status", FAKE_PROCESS_STATUS="1")

        self.assertEqual(completed.returncode, 0)
        self.assertIn("backend  : stopped", completed.stdout)

    def test_status_reports_stale_pid_file(self):
        (self.runtime / "ear-tuner-backend.pid").write_text(
            "999999\n", encoding="utf-8"
        )

        completed = self._run_service("status", FAKE_PROCESS_STATUS="1")

        self.assertEqual(completed.returncode, 0)
        self.assertIn("stale pid file", completed.stdout)

    def test_status_reports_scheduler_and_audio_diagnostics(self):
        (self.runtime / "ear-tuner-backend.pid").write_text(
            f"{os.getpid()}\n", encoding="utf-8"
        )

        completed = self._run_service("status")

        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("FF     88", completed.stdout)
        self.assertIn('"deadline_misses":0', completed.stdout)
        self.assertIn(f"ps -L -p {os.getpid()}", self._commands())
        self.assertIn("/api/v1/diagnostics", self._commands())

    def test_output_ready_checks_pipewire_core(self):
        completed = self._run_service("output-ready")

        self.assertEqual(completed.returncode, 0)
        self.assertIn("pw-cli info 0", self._commands())

    def test_output_id_reports_the_current_default_sink(self):
        completed = self._run_service("output-id", FAKE_DEFAULT_SINK="usb-headset")

        self.assertEqual(completed.returncode, 0)
        self.assertEqual(completed.stdout.strip(), "usb-headset")
        self.assertIn("pactl get-default-sink", self._commands())

    def test_output_ready_propagates_pipewire_failure(self):
        completed = self._run_service("output-ready", FAKE_PW_CLI_STATUS="1")

        self.assertNotEqual(completed.returncode, 0)

    def test_flatpak_commands_execute_on_host(self):
        completed = self._run_service(
            "output-ready", FLATPAK_ID="com.valvesoftware.Steam"
        )

        self.assertEqual(completed.returncode, 0)
        self.assertIn("flatpak-spawn --host pw-cli info 0", self._commands())

    def test_flatpak_stop_manages_pid_file_on_host(self):
        pid_file = self.runtime / "ear-tuner-backend.pid"
        pid_file.write_text("999999\n", encoding="utf-8")

        completed = self._run_service("stop", FLATPAK_ID="com.visualstudio.code")

        self.assertEqual(completed.returncode, 0, completed.stderr)
        commands = self._commands()
        self.assertIn("flatpak-spawn --host python3", commands)
        self.assertIn("process stop", commands)
        self.assertFalse(pid_file.exists())

    def test_start_aborts_if_owned_backend_cannot_be_stopped(self):
        completed = self._run_service("start", FAKE_PROCESS_STATUS="2")

        self.assertNotEqual(completed.returncode, 0)
        self.assertNotIn("backend development", self._commands())

    def test_unknown_command_returns_usage_error(self):
        completed = self._run_service("watch-route")

        self.assertNotEqual(completed.returncode, 0)
        self.assertIn("Usage:", completed.stderr)


if __name__ == "__main__":
    unittest.main()
