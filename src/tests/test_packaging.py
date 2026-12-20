import os
import platform
import shutil
import socket
import subprocess
import sys
import tarfile
import tempfile
import time
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SHARED = ROOT / "shared" / "ear-tuner"


@unittest.skipUnless(
    sys.platform == "linux"
    and platform.machine() == "x86_64"
    and shutil.which("pipewire"),
    "Linux x86-64 and PipeWire are required",
)
class TrackedBackendTests(unittest.TestCase):
    def test_tracked_backend_rejects_malformed_control_parameters(self):
        with tempfile.TemporaryDirectory() as runtime:
            runtime_dir = Path(runtime)
            environment = {**os.environ, "XDG_RUNTIME_DIR": runtime}
            environment.pop("LD_LIBRARY_PATH", None)
            token = "a" * 64
            token_path = runtime_dir / "control.token"
            token_path.write_text(token + "\n", encoding="ascii")
            token_path.chmod(0o600)
            processes: list[subprocess.Popen[bytes]] = []

            def wait_for(path: Path, process: subprocess.Popen[bytes]) -> None:
                for _ in range(100):
                    if path.exists():
                        return
                    if process.poll() is not None:
                        self.fail(f"{process.args!r} exited with {process.returncode}")
                    time.sleep(0.1)
                self.fail(f"{path} was not created")

            try:
                pipewire = subprocess.Popen(
                    ["pipewire"],
                    env=environment,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                processes.append(pipewire)
                wait_for(runtime_dir / "pipewire-0", pipewire)
                backend = subprocess.Popen(
                    [
                        str(SHARED / "native/build/decky_ear_tuner_backend"),
                        "--control-token-file",
                        str(token_path),
                    ],
                    env=environment,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                processes.append(backend)
                socket_path = runtime_dir / "control.sock"
                wait_for(socket_path, backend)

                def request(query: str) -> bytes:
                    with socket.socket(socket.AF_UNIX) as connection:
                        connection.settimeout(3)
                        connection.connect(str(socket_path))
                        connection.sendall(
                            (
                                f"GET /api/v1/control?{query} HTTP/1.1\r\n"
                                f"Host: localhost\r\n"
                                f"Authorization: Bearer {token}\r\n\r\n"
                            ).encode()
                        )
                        return connection.recv(4096).split(b"\r\n", 1)[0]

                self.assertIn(b"200 OK", request("focus_enabled=0"))
                self.assertIn(
                    b"400 Bad Request",
                    request("focus_enabled=1&output_gain=nan"),
                )
            finally:
                for process in reversed(processes):
                    if process.poll() is None:
                        process.terminate()
                        try:
                            process.wait(timeout=5)
                        except subprocess.TimeoutExpired:
                            process.kill()
                            process.wait()


class PackagingTests(unittest.TestCase):
    def test_release_archive_uses_neutral_ownership_and_preserves_executable_modes(
        self,
    ):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            script = root / "scripts" / "package_decky.sh"
            script.parent.mkdir()
            shutil.copyfile(ROOT / "scripts" / "package_decky.sh", script)
            shutil.copyfile(
                ROOT / "scripts" / "install_beta.sh",
                root / "scripts" / "install_beta.sh",
            )
            for name in (
                "LICENSE",
                "package.json",
                "plugin.json",
                "main.py",
                "service.sh",
                "backend_process.py",
            ):
                (root / name).write_text(name, encoding="utf-8")
            (root / "docs").mkdir()
            (root / "docs" / "THIRD_PARTY_NOTICES.md").write_text("notices")
            (root / "dist" / "assets").mkdir(parents=True)
            (root / "dist" / "index.js").write_text("bundle")
            (root / "dist" / "assets" / "sample.wav").write_bytes(b"sample")
            (root / "py_modules" / "ear_tuner").mkdir(parents=True)
            (root / "py_modules" / "ear_tuner" / "application_service.py").touch()
            backend = root / "native" / "build" / "decky_ear_tuner_backend"
            backend.parent.mkdir(parents=True)
            backend.write_text("stale backend")
            backend.chmod(0o755)
            built_backend = (
                root
                / "native"
                / "build-current"
                / "package"
                / "decky_ear_tuner_backend"
            )
            license_dir = root / "decky"
            license_dir.mkdir()
            (license_dir / "LICENSE").write_text("test license")
            fake_bin = root / "fake-bin"
            fake_bin.mkdir()
            commands = {
                "node": (
                    "#!/bin/sh\n"
                    'case "$*" in\n'
                    "  *version*) echo 0.1.0 ;;\n"
                    f'  *) echo "{license_dir}/package.json" ;;\n'
                    "esac\n"
                ),
                "pnpm": "#!/bin/sh\nexit 0\n",
                "cmake": (
                    "#!/bin/sh\n"
                    f'mkdir -p "{built_backend.parent}"\n'
                    f'printf "built backend" > "{built_backend}"\n'
                    f'chmod +x "{built_backend}"\n'
                ),
                "ctest": "#!/bin/sh\nexit 0\n",
            }
            for name, content in commands.items():
                command = fake_bin / name
                command.write_text(content)
                command.chmod(0o755)
            result = subprocess.run(
                ["bash", str(script)],
                env={**os.environ, "PATH": f"{fake_bin}:{os.environ['PATH']}"},
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            with tarfile.open(root / "release" / "ear-tuner-0.1.0.tar.gz") as archive:
                for member in archive.getmembers():
                    self.assertEqual((member.uid, member.gid), (0, 0), member.name)
                    self.assertIn(member.uname, ("", "root"))
                    self.assertIn(member.gname, ("", "root"))
                for name in ("./bin/service.sh", "./bin/decky_ear_tuner_backend"):
                    self.assertTrue(archive.getmember(name).mode & 0o111)
                self.assertEqual(
                    archive.extractfile("./bin/decky_ear_tuner_backend").read(),
                    b"built backend",
                )

    @unittest.skipUnless(shutil.which("node"), "Node.js is required for build staging")
    def test_staged_runtime_imports_without_source_and_excludes_development_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            script = root / "scripts" / "stage_runtime.mjs"
            script.parent.mkdir()
            shutil.copyfile(ROOT / "scripts" / "stage_runtime.mjs", script)
            source = root / "shared" / "ear-tuner" / "src" / "ear_tuner"
            shutil.copytree(SHARED / "src" / "ear_tuner", source)
            (source / "control.token").write_text("must not ship")
            old_destination = root / "ear_tuner"
            old_destination.mkdir()
            (old_destination / "personal-file").write_text("preserve")
            shutil.copyfile(ROOT / "main.py", root / "main.py")
            shutil.copyfile(ROOT / "service.sh", root / "service.sh")
            shutil.copyfile(ROOT / "backend_process.py", root / "backend_process.py")
            notices = root / "docs" / "THIRD_PARTY_NOTICES.md"
            notices.parent.mkdir()
            notices.write_text("test notices")
            for package in ("api", "ui"):
                license_file = root / "node_modules" / "@decky" / package / "LICENSE"
                license_file.parent.mkdir(parents=True)
                license_file.write_text("test license")
            backend = (
                root
                / "shared"
                / "ear-tuner"
                / "native"
                / "build"
                / "decky_ear_tuner_backend"
            )
            backend.parent.mkdir(parents=True)
            shutil.copyfile(
                SHARED / "native" / "build" / "decky_ear_tuner_backend", backend
            )
            destination = root / "py_modules" / "ear_tuner"

            completed = subprocess.run(
                ["node", str(script)], capture_output=True, text=True, check=False
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            self.assertEqual(
                {path.name for path in destination.iterdir()},
                {
                    "__init__.py",
                    "application_service.py",
                    "backend_client.py",
                    "control_credentials.py",
                    "desktop_server.py",
                    "service.py",
                    "settings.py",
                    ".ear-tuner-generated",
                },
            )
            for module in (
                "macos_desktop.py",
                "macos_service.py",
                "windows_desktop.py",
                "windows_service.py",
            ):
                self.assertFalse((destination / module).exists())
            self.assertEqual(
                (old_destination / "personal-file").read_text(), "preserve"
            )
            artifact = root / "artifact"
            artifact.mkdir()
            archive = root / "store.zip"
            with zipfile.ZipFile(archive, "w") as store_zip:
                store_zip.write(root / "main.py", "main.py")
                for directory in ("py_modules", "bin", "dist"):
                    for file in (root / directory).rglob("*"):
                        if file.is_file():
                            store_zip.write(file, file.relative_to(root))
            with zipfile.ZipFile(archive) as store_zip:
                store_zip.extractall(artifact)
            self.assertTrue((artifact / "bin" / "service.sh").is_file())
            self.assertTrue((artifact / "bin" / "backend_process.py").is_file())
            self.assertTrue((artifact / "bin" / "decky_ear_tuner_backend").is_file())
            self.assertFalse(os.access(artifact / "bin" / "service.sh", os.X_OK))
            self.assertFalse(
                os.access(artifact / "bin" / "decky_ear_tuner_backend", os.X_OK)
            )
            self.assertTrue((artifact / "dist" / "licenses" / "LGPL-2.1.txt").is_file())
            self.assertTrue((artifact / "dist" / "THIRD_PARTY_NOTICES.md").is_file())
            imported = subprocess.run(
                [
                    sys.executable,
                    "-I",
                    "-c",
                    "import sys; sys.path.insert(0, '.'); import main; "
                    "from ear_tuner.control_credentials import control_request",
                ],
                cwd=artifact,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(imported.returncode, 0, imported.stderr)

    @unittest.skipUnless(shutil.which("node"), "Node.js is required for build staging")
    def test_staging_refuses_unowned_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            script = root / "scripts" / "stage_runtime.mjs"
            script.parent.mkdir()
            shutil.copyfile(ROOT / "scripts" / "stage_runtime.mjs", script)
            shutil.copytree(
                SHARED / "src" / "ear_tuner",
                root / "shared" / "ear-tuner" / "src" / "ear_tuner",
            )
            backend = (
                root
                / "shared"
                / "ear-tuner"
                / "native"
                / "build"
                / "decky_ear_tuner_backend"
            )
            backend.parent.mkdir(parents=True)
            shutil.copyfile(
                SHARED / "native" / "build" / "decky_ear_tuner_backend", backend
            )
            destination = root / "py_modules" / "ear_tuner"
            destination.mkdir(parents=True)
            unowned = destination / "personal.py"
            unowned.write_text("preserve")
            completed = subprocess.run(
                ["node", str(script)], capture_output=True, text=True
            )
            self.assertNotEqual(completed.returncode, 0)
            self.assertIn("Refusing to overwrite unowned", completed.stderr)
            self.assertEqual(unowned.read_text(), "preserve")

    @unittest.skipUnless(shutil.which("node"), "Node.js is required for build staging")
    def test_staging_rejects_stale_native_backend(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            script = root / "scripts" / "stage_runtime.mjs"
            script.parent.mkdir()
            shutil.copyfile(ROOT / "scripts" / "stage_runtime.mjs", script)
            shutil.copytree(
                SHARED / "src" / "ear_tuner",
                root / "shared" / "ear-tuner" / "src" / "ear_tuner",
            )
            backend = (
                root
                / "shared"
                / "ear-tuner"
                / "native"
                / "build"
                / "decky_ear_tuner_backend"
            )
            backend.parent.mkdir(parents=True)
            backend.write_text("obsolete backend")
            completed = subprocess.run(
                ["node", str(script)], capture_output=True, text=True
            )
            self.assertNotEqual(completed.returncode, 0)
            self.assertIn("Native backend is stale", completed.stderr)
            self.assertFalse((root / "bin").exists())

    @unittest.skipUnless(shutil.which("node"), "Node.js is required for build staging")
    def test_staging_uses_the_explicitly_built_backend(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            script = root / "scripts" / "stage_runtime.mjs"
            script.parent.mkdir()
            shutil.copyfile(ROOT / "scripts" / "stage_runtime.mjs", script)
            shutil.copytree(
                SHARED / "src" / "ear_tuner",
                root / "shared" / "ear-tuner" / "src" / "ear_tuner",
            )
            backend = root / "fresh-backend"
            backend.write_bytes(
                (SHARED / "native/build/decky_ear_tuner_backend").read_bytes()
                + b"fresh-build"
            )
            for name in ("service.sh", "backend_process.py"):
                shutil.copyfile(ROOT / name, root / name)
            (root / "docs").mkdir()
            (root / "docs/THIRD_PARTY_NOTICES.md").write_text("notices")
            for package in ("api", "ui"):
                license_file = root / "node_modules" / "@decky" / package / "LICENSE"
                license_file.parent.mkdir(parents=True)
                license_file.write_text("test license")

            completed = subprocess.run(
                ["node", str(script)],
                env={**os.environ, "EAR_TUNER_BACKEND_BIN": str(backend)},
                capture_output=True,
                text=True,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            self.assertEqual(
                (root / "bin/decky_ear_tuner_backend").read_bytes(),
                backend.read_bytes(),
            )

    def test_packaging_requires_backend_target_even_when_a_stale_binary_exists(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            script = root / "scripts" / "package_decky.sh"
            script.parent.mkdir()
            shutil.copyfile(ROOT / "scripts" / "package_decky.sh", script)
            stale_binary = root / "native" / "build" / "decky_ear_tuner_backend"
            stale_binary.parent.mkdir(parents=True)
            stale_binary.write_text("stale executable", encoding="utf-8")
            stale_binary.chmod(0o755)
            bin_dir = root / "bin"
            bin_dir.mkdir()
            license_dir = root / "decky"
            license_dir.mkdir()
            (license_dir / "LICENSE").write_text("test license", encoding="utf-8")
            commands = {
                "node": (
                    "#!/bin/sh\n"
                    'case "$*" in\n'
                    "  *version*) echo 0.1.0 ;;\n"
                    f'  *) echo "{license_dir}/package.json" ;;\n'
                    "esac\n"
                ),
                "pnpm": "#!/bin/sh\nexit 0\n",
                "cmake": (
                    "#!/bin/sh\n"
                    'printf "%s\\n" "$*" >> "$COMMAND_LOG"\n'
                    'case "$*" in\n'
                    '  *"--target decky_ear_tuner_backend"*)\n'
                    '    echo "No rule to make target decky_ear_tuner_backend" >&2\n'
                    "    exit 2 ;;\n"
                    "esac\n"
                    "exit 0\n"
                ),
            }
            for name, content in commands.items():
                executable = bin_dir / name
                executable.write_text(content, encoding="utf-8")
                executable.chmod(0o755)
            command_log = root / "commands.log"
            completed = subprocess.run(
                ["bash", str(script)],
                env={
                    **os.environ,
                    "PATH": f"{bin_dir}:{os.environ['PATH']}",
                    "COMMAND_LOG": str(command_log),
                },
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(completed.returncode, 0)
            self.assertIn("No rule to make target", completed.stderr)
            commands_run = command_log.read_text()
            self.assertIn("native/build-current/package", commands_run)
            self.assertIn("--target decky_ear_tuner_backend", commands_run)
            self.assertFalse((root / "release").exists())


if __name__ == "__main__":
    unittest.main()
