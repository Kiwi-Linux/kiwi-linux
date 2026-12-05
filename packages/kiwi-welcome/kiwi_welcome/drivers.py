"""Find hardware that benefits from extra Debian packages (drivers, firmware, microcode)."""
from .i18n import _
import re
import shlex
import os
import subprocess

# DKMS drivers are compiled against the running kernel's headers
HEADERS = "linux-headers-cachyos-bore" if "cachyos" in os.uname().release else "linux-headers-amd64"
# DKMS needs libelf to link modules; older Kiwi kernel headers did not depend on it
DKMS_EXTRA = ["libelf1t64"] if "cachyos" in os.uname().release else []


def pci_devices():
    """[{"class": "0300", "vendor": "10de", "device": "2484", "name": "..."}] from lspci."""
    try:
        out = subprocess.run(["lspci", "-nnmm"], capture_output=True, text=True).stdout
    except FileNotFoundError:
        return []
    devs = []
    for line in out.splitlines():
        try:
            f = shlex.split(line)
        except ValueError:
            continue
        if len(f) < 4:
            continue
        ids = [re.search(r"\[([0-9a-f]{4})\]$", x) for x in f[1:4]]
        if not all(ids):
            continue
        vendor_name = re.sub(r"\s*\[[0-9a-f]{4}\]$", "", f[2])
        dev_name = re.sub(r"\s*\[[0-9a-f]{4}\]$", "", f[3])
        devs.append({"class": ids[0].group(1), "vendor": ids[1].group(1), "device": ids[2].group(1),
                     "name": f"{vendor_name} {dev_name}".strip()})
    return devs


def cpu_vendor():
    try:
        with open("/proc/cpuinfo") as f:
            for line in f:
                if line.startswith("vendor_id"):
                    return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return ""


def installed(packages):
    out = subprocess.run(["dpkg-query", "-W", "-f=${db:Status-Abbrev} ${Package}\n", *packages],
                         capture_output=True, text=True).stdout
    return {line.split()[1] for line in out.splitlines() if line.startswith("ii")}


def detect():
    """Suggested driver sets: [{"id", "title", "detail", "packages", "recommended", "installed"}]."""
    devs = pci_devices()
    gpus = [d for d in devs if d["class"].startswith("03")]
    items = []

    for g in gpus:
        if g["vendor"] == "10de" and not any(i["id"] == "nvidia" for i in items):
            items.append({
                "id": "nvidia", "title": _("NVIDIA graphics driver"),
                "detail": _("For {device}. NVIDIA's own driver from Debian, built for your kernel. "
                            "Needed for good 3D performance, CUDA and most games.").format(device=g["name"]),
                "packages": [HEADERS, *DKMS_EXTRA, "nvidia-driver", "firmware-misc-nonfree", "nvidia-vulkan-icd"],
                "recommended": True})
        elif g["vendor"] == "1002" and not any(i["id"] == "amd" for i in items):
            items.append({
                "id": "amd", "title": _("AMD graphics extras"),
                "detail": _("For {device}. Firmware, Vulkan and hardware video decoding.").format(device=g["name"]),
                "packages": ["firmware-amd-graphics", "mesa-vulkan-drivers", "mesa-va-drivers"],
                "recommended": True})
        elif g["vendor"] == "8086" and not any(i["id"] == "intel" for i in items):
            items.append({
                "id": "intel", "title": _("Intel graphics extras"),
                "detail": _("For {device}. Vulkan and hardware video decoding.").format(device=g["name"]),
                "packages": ["mesa-vulkan-drivers", "intel-media-va-driver-non-free"],
                "recommended": True})

    for d in devs:
        if d["vendor"] == "14e4" and d["class"] == "0280":
            items.append({
                "id": "broadcom", "title": _("Broadcom Wi-Fi driver"),
                "detail": _("For {device}. Only needed if Wi-Fi does not work yet.").format(device=d["name"]),
                "packages": [HEADERS, *DKMS_EXTRA, "broadcom-sta-dkms"], "recommended": False})
            break

    vendor = cpu_vendor()
    if vendor == "GenuineIntel":
        items.append({"id": "microcode", "title": _("Intel processor updates"),
                      "detail": _("Microcode with fixes for stability and security problems in the CPU."),
                      "packages": ["intel-microcode"], "recommended": True})
    elif vendor == "AuthenticAMD":
        items.append({"id": "microcode", "title": _("AMD processor updates"),
                      "detail": _("Microcode with fixes for stability and security problems in the CPU."),
                      "packages": ["amd64-microcode"], "recommended": True})

    items.append({"id": "printers", "title": _("Printer and scanner support"),
                  "detail": _("Drivers for most printers and scanners, and the printer settings page."),
                  "packages": ["cups", "printer-driver-all", "print-manager", "sane-utils", "skanlite"],
                  "recommended": False})
    items.append({"id": "gaming", "title": _("Gaming tools"),
                  "detail": _("GameMode (lets games ask for full CPU speed) and MangoHud (FPS overlay)."),
                  "packages": ["gamemode", "mangohud"], "recommended": False})

    have = installed([p for i in items for p in i["packages"]])
    for i in items:
        i["installed"] = all(p in have for p in i["packages"])
    return items
