"""Start or restart the disk monitor: Postgres, the sampler, and the page.

    python app.py
    python app.py restart
    python app.py stop

With no arguments, a running app is restarted and a stopped app is started.
"""

from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

from sampler.config import load_config

ROOT = Path(__file__).resolve().parent
WEB = ROOT / "web"
RUN = ROOT / ".run"
PIDFILE = RUN / "pids.json"
VENV_PY = ROOT / ".venv" / "bin" / "python"
CONFIG = ROOT / "configs.yaml"
POSTGRES = "fru-postgres"


def _use_venv() -> None:
    if not VENV_PY.exists():
        return
    if Path(sys.executable).resolve() == VENV_PY.resolve():
        return
    os.execv(str(VENV_PY), [str(VENV_PY), str(Path(__file__).resolve()), *sys.argv[1:]])


def _raise_nofile() -> None:
    import resource

    soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
    ceiling = 8192 if hard == resource.RLIM_INFINITY else min(hard, 8192)
    if soft < ceiling:
        resource.setrlimit(resource.RLIMIT_NOFILE, (ceiling, hard))


def _command(pid: int) -> str:
    proc = subprocess.run(
        ["ps", "-p", str(pid), "-o", "command="],
        capture_output=True,
        text=True,
    )
    return (proc.stdout or "").strip()


def _cwd(pid: int) -> str:
    proc = subprocess.run(
        ["lsof", "-a", "-p", str(pid), "-d", "cwd", "-Fn"],
        capture_output=True,
        text=True,
    )
    for line in (proc.stdout or "").splitlines():
        if line.startswith("n"):
            return line[1:]
    return ""


def _listeners(port: int) -> list[int]:
    proc = subprocess.run(
        ["lsof", "-nP", f"-iTCP:{port}", "-sTCP:LISTEN", "-t"],
        capture_output=True,
        text=True,
    )
    pids = []
    for line in (proc.stdout or "").split():
        if line.isdigit():
            pids.append(int(line))
    return pids


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


def _descendants(pid: int) -> list[int]:
    proc = subprocess.run(["pgrep", "-P", str(pid)], capture_output=True, text=True)
    kids = []
    for line in (proc.stdout or "").split():
        if not line.isdigit():
            continue
        child = int(line)
        kids.extend(_descendants(child))
        kids.append(child)
    return kids


def _kill(pid: int) -> None:
    if pid <= 0 or not _alive(pid):
        return
    targets = _descendants(pid) + [pid]
    for target in targets:
        try:
            os.kill(target, signal.SIGTERM)
        except OSError:
            pass
    for _ in range(20):
        if not any(_alive(target) for target in targets):
            return
        time.sleep(0.1)
    for target in targets:
        try:
            os.kill(target, signal.SIGKILL)
        except OSError:
            pass


def web_command(port: int) -> list[str]:
    return ["npm", "run", "dev", "--", "-p", str(port)]


def listen_ports(configured: int, recorded: int | None) -> list[int]:
    """Ports whose listeners belong to this app.

    A pid file written before web_port existed has no recorded port. 3000
    was the hardcoded default, so the first restart still finds that listener.
    """
    ports = [configured]
    if recorded is None:
        if 3000 not in ports:
            ports.append(3000)
    elif recorded not in ports:
        ports.append(recorded)
    return ports


def _our_web_pids(ports: list[int]) -> list[int]:
    found = []
    for port in ports:
        for pid in _listeners(port):
            cwd = _cwd(pid)
            command = _command(pid)
            if cwd.startswith(str(WEB)) or f"{WEB}{os.sep}" in command or str(WEB) in command:
                found.append(pid)
            elif "next" in command and "space_monitor" in command:
                found.append(pid)
    return found


def _our_sampler_pids() -> list[int]:
    proc = subprocess.run(["ps", "-ax", "-o", "pid=,command="], capture_output=True, text=True)
    found = []
    for line in (proc.stdout or "").splitlines():
        parts = line.strip().split(None, 1)
        if len(parts) != 2 or not parts[0].isdigit():
            continue
        pid = int(parts[0])
        command = parts[1]
        if " -m sampler" not in command and not command.endswith(" -m sampler"):
            continue
        if _cwd(pid).startswith(str(ROOT)):
            found.append(pid)
    return found


def _read_pids() -> dict:
    if not PIDFILE.exists():
        return {}
    try:
        return json.loads(PIDFILE.read_text())
    except json.JSONDecodeError:
        return {}


def _configured_port() -> int:
    return load_config(CONFIG).web_port


def _ports_from_state(state: dict, configured: int) -> list[int]:
    recorded = state.get("web_port")
    recorded_port = int(recorded) if isinstance(recorded, int) else None
    return listen_ports(configured, recorded_port)


def stop() -> None:
    """Stop the sampler and the page this app started. Leave Postgres running."""
    state = _read_pids()
    ports = _ports_from_state(state, _configured_port())
    for key in ("web_pid", "sampler_pid"):
        pid = int(state.get(key) or 0)
        _kill(pid)
    for pid in _our_web_pids(ports) + _our_sampler_pids():
        _kill(pid)
    if PIDFILE.exists():
        PIDFILE.unlink()
    print("stopped sampler and page")


def _postgres_up() -> None:
    state = subprocess.run(
        ["docker", "inspect", "-f", "{{.State.Running}}", POSTGRES],
        capture_output=True,
        text=True,
    )
    if state.returncode != 0:
        raise SystemExit(f"docker container {POSTGRES} is not installed")
    if state.stdout.strip() != "true":
        print(f"starting {POSTGRES}")
        subprocess.run(["docker", "start", POSTGRES], check=True)
    import psycopg

    admin = "postgresql://postgres:postgres@127.0.0.1:15432/postgres"
    last_error = None
    for _ in range(30):
        try:
            with psycopg.connect(admin, connect_timeout=2) as conn:
                conn.execute("SELECT 1")
            print("postgres is accepting connections on port 15432")
            return
        except Exception as exc:
            last_error = exc
            time.sleep(1)
    raise SystemExit(f"postgres did not become ready: {last_error}")


def _spawn(name: str, args: list[str], cwd: Path, extra_env: dict | None = None) -> int:
    env = os.environ.copy()
    env.pop("npm_config_devdir", None)
    if extra_env:
        env.update(extra_env)
    log = open(RUN / f"{name}.log", "a")
    proc = subprocess.Popen(
        args,
        cwd=cwd,
        env=env,
        stdout=log,
        stderr=subprocess.STDOUT,
        start_new_session=True,
    )
    print(f"started {name} pid {proc.pid}")
    return proc.pid


def _start_children() -> None:
    _raise_nofile()
    RUN.mkdir(exist_ok=True)
    port = _configured_port()
    _postgres_up()
    python = str(VENV_PY if VENV_PY.exists() else Path(sys.executable))
    sampler_pid = _spawn(
        "sampler",
        [python, "-m", "sampler"],
        ROOT,
        {"PYTHONUNBUFFERED": "1"},
    )
    web_pid = _spawn(
        "web",
        web_command(port),
        WEB,
        {"WATCHPACK_POLLING": "true", "CHOKIDAR_USEPOLLING": "true", "PORT": str(port)},
    )
    PIDFILE.write_text(
        json.dumps({"sampler_pid": sampler_pid, "web_pid": web_pid, "web_port": port})
    )
    print(f"page: http://localhost:{port}")
    print(f"logs: {RUN / 'sampler.log'} and {RUN / 'web.log'}")


def start() -> None:
    ports = listen_ports(_configured_port(), None)
    if _our_web_pids(ports) or _our_sampler_pids():
        raise SystemExit("already running; use: python app.py restart")
    _start_children()


def restart() -> None:
    stop()
    _start_children()


def main() -> None:
    _use_venv()
    action = sys.argv[1] if len(sys.argv) > 1 else ""
    if action in ("", "restart"):
        if action == "" and not _our_web_pids(listen_ports(_configured_port(), None)) and not _our_sampler_pids() and not _read_pids():
            start()
        else:
            restart()
    elif action == "start":
        start()
    elif action == "stop":
        stop()
    else:
        raise SystemExit("usage: python app.py [start|restart|stop]")


if __name__ == "__main__":
    main()
