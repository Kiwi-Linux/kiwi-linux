"""Hardware and disk discovery for the installer front-ends."""
import glob
import json
import os
import re
import subprocess

from .config import firmware

MIB = 1024 * 1024
from .requirements import REQUIREMENTS

MIN_INSTALL_MIB = REQUIREMENTS["disk"]["minimum"] // 2**20   # smallest region we install into


def _out(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, check=False).stdout
    except FileNotFoundError:
        return ""


def live_medium_disk():
    """The disk the live system was booted from (never offered as a target)."""
    src = _out(["findmnt", "-no", "SOURCE", "/run/live/medium"]).strip()
    if not src:
        return None
    parent = _out(["lsblk", "-no", "PKNAME", src]).strip()
    return "/dev/" + parent if parent else src


def _children(dev):
    return dev.get("children") or []


def disks():
    """Installable disks with their partitions."""
    data = json.loads(_out([
        "lsblk", "-J", "-b", "-o",
        "NAME,PATH,SIZE,TYPE,MODEL,TRAN,RM,RO,ROTA,FSTYPE,FSVER,LABEL,PARTLABEL,PARTTYPE,PARTN,UUID,MOUNTPOINTS,PTTYPE",
    ]) or '{"blockdevices": []}')
    live = live_medium_disk()
    result = []
    for d in data["blockdevices"]:
        if d["type"] != "disk" or d.get("ro"):
            continue
        if re.match(r"^(loop|sr|zram|ram|fd)", d["name"]):
            continue
        parts = []
        for p in _children(d):
            if p["type"] != "part":
                continue
            parts.append({
                "path": p["path"], "number": p.get("partn"), "size": p["size"],
                "fstype": p.get("fstype"), "label": p.get("label") or p.get("partlabel"),
                "parttype": (p.get("parttype") or "").lower(),
                "mounted": any(m for m in (p.get("mountpoints") or []) if m),
                "esp": (p.get("parttype") or "").lower() in (
                    "c12a7328-f81f-11d2-ba4b-00a0c93ec93b", "0xef"),
            })
        result.append({
            "path": d["path"], "size": d["size"], "model": (d.get("model") or "").strip(),
            "transport": d.get("tran"), "removable": bool(d.get("rm")),
            "ssd": not d.get("rota"),
            "table": d.get("pttype"), "partitions": parts,
            "live_medium": live is not None and d["path"] == live,
            "free": free_regions(d["path"]) if d.get("pttype") else [],
        })
    return result


def free_regions(dev, min_mib=1024):
    """Unallocated regions of at least min_mib, as {start_mib, end_mib, size_mib}."""
    out = _out(["parted", "-m", "-s", dev, "unit", "MiB", "print", "free"])
    regions = []
    for line in out.splitlines():
        f = line.rstrip(";").split(":")
        if len(f) >= 5 and f[4] == "free":
            start = float(f[1].rstrip("MiB"))
            end = float(f[2].rstrip("MiB"))
            size = end - start
            if size >= min_mib:
                regions.append({"start_mib": round(start, 2), "end_mib": round(end, 2), "size_mib": round(size, 2)})
    return regions


def min_size_mib(part):
    """Smallest size a partition can be shrunk to (with headroom), or None."""
    fs = _out(["lsblk", "-no", "FSTYPE", part]).strip()
    if fs == "ntfs":
        out = _out(["ntfsresize", "--info", "--force", "--no-progress-bar", part])
        m = re.search(r"You might resize at (\d+) bytes", out)
        if m:
            return int(int(m.group(1)) / MIB) + 2048
    elif fs == "ext4":
        out = _out(["dumpe2fs", "-h", part])
        bc = re.search(r"Block count:\s+(\d+)", out)
        fb = re.search(r"Free blocks:\s+(\d+)", out)
        bs = re.search(r"Block size:\s+(\d+)", out)
        if bc and fb and bs:
            used = (int(bc.group(1)) - int(fb.group(1))) * int(bs.group(1))
            return int(used / MIB * 1.1) + 2048
    elif fs == "btrfs":
        mnt = "/run/kiwi-probe"
        os.makedirs(mnt, exist_ok=True)
        if subprocess.run(["mount", "-o", "ro", part, mnt], capture_output=True).returncode == 0:
            try:
                out = _out(["btrfs", "filesystem", "usage", "-b", mnt])
                m = re.search(r"Used:\s+(\d+)", out)
                if m:
                    return int(int(m.group(1)) / MIB * 1.2) + 2048
            finally:
                subprocess.run(["umount", mnt], capture_output=True)
    return None


def other_systems():
    """Operating systems found by os-prober: [{"device", "name"}]."""
    found = []
    for line in _out(["os-prober"]).splitlines():
        f = line.split(":")
        if len(f) >= 2:
            found.append({"device": f[0], "name": f[1] or f[0]})
    return found


def timezones():
    out = _out(["timedatectl", "list-timezones", "--no-pager"]).split()
    if out:
        return out
    zones = []
    with open("/usr/share/zoneinfo/tzdata.zi") as f:
        for line in f:
            if line.startswith(("Z ", "L ")):
                zones.append(line.split()[1] if line.startswith("Z ") else line.split()[2])
    return sorted(set(z for z in zones if "/" in z) | {"UTC"})


def locales():
    path = "/usr/share/i18n/SUPPORTED"
    if not os.path.exists(path):
        return ["en_US.UTF-8"]
    with open(path) as f:
        return sorted({l.split()[0] for l in f if "UTF-8" in l and l.strip()})


def keymaps():
    """[{layout, description, variants: [{name, description}]}] from xkb."""
    path = "/usr/share/X11/xkb/rules/evdev.lst"
    layouts, variants, section = {}, {}, None
    if os.path.exists(path):
        with open(path) as f:
            for line in f:
                if line.startswith("!"):
                    section = line[1:].strip()
                    continue
                parts = line.strip().split(None, 1)
                if len(parts) < 2:
                    continue
                if section == "layout":
                    layouts[parts[0]] = parts[1]
                elif section == "variant":
                    lay, desc = parts[1].split(":", 1)
                    variants.setdefault(lay, []).append({"name": parts[0], "description": desc.strip()})
    return [{"layout": k, "description": v, "variants": variants.get(k, [])} for k, v in sorted(layouts.items())]


def cpu():
    """{"model": "...", "threads": n}"""
    model = ""
    try:
        with open("/proc/cpuinfo") as f:
            for line in f:
                if line.startswith("model name"):
                    model = re.sub(r"\s+", " ", line.split(":", 1)[1]).strip()
                    break
    except OSError:
        pass
    return {"model": model, "threads": os.cpu_count() or 1}


GPU_VENDORS = {"0x10de": "nvidia", "0x1002": "amd", "0x8086": "intel"}


def gpus():
    """Display controllers (PCI class 03xx) as [{"vendor": "nvidia"|"amd"|"intel"|id, "device": id}]."""
    found = []
    base = "/sys/bus/pci/devices"
    for dev in sorted(os.listdir(base)) if os.path.isdir(base) else []:
        try:
            with open(os.path.join(base, dev, "class")) as f:
                if not f.read().startswith("0x03"):
                    continue
            with open(os.path.join(base, dev, "vendor")) as f:
                vendor = f.read().strip()
            with open(os.path.join(base, dev, "device")) as f:
                device = f.read().strip()
        except OSError:
            continue
        found.append({"vendor": GPU_VENDORS.get(vendor, vendor), "device": device})
    return found


def summary():
    import shutil
    from . import requirements
    mem = 0
    with open("/proc/meminfo") as f:
        for line in f:
            if line.startswith("MemTotal:"):
                mem = int(line.split()[1]) * 1024
    info = {
        "firmware": firmware({"firmware": "auto"}),
        "memory": mem,
        "disks": disks(),
        "network": bool(_out(["ip", "route", "show", "default"]).strip()),
        "installer_medium": os.path.isdir("/run/live/medium"),
        "has_os_prober": shutil.which("os-prober") is not None,
    }
    info["cpu"] = cpu()
    info["gpus"] = gpus()
    # The NVIDIA edition ships kiwi-nvidia (NVIDIA's driver repository)
    info["nvidia_edition"] = os.path.exists("/etc/apt/sources.list.d/kiwi-nvidia.sources")
    info["requirements"] = requirements.check(info)
    return info
