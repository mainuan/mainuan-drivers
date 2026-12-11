"""Hardware detection and package status. Everything here only reads the system."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Dict, List, Optional

DPKG_STATUS = os.environ.get("MAINUAN_DPKG_STATUS", "/var/lib/dpkg/status")


def run(cmd: List[str], timeout: float = 8.0) -> str:
    if shutil.which(cmd[0]) is None:
        return ""
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return out.stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def installed_names() -> set:
    """Names of the installed packages, read straight from the package database."""
    names = set()
    try:
        with open(DPKG_STATUS, encoding="utf-8", errors="replace") as handle:
            name = None
            for line in handle:
                if line.startswith("Package: "):
                    name = line[9:].strip()
                elif line.startswith("Status: ") and name:
                    if line.strip().endswith("install ok installed"):
                        names.add(name)
                    name = None
    except OSError:
        pass
    return names


def status_of(packages: List[str], installed: set) -> str:
    have = [p for p in packages if p in installed]
    if not packages:
        return ""
    if len(have) == len(packages):
        return "installed"
    return "partial" if have else "missing"


def installed_matching(installed: set, prefixes) -> List[str]:
    return sorted(p for p in installed if any(p.lower().startswith(x) for x in prefixes))


# ---------------------------------------------------------------- graphics

TURING_MARKERS = ("rtx", "gtx 16", "gtx16", "mx450", "mx 450", "mx550", "mx 550", "mx570", "mx 570", "t400",
                  "t500", "t550", "t600", "t1000", "t1200", "t2000", "tesla t4")


def has_word(haystack: str, needle: str) -> bool:
    return re.search(r"(?<![0-9a-z])" + re.escape(needle) + r"(?![0-9a-z])", haystack) is not None


def is_turing_or_newer(model: str) -> bool:
    m = model.lower()
    if "gtx 16" in m or "gtx16" in m:
        return True
    return any(has_word(m, k) for k in TURING_MARKERS)


def recommend_nvidia(model: str) -> str:
    m = model.lower()
    if is_turing_or_newer(m):
        return "nvidia-driver-620"
    lists = (
        ("nvidia-driver-580", ("gtx 10", "gtx10", "gt 1030", "mx350", "mx 350", "mx330", "mx 330", "mx250", "mx 250",
                               "mx150", "mx 150", "gtx 9", "gtx 8", "920m", "930m", "940m", "920mx", "930mx",
                               "940mx", "910m", "820m", "840m", "960m", "970m", "980m")),
        ("nvidia-tesla-470-driver", ("gtx 7", "gtx 6", "gt 710", "gt 720", "gt 730", "gt 740", "mx230", "mx 230",
                                     "mx130", "mx 130", "mx110", "mx 110", "650m", "750m")),
        ("nvidia-legacy-390xx-driver", ("gtx 580", "gtx 570", "gtx 560", "gtx 550", "gtx 480", "gtx 470",
                                        "gtx 460", "gtx 450", "gtx 555", "gtx 520", "gtx 510", "gt 640", "gt 630",
                                        "gt 620", "gt 610", "gt 545", "gt 530", "gt 520", "gt 440", "gt 430",
                                        "gts 450")),
        ("nouveau", ("geforce 8", "geforce 9", "geforce 2", "geforce 3", "8400", "8600", "8800", "9400", "9500",
                     "9600", "9800", "gts ", "320m", "330m", "quadro fx", "quadro nvs", "nforce")),
        ("nvidia-driver", ("quadro", "tesla", "a100", "a40", "a30", "a10", "rtx a")),
    )
    for result, markers in lists:
        if any(k in m for k in markers):
            return result
    return "nouveau"


def _bracketed(line: str) -> Optional[str]:
    start = line.rfind("[")
    end = line.find("]", start) if start >= 0 else -1
    return line[start + 1:end].strip() if start >= 0 and end > start else None


def _fallback_model(line: str, patterns) -> Optional[str]:
    lower = line.lower()
    for p in patterns:
        pos = lower.find(p)
        if pos >= 0:
            rest = line[pos:]
            cand = rest.split("(")[0].strip()
            for v in ("intel ", "amd ", "nvidia "):
                if cand.lower().startswith(v):
                    cand = cand[len(v):].strip()
            if cand:
                return cand
    return None


def nvidia_installed_major() -> Optional[str]:
    out = run(["nvidia-smi", "--query-gpu=driver_version", "--format=csv,noheader"]).strip()
    if out:
        major = out.split(".")[0]
        if major.isdigit():
            return major
    for name in installed_names():
        m = re.fullmatch(r"nvidia-driver-(\d+)", name)
        if m:
            return m.group(1)
    return None


AMD_PKGS = ["firmware-amd-graphics", "libgl1-mesa-dri", "libglx-mesa0", "mesa-vulkan-drivers",
            "xserver-xorg-video-all"]
INTEL_PKGS = ["intel-media-va-driver", "mesa-vulkan-drivers"]


def detect_gpus(lspci: str, installed: set) -> List[dict]:
    gpus = []
    nv_major = None
    nv_checked = False
    for line in lspci.splitlines():
        low = line.lower()
        if not any(k in low for k in ("vga", "3d", "display")):
            continue
        if any(k in low for k in ("vmware svga", "virtualbox graphics", "vbox graphics", "qxl paravirtual",
                                  "bochs vbe", "virtio", "red hat")):
            if "vmware" in low:
                model = "VMware SVGA II"
            elif "virtualbox" in low or "vbox" in low:
                model = "VirtualBox VGA"
            elif "virtio" in low:
                model = "VirtIO GPU"
            else:
                model = "QXL (QEMU/KVM)"
            gpus.append({"vendor": "Virtual", "model": model, "type": "virtual", "recommended": "",
                         "status": "installed"})
        elif has_word(low, "nvidia"):
            model = _bracketed(line) or _fallback_model(line, ["geforce rtx", "geforce gtx", "geforce", "nvidia"]) \
                or "NVIDIA"
            rec = recommend_nvidia(model)
            if not nv_checked:
                nv_major, nv_checked = nvidia_installed_major(), True
            if rec == "nouveau":
                st = "installed" if "xserver-xorg-video-nouveau" in installed else "missing"
            elif rec.startswith("nvidia-driver-"):
                ver = rec.rsplit("-", 1)[1]
                st = "installed" if nv_major == ver else ("different" if nv_major else "missing")
            elif rec in installed:
                st = "installed"
            else:
                st = "different" if nv_major else "missing"
            gpus.append({"vendor": "NVIDIA", "model": model, "type": "dedicated", "recommended": rec, "status": st})
        elif has_word(low, "amd") or has_word(low, "ati") or has_word(low, "radeon"):
            model = _bracketed(line) or _fallback_model(line, ["radeon rx", "radeon r", "radeon", "amd"]) \
                or "AMD"
            gpus.append({"vendor": "AMD", "model": model, "type": "both", "recommended": " ".join(AMD_PKGS),
                         "status": status_of(AMD_PKGS, installed)})
        elif has_word(low, "intel"):
            model = _bracketed(line) or _fallback_model(
                line, ["uhd graphics", "hd graphics", "iris xe", "iris", "intel"]) or "Intel"
            gpus.append({"vendor": "Intel", "model": model, "type": "integrated",
                         "recommended": " ".join(INTEL_PKGS), "status": status_of(INTEL_PKGS, installed)})
    return gpus


# ---------------------------------------------------------------- other devices

def _short(line: str, n: int = 60) -> str:
    return line.rsplit(":", 1)[-1].strip()[:n]


def wifi_vendor(low: str):
    if "intel" in low:
        return "Intel", "firmware-iwlwifi"
    if "realtek" in low:
        return "Realtek", "firmware-realtek"
    if "broadcom" in low or "bcm" in low:
        return "Broadcom", "firmware-b43-installer"
    if "atheros" in low or "qualcomm" in low:
        return "Atheros/Qualcomm", "firmware-atheros"
    if "ralink" in low or "mediatek" in low:
        return "Ralink/MediaTek", "firmware-mediatek"
    if "marvell" in low:
        return "Marvell", "firmware-libertas"
    return "", ""


def detect_wifi(lspci: str, lsusb: str, installed: set) -> List[dict]:
    seen, found = set(), []
    for line in (lspci + "\n" + lsusb).splitlines():
        low = line.lower()
        if not any(k in low for k in ("wireless", "wifi", "802.11", "wlan", "wi-fi")):
            continue
        vendor, pkg = wifi_vendor(low)
        vendor = vendor or "Unknown"
        if vendor in seen:
            continue
        seen.add(vendor)
        found.append({"model": _short(line), "vendor": vendor, "package": pkg,
                      "status": "missing" if pkg and pkg not in installed else "installed"})
    return found


def _simple(model: str, required: List[str], installed: set) -> dict:
    missing = [p for p in required if p not in installed]
    st = "installed" if not missing else ("missing" if len(missing) == len(required) else "partial")
    return {"model": model, "status": st, "missing": missing, "required": required}


def detect_audio(lspci: str, installed: set) -> List[dict]:
    out = []
    has_alsa = "alsa-utils" in installed
    has_srv = bool({"pulseaudio", "pipewire-pulse", "pipewire"} & installed)
    for line in lspci.splitlines():
        low = line.lower()
        if any(k in low for k in ("audio", "sound", "ac97")):
            if has_alsa and has_srv:
                st, miss = "installed", []
            elif has_alsa:
                st, miss = "partial", ["pulseaudio"]
            else:
                st, miss = "missing", ["alsa-utils", "pulseaudio"]
            out.append({"model": _short(line), "status": st, "missing": miss, "required": ["alsa-utils", "pulseaudio"]})
    return out


def detect_bluetooth(lsusb: str, lspci: str, installed: set) -> Optional[dict]:
    line = next((l for l in lsusb.splitlines() if "bluetooth" in l.lower()), None) or \
        next((l for l in lspci.splitlines() if "bluetooth" in l.lower()), None)
    if not line:
        return None
    return _simple(_short(line, 50) or "Bluetooth", ["bluetooth", "bluez"], installed)


def usb_printers() -> List[dict]:
    root = Path("/sys/bus/usb/devices")
    found = []

    def rd(p: Path) -> str:
        try:
            return p.read_text().strip()
        except OSError:
            return ""

    if not root.is_dir():
        return found
    for entry in root.iterdir():
        if ":" not in entry.name or rd(entry / "bInterfaceClass") != "07":
            continue
        dev = root / entry.name.split(":")[0]
        vendor, model = rd(dev / "manufacturer"), rd(dev / "product")
        if vendor or model:
            item = {"vendor": vendor, "model": model, "brand": brand_of(f"{vendor} {model}")}
            if item not in found:
                found.append(item)
    return found


def brand_of(text: str) -> str:
    words = set(re.split(r"[^a-z0-9]+", text.lower()))
    table = (("hp", {"hp", "hewlett", "packard"}), ("brother", {"brother"}), ("epson", {"epson", "seiko"}),
             ("canon", {"canon"}), ("xerox", {"xerox"}), ("ricoh", {"ricoh", "lanier", "savin"}),
             ("kyocera", {"kyocera"}), ("lexmark", {"lexmark"}), ("oki", {"oki", "okidata"}),
             ("konicaminolta", {"konica", "minolta"}), ("samsung", {"samsung"}), ("pantum", {"pantum"}))
    for brand, names in table:
        if words & names:
            return brand
    return ""


def detect_printer_summary(lsusb: str, installed: set) -> Optional[dict]:
    line = next((l for l in lsusb.splitlines() if "printer" in l.lower()), None)
    if not line:
        return None
    return _simple(_short(line, 50) or "USB printer", ["cups", "printer-driver-all"], installed)


def vboxadd_enabled() -> bool:
    if not shutil.which("systemctl"):
        return False
    for unit in ("vboxadd", "virtualbox-guest-utils"):
        if subprocess.run(["systemctl", "is-enabled", unit], capture_output=True).returncode == 0:
            return True
    return False


def detect_vm(installed: set) -> dict:
    raw = run(["systemd-detect-virt"]).strip().lower()
    if raw in ("", "none"):
        raw = ""
        for f in ("/sys/class/dmi/id/sys_vendor", "/sys/class/dmi/id/product_name"):
            try:
                c = Path(f).read_text().lower()
            except OSError:
                continue
            if "vmware" in c:
                raw = "vmware"
            elif "virtualbox" in c:
                raw = "oracle"
            elif "qemu" in c or "kvm" in c:
                raw = "kvm"
            if raw:
                break
    if not raw:
        return {"isVm": False, "type": "", "status": "installed", "missing": []}
    if "oracle" in raw or "virtualbox" in raw:
        ok = vboxadd_enabled()
        return {"isVm": True, "type": "VirtualBox", "status": "installed" if ok else "missing",
                "missing": [] if ok else ["VirtualBox Guest Additions"], "vbox": True}
    required, display = [], raw.capitalize()
    if "vmware" in raw:
        display, required = "VMware", ["open-vm-tools", "open-vm-tools-desktop"]
    elif "kvm" in raw or "qemu" in raw:
        display, required = "QEMU/KVM", ["qemu-guest-agent", "spice-vdagent"]
    elif "microsoft" in raw:
        display, required = "Hyper-V", ["hyperv-daemons"]
    if not required:
        return {"isVm": True, "type": display, "status": "installed", "missing": []}
    miss = [p for p in required if p not in installed]
    st = "installed" if not miss else ("missing" if len(miss) == len(required) else "partial")
    return {"isVm": True, "type": display, "status": st, "missing": miss, "required": required}


def dmi(name: str) -> str:
    try:
        return Path(f"/sys/class/dmi/id/{name}").read_text().strip()
    except OSError:
        return ""


def detect_mac(installed: set) -> dict:
    if not dmi("sys_vendor").lower().startswith("apple"):
        return {"isMac": False, "items": []}
    model = dmi("product_name")
    items = []
    if model.startswith("MacBook"):
        for ident, pkg in (("mbpfan", "mbpfan"), ("tlp", "tlp")):
            items.append({"id": ident, "installed": pkg in installed})
    cam = False
    try:
        for d in Path("/sys/bus/pci/devices").iterdir():
            if (d / "vendor").read_text().strip().lower() == "0x14e4" and \
                    (d / "device").read_text().strip().lower() == "0x1570":
                cam = True
    except OSError:
        pass
    if cam:
        items.append({"id": "facetimehd", "installed": "facetimehd-dkms" in installed or
                      Path("/sys/module/facetimehd").exists()})
    return {"isMac": True, "model": model, "items": items}


def detect_cpu() -> dict:
    try:
        text = Path("/proc/cpuinfo").read_text()
    except OSError:
        return {"model": "?", "cores": 0, "threads": 0}
    model = next((l.split(":", 1)[1].strip() for l in text.splitlines() if l.startswith("model name")), "?")
    threads = sum(1 for l in text.splitlines() if l.startswith("processor"))
    cores = {l.split(":", 1)[1].strip() for l in text.splitlines() if l.startswith("core id")}
    return {"model": model, "cores": len(cores) or threads, "threads": threads}


def detect_memory() -> dict:
    try:
        text = Path("/proc/meminfo").read_text()
    except OSError:
        return {"total": "0 GB", "available": "0 GB"}

    def gb(key):
        for l in text.splitlines():
            if l.startswith(key):
                return int(l.split()[1]) // 1024 // 1024
        return 0

    return {"total": f"{gb('MemTotal:')} GB", "available": f"{gb('MemAvailable:')} GB"}


def detect_storage() -> List[dict]:
    out = []
    for line in run(["lsblk", "-d", "-o", "NAME,SIZE,TYPE"]).splitlines()[1:]:
        p = line.split()
        if len(p) >= 3 and p[2] == "disk":
            out.append({"name": p[0], "size": p[1]})
    return out


def detect_network() -> List[dict]:
    out = []
    root = Path("/sys/class/net")
    if not root.is_dir():
        return out
    for e in sorted(root.iterdir()):
        if e.name == "lo":
            continue
        kind = "Wi-Fi" if e.name.startswith("wl") else ("Ethernet" if e.name.startswith(("en", "eth")) else "-")
        try:
            up = (e / "operstate").read_text().strip() == "up"
        except OSError:
            up = False
        out.append({"name": e.name, "type": kind, "up": up})
    return out


def detect_hybrid(gpus: List[dict]) -> dict:
    nv = next((g for g in gpus if g["vendor"] == "NVIDIA"), None)

    def discrete_amd(model: str) -> bool:
        return any(k in model.lower() for k in ("rx ", "vega", "vii", "radeon pro"))

    igpu = next((g for g in gpus if g["vendor"] == "Intel" or (g["vendor"] == "AMD" and not discrete_amd(g["model"]))),
                None)
    if nv and igpu:
        return {"isHybrid": True, "integrated": f"{igpu['vendor']} {igpu['model']}",
                "integratedVendor": igpu["vendor"], "dedicated": f"{nv['vendor']} {nv['model']}"}
    return {"isHybrid": False}


def detect_unnecessary(gpus, wifi, vm, installed) -> List[dict]:
    out = []
    vendors = {g["vendor"] for g in gpus}
    if "NVIDIA" not in vendors:
        pk = installed_matching(installed, ("nvidia", "libnvidia", "cuda"))
        if pk:
            out.append({"name": "NVIDIA / CUDA", "count": len(pk), "packages": pk, "action": "nvidia"})
    if "AMD" not in vendors:
        pk = [p for p in ("xserver-xorg-video-amdgpu", "xserver-xorg-video-ati", "xserver-xorg-video-radeon",
                          "radeontop") if p in installed] + installed_matching(installed, ("rocm",))
        if pk:
            out.append({"name": "AMD / ROCm", "count": len(pk), "packages": pk, "action": "apt"})
    if not (vm.get("isVm") and vm.get("type") == "VMware"):
        pk = [p for p in ("open-vm-tools", "open-vm-tools-desktop") if p in installed]
        if pk:
            out.append({"name": "VMware", "count": len(pk), "packages": pk, "action": "apt"})
    if not (vm.get("isVm") and vm.get("type") == "QEMU/KVM"):
        pk = [p for p in ("qemu-guest-agent", "spice-vdagent") if p in installed]
        if pk:
            out.append({"name": "QEMU/KVM", "count": len(pk), "packages": pk, "action": "apt"})
    if not vm.get("vbox") and vboxadd_enabled():
        out.append({"name": "VirtualBox Guest Additions", "count": 1, "packages": [], "action": "vbox"})
    return out


def scan() -> dict:
    installed = installed_names()
    lspci, lsusb = run(["lspci"]), run(["lsusb"])
    gpus = detect_gpus(lspci, installed)
    wifi = detect_wifi(lspci, lsusb, installed)
    vm = detect_vm(installed)
    return {
        "cpu": detect_cpu(), "memory": detect_memory(), "storage": detect_storage(), "network": detect_network(),
        "gpus": gpus, "hybrid": detect_hybrid(gpus), "wifi": wifi, "audio": detect_audio(lspci, installed),
        "bluetooth": detect_bluetooth(lsusb, lspci, installed), "printers": detect_printer_summary(lsusb, installed),
        "vm": vm, "mac": detect_mac(installed), "unnecessary": detect_unnecessary(gpus, wifi, vm, installed),
    }


# ---------------------------------------------------------------- wi-fi repair

def detect_wifi_driver() -> dict:
    net = Path("/sys/class/net")
    if net.is_dir():
        for e in net.iterdir():
            if (e / "wireless").exists():
                link = e / "device" / "driver"
                if link.exists():
                    return {"iface": e.name, "driver": os.path.basename(os.path.realpath(link))}
    in_wifi = False
    for line in run(["lspci", "-k"]).splitlines():
        low = line.lower()
        if any(k in low for k in ("network controller", "wireless", "wifi", "wi-fi")):
            in_wifi = True
        elif line and not line.startswith((" ", "\t")):
            in_wifi = False
        if in_wifi:
            for key in ("kernel modules:", "kernel driver in use:"):
                if key in low:
                    drv = low.split(key, 1)[1].split(",")[0].strip()
                    if drv:
                        return {"iface": "", "driver": drv}
    return {"iface": "", "driver": ""}


def nvidia_update_check() -> dict:
    """Compares the installed NVIDIA driver with the newest one published for its branch."""
    import urllib.request
    out = run(["nvidia-smi", "--query-gpu=driver_version", "--format=csv,noheader"]).strip()
    if not out:
        return {"installed": "", "latest": "", "update": False}
    major = out.split(".")[0]
    repo = "debian12" if major == "580" else "debian13"
    url = f"https://developer.download.nvidia.com/compute/cuda/repos/{repo}/x86_64/Packages"
    try:
        with urllib.request.urlopen(url, timeout=20) as resp:
            body = resp.read(16 * 1024 * 1024).decode("utf-8", "replace")
    except Exception:
        return {"error": True}

    def key(v):
        return [int(x) if x.isdigit() else 0 for x in v.split(".")]

    latest = out
    for line in body.splitlines():
        if line.startswith("Version:"):
            v = line[8:].strip().split(":")[-1].split("-")[0].strip()
            if v.startswith(major) and key(v) > key(latest):
                latest = v
    return {"installed": out, "latest": latest, "update": latest != out}


def prime_status(installed: set) -> dict:
    if "nvidia-prime" not in installed:
        return {"installed": False, "profile": ""}
    return {"installed": True, "profile": run(["prime-select", "query"]).strip().lower()}
