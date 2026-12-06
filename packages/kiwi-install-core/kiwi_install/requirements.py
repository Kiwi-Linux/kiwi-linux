"""Kiwi Linux system requirements, shared by Kinstaller and kiwiinstall.

check() rates each item of a probe summary as "recommended" (meets the
recommended requirement), "minimum" (enough to install and run, but slower or
tighter than recommended) or "below" (under the minimum). Items without a
rating (network, graphics) are information only.
"""
GIB = 1024 ** 3

REQUIREMENTS = {
    "cpu_threads": {"minimum": 2, "recommended": 4},
    "memory": {"minimum": 2 * GIB, "recommended": 8 * GIB},
    "disk": {"minimum": 20 * GIB, "recommended": 64 * GIB},
}

LEVELS = ("below", "minimum", "recommended")


def _rate(value, req):
    if value >= req["recommended"]:
        return "recommended"
    return "minimum" if value >= req["minimum"] else "below"


def check(summary):
    """{"overall": level, "items": [{"id", "level", "value", ...}]} for a probe summary."""
    items = []
    cpu = summary.get("cpu") or {}
    threads = cpu.get("threads") or 0
    items.append({"id": "cpu", "level": _rate(threads, REQUIREMENTS["cpu_threads"]),
                  "value": threads, "model": cpu.get("model", ""),
                  **REQUIREMENTS["cpu_threads"]})
    mem = summary.get("memory") or 0
    items.append({"id": "memory", "level": _rate(mem, REQUIREMENTS["memory"]), "value": mem,
                  **REQUIREMENTS["memory"]})
    disks = [d for d in summary.get("disks") or [] if not d.get("live_medium")]
    best = max(disks, key=lambda d: d["size"], default=None)
    size = best["size"] if best else 0
    items.append({"id": "disk", "level": _rate(size, REQUIREMENTS["disk"]), "value": size,
                  "model": (best or {}).get("model", ""), **REQUIREMENTS["disk"]})
    # A spinning hard disk works, but an SSD makes the desktop much faster:
    # recommended when any disk big enough to install to is an SSD
    if best:
        ssd = any(d.get("ssd") and d["size"] >= REQUIREMENTS["disk"]["minimum"] for d in disks)
        items.append({"id": "ssd", "level": "recommended" if ssd else "minimum", "value": ssd})
    # BIOS PCs are supported; UEFI is recommended (systemd-boot, firmware updates)
    items.append({"id": "firmware", "level": "recommended" if summary.get("firmware") == "uefi" else "minimum",
                  "value": summary.get("firmware", "")})
    # Optional: a connection is good to have, its absence is not a problem
    net = bool(summary.get("network"))
    items.append({"id": "network", "level": "recommended" if net else None, "value": net})
    gpus = summary.get("gpus") or []
    nvidia = any(g.get("vendor") == "nvidia" for g in gpus)
    items.append({"id": "graphics", "level": None, "value": [g.get("vendor") for g in gpus],
                  "nvidia": nvidia, "nvidia_edition": bool(summary.get("nvidia_edition"))})
    rated = [i["level"] for i in items if i["level"]]
    overall = min(rated, key=LEVELS.index) if rated else "below"
    return {"overall": overall, "items": items}
