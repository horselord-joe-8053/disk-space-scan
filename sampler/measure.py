"""Measure watched paths and the internal APFS system volumes."""

import subprocess


def parse_apfs_capacity(text: str) -> dict[str, int]:
    """Bytes consumed by System and Preboot on the container that holds Data."""
    internal = None
    for chunk in text.split("+-- Container "):
        if "/System/Volumes/Data" in chunk:
            internal = chunk
            break
    if internal is None:
        return {}
    found: dict[str, int] = {}
    role = None
    for line in internal.splitlines():
        if "APFS Volume Disk (Role):" in line:
            if "(System)" in line:
                role = "apfs:system"
            elif "(Preboot)" in line:
                role = "apfs:preboot"
            else:
                role = None
        elif role and "Capacity Consumed:" in line:
            token = line.split("Capacity Consumed:", 1)[1].strip().split()[0]
            found[role] = int(token)
            role = None
    return found


def du_bytes(path: str) -> int | None:
    """Allocated bytes via du -sk -x. None when du cannot read the path."""
    proc = subprocess.run(
        ["du", "-sk", "-x", path],
        capture_output=True,
        text=True,
    )
    line = (proc.stdout or "").strip().splitlines()
    if proc.returncode != 0 or not line:
        return None
    return int(line[-1].split()[0]) * 1024


def diskutil_text() -> str:
    proc = subprocess.run(["diskutil", "apfs", "list"], capture_output=True, text=True)
    return proc.stdout or ""
