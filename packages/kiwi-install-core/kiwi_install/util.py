"""Command running and progress reporting shared by all installer steps."""
import json
import os
import shlex
import subprocess
import sys
import time


class InstallError(Exception):
    """A step failed; the message is shown to the user."""


class Reporter:
    """Progress output.

    json mode prints one JSON object per line on stdout (for Kinstaller):
      {"type": "step", "id": "copy", "title": "Copying the system", "progress": 0.12}
      {"type": "progress", "progress": 0.34}
      {"type": "log", "message": "..."}
      {"type": "error", "message": "..."}
      {"type": "done"}
    text mode prints readable lines (for kiwiinstall and the terminal).
    Everything is also appended to the log file.
    """

    def __init__(self, json_mode=False, log_path="/var/log/kiwi-install.log"):
        self.json = json_mode
        self.progress_value = 0.0
        self.log_file = None
        try:
            os.makedirs(os.path.dirname(log_path), exist_ok=True)
            self.log_file = open(log_path, "a", buffering=1)
        except OSError:
            pass

    def _emit(self, obj, text=None):
        if self.log_file:
            self.log_file.write(time.strftime("%H:%M:%S ") + json.dumps(obj) + "\n")
        if self.json:
            sys.stdout.write(json.dumps(obj) + "\n")
            sys.stdout.flush()
        elif text is not None:
            print(text, flush=True)

    def step(self, step_id, title, progress):
        self.progress_value = progress
        self._emit({"type": "step", "id": step_id, "title": title, "progress": round(progress, 4)},
                   f"\n==> {title}")

    def progress(self, value):
        value = max(self.progress_value, min(1.0, value))
        if value - self.progress_value >= 0.002 or value >= 1.0:
            self.progress_value = value
            self._emit({"type": "progress", "progress": round(value, 4)}, None)

    def log(self, message):
        self._emit({"type": "log", "message": message}, f"    {message}")

    def error(self, message):
        self._emit({"type": "error", "message": message}, f"error: {message}")

    def done(self):
        self._emit({"type": "done"}, "\nInstallation finished.")


REPORTER = Reporter()


def set_reporter(rep):
    global REPORTER
    REPORTER = rep


def run(cmd, check=True, capture=False, input=None, chroot=None, env=None, quiet=False):
    """Run a command (list). With chroot=path it runs inside that root.

    Returns CompletedProcess; raises InstallError on failure when check=True.
    """
    if chroot:
        cmd = ["chroot", chroot] + list(cmd)
    if not quiet:
        REPORTER.log("$ " + " ".join(shlex.quote(str(c)) for c in cmd))
    full_env = dict(os.environ, LC_ALL="C.UTF-8", DEBIAN_FRONTEND="noninteractive")
    if str(cmd[0]) in ("cryptsetup", "dmsetup") and not udev_running():
        # device-mapper would wait forever for udev to confirm new devices
        full_env["DM_DISABLE_UDEV"] = "1"
    if env:
        full_env.update(env)
    try:
        proc = subprocess.run([str(c) for c in cmd], input=input, text=True, env=full_env,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except FileNotFoundError:
        proc = subprocess.CompletedProcess(cmd, 127, "", f"{cmd[0]}: command not found")
    if REPORTER.log_file:
        if proc.stdout:
            REPORTER.log_file.write(proc.stdout[-4000:])
        if proc.stderr:
            REPORTER.log_file.write(proc.stderr[-4000:])
    if check and proc.returncode != 0:
        tail = (proc.stderr or proc.stdout or "").strip().splitlines()[-5:]
        raise InstallError(f"command failed ({proc.returncode}): {' '.join(map(str, cmd))}\n" + "\n".join(tail))
    return proc


def udev_running():
    """Is a udev daemon running in our PID namespace?"""
    for pid in os.listdir("/proc"):
        if pid.isdigit():
            try:
                with open(f"/proc/{pid}/comm") as f:
                    if f.read().strip() in ("systemd-udevd", "udevd"):
                        return True
            except OSError:
                pass
    return False


def output(cmd, **kw):
    return run(cmd, capture=True, quiet=kw.pop("quiet", True), **kw).stdout


def write_file(path, content, mode=0o644):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(content)
    os.chmod(path, mode)


def settle():
    run(["udevadm", "settle"], check=False, quiet=True)
    time.sleep(0.5)
