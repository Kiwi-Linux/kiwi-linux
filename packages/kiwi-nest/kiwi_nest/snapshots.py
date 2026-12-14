"""Reading and managing Snapper's snapshots of the system.

Members of the sudo group may do this without a password: the installer sets
ALLOW_GROUPS in /etc/snapper/configs/root. Restoring and settings need root and go
through nest-helper.
"""
import json
import os
import re
import subprocess

_C = dict(os.environ, LC_ALL="C")


class SnapperError(Exception):
    pass


def snapper(*args, timeout=600):
    try:
        r = subprocess.run(["snapper", "-c", "root", *args], capture_output=True, text=True, env=_C, timeout=timeout)
    except FileNotFoundError as e:
        raise SnapperError("Snapper is not installed") from e
    except subprocess.TimeoutExpired as e:
        raise SnapperError("Snapper did not answer") from e
    if r.returncode:
        raise SnapperError((r.stderr or r.stdout).strip() or f"snapper: exit code {r.returncode}")
    return r.stdout


def booted_snapshot(cmdline=None):
    """Number of the snapshot the computer was started from (GRUB's snapshot menu), or 0."""
    if cmdline is None:
        with open("/proc/cmdline") as f:
            cmdline = f.read()
    m = re.search(r"subvol=\"?/?@snapshots/(\d+)/snapshot", cmdline)
    return int(m.group(1)) if m else 0


def restart_pending():
    """True when a restored system is waiting for the restart."""
    r = subprocess.run(["findmnt", "-no", "FSROOT", "/"], capture_output=True, text=True)
    return r.stdout.strip() in ("/@nest-old", "/@nest-new")


def _origin(desc):
    """(kind, detail) from the description that Kiwi's tools give their snapshots."""
    d = (desc or "").strip()
    if d == "apt":
        return "software", ""
    if d == "timeline":
        return "schedule", ""
    if d == "boot":                        # snapper-boot.timer
        return "startup", ""
    for rx, kind in ((r"kiwi-kernel-update: before kernel (.+)", "kernel"),
                     (r"kiwi-branch: before switching to (.+)", "branch"),
                     (r"kiwi-nest: before restoring files from (\d+)", "files"),
                     (r"kiwi-nest: before restoring (\d+)", "restore"),
                     (r"before undoing update (.+)", "undo")):
        m = re.fullmatch(rx, d)
        if m:
            return kind, m.group(1)
    return "manual", d


def parse(data):
    """Rows for the list, newest first. A pre/post pair around an update is one row."""
    snaps = [s for s in data.get("root", []) if int(s.get("number", 0))]
    posts = {int(s["pre-number"]): s for s in snaps if s.get("type") == "post" and s.get("pre-number")}
    numbers = {int(s["number"]) for s in snaps}
    rows = []
    for s in snaps:
        n = int(s["number"])
        if s.get("type") == "post" and s.get("pre-number") and int(s["pre-number"]) in numbers:
            continue                       # shown together with its pre snapshot
        post = posts.get(n)
        kind, detail = _origin(s.get("description"))
        members = [n] + ([int(post["number"])] if post else [])
        rows.append({"number": n, "members": members, "date": (s.get("date") or "")[:16], "kind": kind,
                     "detail": detail, "protected": not (s.get("cleanup") or ""),
                     "cleanup": s.get("cleanup") or "", "userdata": s.get("userdata") or {},
                     "user": s.get("user") or ""})
    return sorted(rows, key=lambda r: -r["number"])


def list_all():
    try:
        return parse(json.loads(snapper("--jsonout", "list", "--disable-used-space", timeout=60)))
    except ValueError as e:
        raise SnapperError("could not read the list of snapshots") from e


def create(description):
    return int(snapper("create", "--type", "single", "--print-number", "--description",
                       description.strip() or "Snapshot").strip())


def rename(number, description):
    snapper("modify", "--description", description.strip() or "Snapshot", str(number))


def protect(row, on):
    """Protected snapshots have no cleanup algorithm, so Snapper never removes them.
    What they had before is remembered in the snapshot's user data."""
    for n in row["members"]:
        if on:
            snapper("modify", "--cleanup-algorithm", "", "--userdata", f"nest-cleanup={row['cleanup'] or 'number'}",
                    str(n))
        else:
            old = (row.get("userdata") or {}).get("nest-cleanup", "number")
            snapper("modify", "--cleanup-algorithm", old if old in ("number", "timeline") else "number", str(n))


def delete(numbers):
    snapper("delete", *(str(n) for n in numbers))


_STATUS = re.compile(r"^([-+ct.])\S* (/.*)$")


def changes(number):
    """[{path, change}] between the snapshot and now; change: added, removed or changed since."""
    res = []
    for line in snapper("status", f"{number}..0").splitlines():
        m = _STATUS.match(line)
        if m:
            res.append({"path": m.group(2),
                        "change": {"+": "added", "-": "removed"}.get(m.group(1), "changed")})
    return res


def config():
    data = json.loads(snapper("--jsonout", "get-config", timeout=60))
    return data.get("root", data) if isinstance(data, dict) else {}
