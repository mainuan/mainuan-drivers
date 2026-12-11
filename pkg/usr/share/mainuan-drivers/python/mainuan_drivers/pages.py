"""The pages of the two driver menus, built as plain data for the QML views.

A page is {title, intro, color, hero:{title,text,status}, heroActions:[], sections:[{title, cards:[]}]}.
A card is {id, title, hint, big, icon, status, statusText, note, actions:[]}.
An action is {kind: job|url|local, label, op, args, title, confirm, danger, primary, enabled, reason}.
"""
from __future__ import annotations

from typing import Callable, Dict, List

from . import hardware as hw
from .i18n import pick as P, t

# --------------------------------------------------------------------- navigation

DRIVERS_PAGES = [
    ("hardware", "cpu", "nav_hardware", "#1fa3b8"),
    ("nvidia", "gpu", "nav_nvidia", "#76b900"),
    ("amd", "gpu", "nav_amd", "#ed1c24"),
    ("intel", "chip", "nav_intel", "#0071c5"),
    ("wifi", "wifi", "nav_wifi", "#2882f0"),
    ("vm", "server", "nav_vm", "#e57000"),
    ("printers_w", "printer", "nav_printers_w", "#00a88c"),
]

INSTALL_PAGES = [
    ("graphics", "gpu", "nav_graphics", "#76b900"),
    ("printers", "printer", "nav_printers", "#0096d6"),
    ("scanners", "scan", "nav_scanners", "#00a88c"),
    ("tablets", "pen", "nav_tablets", "#e64678"),
    ("convertibles", "tablet", "nav_convertibles", "#6478f0"),
    ("labels", "tag", "nav_labels", "#faaa00"),
    ("capture", "video", "nav_capture", "#965ae6"),
    ("gaming", "gamepad", "nav_gaming", "#ed3c3c"),
    ("wireless", "wifi", "nav_wireless", "#2882f0"),
    ("laptops", "laptop", "nav_laptops", "#788ca0"),
    ("audio", "audio", "nav_audio", "#ff7d2e"),
    ("network", "network", "nav_network", "#00bec8"),
    ("security", "fingerprint", "nav_security", "#3cb46e"),
    ("ups", "battery", "nav_ups", "#dcbe14"),
    ("rgb", "bulb", "nav_rgb", "#c83cdc"),
    ("virtual", "box", "nav_virtual", "#e57000"),
]


def navigation() -> List[dict]:
    nav = [{"type": "group", "key": "drivers", "title": t("grp_drivers"), "icon": "cpu"}]
    for pid, icon, key, color in DRIVERS_PAGES:
        nav.append({"type": "page", "group": "drivers", "page": pid, "title": t(key), "icon": icon, "color": color})
    nav.append({"type": "group", "key": "install", "title": t("grp_install"), "icon": "download"})
    for pid, icon, key, color in INSTALL_PAGES:
        nav.append({"type": "page", "group": "install", "page": pid, "title": t(key), "icon": icon, "color": color})
    nav.append({"type": "page", "group": "", "page": "about", "title": t("nav_about"), "icon": "info",
                "color": "#1fa3b8"})
    return nav


# --------------------------------------------------------------------- builders

def job(label, op, args, title, confirm="", danger=False, primary=True, enabled=True, reason="") -> dict:
    return {"kind": "job", "label": label, "op": op, "args": list(args), "title": title, "confirm": confirm,
            "danger": danger, "primary": primary, "enabled": enabled, "reason": reason}


def url_action(label: str, url: str) -> dict:
    return {"kind": "url", "label": label, "url": url, "primary": False, "enabled": True, "danger": False,
            "confirm": "", "title": ""}


def local(label: str, fn: str, title: str = "", primary=False, confirm="") -> dict:
    return {"kind": "local", "label": label, "fn": fn, "title": title or label, "primary": primary,
            "enabled": True, "danger": False, "confirm": confirm}


STATUS_TEXT = {"installed": "st_installed", "missing": "st_missing", "partial": "st_partial",
               "different": "st_different", "active": "st_active"}


def card(cid, title, hint="", big="", icon="", status="", actions=None, note="", status_text="", badge="") -> dict:
    return {"id": cid, "title": title, "hint": hint, "big": big, "icon": icon, "status": status,
            "statusText": status_text or (t(STATUS_TEXT[status]) if status in STATUS_TEXT else ""),
            "note": note, "actions": actions or [], "badge": badge}


def apt_card(ctx, cid, title, pkgs, hint="", big="", icon="package", removable=True, vendor="", note="",
             status=None, badge="") -> dict:
    st = status or hw.status_of(pkgs, ctx["installed"])
    acts = []
    if st != "installed":
        label = P("Concluir instalação", "Complete installation") if st == "partial" else t("install")
        if vendor:
            acts.append(job(label, "vendor-install", [vendor], title,
                            P("Isto adiciona temporariamente o repositório do fabricante e instala {n}.",
                              "This temporarily adds the maker's repository and installs {n}.").format(n=title)))
        else:
            acts.append(job(label, "apt-install", pkgs, title))
    if st in ("installed", "partial") and removable:
        acts.append(job(t("remove"), "apt-remove", pkgs, title,
                        P("Remover {n}?", "Remove {n}?").format(n=title), danger=True, primary=False))
    return card(cid, title, hint, big or title[:6].upper(), icon, st, acts, note, badge=badge)


def web_card(cid, title, url, hint="", big="WEB", icon="globe", community=False) -> dict:
    note = P("Projeto mantido pela comunidade.", "Project kept by the community.") if community else ""
    return card(cid, P("{n} (site oficial)", "{n} (official site)").format(n=title),
                hint or P("O fabricante publica os seus drivers na sua própria página.",
                          "The maker publishes its drivers on its own page."),
                big, icon, "", [url_action(t("open_site"), url)], note)


def page(title, intro, color, sections, hero=None, hero_actions=None) -> dict:
    return {"title": title, "intro": intro, "color": color, "sections": sections,
            "hero": hero or {}, "heroActions": hero_actions or []}


def section(title, cards) -> dict:
    return {"title": title, "cards": [c for c in cards if c]}


# --------------------------------------------------------------------- Install menu: simple pages

def _tool(ctx, cid, title, pkgs, big, icon, **kw):
    return apt_card(ctx, cid, title, pkgs, big=big, icon=icon, **kw)


def _tools_title():
    return P("Ferramentas e drivers", "Tools and drivers")


def _makers_title():
    return P("Fabricantes", "Makers")


def simple_pages(ctx) -> Dict[str, dict]:
    T = lambda *a, **k: _tool(ctx, *a, **k)  # noqa: E731
    W = web_card
    EPSON = "https://support.epson.net/linux/en/epsonscan2.php"
    pages: Dict[str, dict] = {}
    pages["scanners"] = ("#00a88c", P("Scanners", "Scanners"),
                         P("Faça funcionar scanners USB e de rede.", "Make USB and network scanners work."), [
        section(_tools_title(), [T("scan-sane", "SANE", ["sane-utils", "sane-airscan", "simple-scan", "xsane"],
                                   "SANE", "scan", removable=False)]),
        section(_makers_title(), [W("epson", "Epson", EPSON, icon="scan"),
                                  W("canon", "Canon", "https://global.canon/en/support/", icon="scan"),
                                  W("brother", "Brother", "https://support.brother.com/", icon="scan")])])
    pages["tablets"] = ("#e64678", P("Tablets gráficos", "Graphics tablets"),
                        P("Mesas digitalizadoras e ecrãs de caneta.", "Pen tablets and pen displays."), [
        section(_tools_title(), [
            T("tab-wacom", "Wacom", ["xserver-xorg-input-wacom", "libwacom-bin"], "WACOM", "pen"),
            T("tab-digimend", "DIGImend", ["digimend-dkms"], "DKMS", "tablet")]),
        section(_makers_title(), [
            W("xppen", "XP-Pen", "https://www.xp-pen.com/download/", icon="pen"),
            W("huion", "Huion", "https://www.huion.com/download", icon="pen"),
            W("gaomon", "Gaomon", "https://download.gaomon.net/", icon="pen"),
            W("veikk", "Veikk", "https://veikk.com/pages/download", icon="pen"),
            W("ugee", "Ugee", "https://www.ugee.com/download", icon="pen"),
            W("parblo", "Parblo", "https://github.com/Skrylar/parblo-coast", icon="pen", community=True)])])
    pages["convertibles"] = ("#6478f0", P("Portáteis 2 em 1", "2-in-1 laptops"),
                             P("Rotação automática do ecrã e teclado no ecrã para portáteis conversíveis.",
                               "Automatic screen rotation and on-screen keyboard for convertible laptops."), [
        section(_tools_title(), [
            T("con-iio", P("Sensor de rotação", "Rotation sensor"), ["iio-sensor-proxy"], "ROT", "tablet"),
            T("con-osk", P("Teclado no ecrã", "On-screen keyboard"), ["onboard"], "OSK", "tablet")])])
    pages["labels"] = ("#faaa00", P("Etiquetas e talões", "Labels and receipts"),
                       P("Impressoras de etiquetas e de talões.", "Label and receipt printers."), [
        section(_tools_title(), [
            T("lab-ql", "Brother QL", ["brother-ql"], "QL", "tag"),
            T("lab-pt", "P-touch", ["printer-driver-ptouch"], "PT", "tag"),
            T("lab-dymo", "Dymo", ["printer-driver-dymo"], "DYMO", "tag")]),
        section(_makers_title(), [W("zebra", "Zebra", "https://support.zebra.com/article/000022631", icon="tag"),
                                  W("tsc", "TSC", "https://www.tscprinters.com/EN/support", icon="tag")])])
    pages["capture"] = ("#965ae6", P("Placas de captura", "Capture cards"),
                        P("Webcams, placas de captura e emissão em direto.",
                          "Webcams, capture cards and live streaming."), [
        section(_tools_title(), [
            T("cap-v4l", P("Captura de vídeo (V4L)", "Video capture (V4L)"), ["v4l-utils", "guvcview"], "V4L", "video", removable=False),
            T("cap-obs", "OBS Studio", ["obs-studio"], "OBS", "video"),
            T("cap-loop", "v4l2loopback", ["v4l2loopback-dkms", "v4l2loopback-utils"], "DKMS", "layers")]),
        section(_makers_title(), [
            W("avermedia", "AVerMedia", "https://github.com/Everlite/EverLive", icon="video", community=True),
            W("blackmagic", "Blackmagic", "https://www.blackmagicdesign.com/support", icon="video")])])
    pages["gaming"] = ("#ed3c3c", P("Periféricos gaming", "Gaming peripherals"),
                       P("Ratos, teclados e comandos.", "Mice, keyboards and controllers."), [
        section(_tools_title(), [
            T("gam-rat", "libratbag + Piper", ["ratbagd", "piper"], "MICE", "gamepad"),
            T("gam-solaar", "Solaar (Logitech)", ["solaar"], "SOLAAR", "gamepad"),
            T("gam-razer", "OpenRazer (Razer)", ["openrazer-meta"], "RAZER", "gamepad"),
            T("gam-corsair", "ckb-next (Corsair)", ["ckb-next"], "CKB", "gamepad"),
            T("gam-pad", P("Dispositivos Steam + input-remapper", "Steam devices + input-remapper"),
              ["steam-devices", "input-remapper"], "PAD", "gamepad")])])
    pages["wireless"] = ("#2882f0", P("Wi-Fi e Bluetooth", "Wi-Fi and Bluetooth"),
                         P("Firmware para placas sem fios e ferramentas Bluetooth.",
                           "Firmware for wireless cards and Bluetooth tools."), [
        section(P("Sem fios", "Wireless"), [
            T("wl-intel", "Intel Wi-Fi", ["firmware-iwlwifi"], "INTEL", "wifi"),
            T("wl-realtek", "Realtek", ["firmware-realtek"], "RTL", "wifi"),
            T("wl-atheros", "Atheros", ["firmware-atheros"], "ATH", "wifi"),
            T("wl-broadcom", "Broadcom", ["firmware-brcm80211"], "BRCM", "wifi"),
            T("wl-mediatek", "MediaTek", ["firmware-mediatek"], "MTK", "wifi"),
            T("wl-ralink", "Ralink", ["firmware-mediatek"], "RALINK", "wifi"),
            T("wl-bluez", "BlueZ + Blueman", ["bluez", "blueman"], "BT", "bluetooth", removable=False)])])
    pages["laptops"] = ("#788ca0", P("Portáteis e fabricantes", "Laptops and makers"),
                        P("Energia, temperatura, firmware e ferramentas dos fabricantes.",
                          "Power, temperature, firmware and maker tools."), [
        section(_tools_title(), [
            T("lap-tlp", "TLP", ["tlp", "tlp-rdw"], "TLP", "battery"),
            T("lap-thermald", "thermald", ["thermald"], "TEMP", "thermo"),
            T("lap-fwupd", "fwupd (LVFS)", ["fwupd"], "LVFS", "cpu", removable=False)]),
        section("Apple Mac", [
            T("lap-mbpfan", "mbpfan", ["mbpfan"], "FAN", "fan"),
            T("lap-face", "FaceTime HD", ["facetimehd-dkms"], "CAM", "video", vendor="facetimehd",
              note=P("Não existe nos repositórios: é compilado neste computador e o firmware vem da Apple.",
                     "Not in the repositories: it is built on this computer and the firmware comes from Apple."))]),
        section(_makers_title(), [
            W("lenovo", "Lenovo", "https://pcsupport.lenovo.com/solutions/pd031426", icon="laptop"),
            W("asus", "ASUS", "https://asus-linux.org/", icon="laptop", community=True),
            W("dell", "Dell", "https://www.dell.com/support/article/sln310553", icon="laptop"),
            W("hp", "HP", "https://www.hp.com/us-en/solutions/linux.html", icon="laptop"),
            W("framework", "Framework", "https://knowledgebase.frame.work/", icon="laptop"),
            W("slimbook", "Slimbook", "https://slimbook.com/en/slimbook-apps", icon="laptop"),
            W("tuxedo", "TUXEDO", "https://gitlab.com/tuxedocomputers/development/packages/tuxedo-drivers",
              icon="laptop")])])
    pages["audio"] = ("#ff7d2e", P("Áudio profissional", "Pro audio"),
                      P("Baixa latência, interfaces de áudio e estações de trabalho.",
                        "Low latency, audio interfaces and workstations."), [
        section(_tools_title(), [
            T("aud-jack", "PipeWire JACK", ["pipewire-jack", "qjackctl", "qpwgraph"], "JACK", "audio"),
            T("aud-mix", "pavucontrol", ["pavucontrol"], "MIX", "audio"),
            T("aud-fx", "EasyEffects", ["easyeffects"], "FX", "audio"),
            T("aud-ardour", "Ardour", ["ardour"], "DAW", "audio"),
            T("aud-scarlett", "Scarlett (Focusrite)", ["alsa-scarlett-gui"], "SCARLETT", "audio")])])
    pages["network"] = ("#00bec8", P("Rede", "Network"),
                        P("Placas de rede com fios e firmware.", "Wired network cards and firmware."), [
        section(P("Rede", "Network"), [
            T("net-r8168", "Realtek r8168", ["r8168-dkms"], "DKMS", "network"),
            T("net-rtl", "Realtek firmware", ["firmware-realtek"], "RTL", "network"),
            T("net-fw", "firmware-misc-nonfree", ["firmware-misc-nonfree"], "FW", "chip"),
            T("net-eth", "ethtool", ["ethtool"], "ETH", "network")])])
    pages["security"] = ("#3cb46e", P("Impressões digitais e segurança", "Fingerprints and security"),
                         P("Leitores de impressões digitais, chaves de segurança e cartões.",
                           "Fingerprint readers, security keys and smart cards."), [
        section(P("Segurança", "Security"), [
            T("sec-fp", "fprintd", ["fprintd", "libpam-fprintd"], "FP", "fingerprint"),
            T("sec-yubi", "YubiKey", ["yubikey-manager", "yubikey-personalization", "libpam-u2f", "pcscd"],
              "YUBI", "key"),
            T("sec-opensc", "OpenSC", ["opensc", "pcscd"], "CARD", "shield")])])
    pages["ups"] = ("#dcbe14", P("UPS", "UPS"),
                    P("Alimentação ininterrupta: monitorização e encerramento seguro.",
                      "Uninterruptible power: monitoring and safe shutdown."), [
        section(_tools_title(), [T("ups-nut", "Network UPS Tools", ["nut"], "NUT", "battery"),
                                 T("ups-apc", "apcupsd (APC)", ["apcupsd"], "APC", "battery")]),
        section(_makers_title(), [
            W("cyber", "CyberPower",
              "https://www.cyberpowersystems.com/products/software/power-panel-personal/", icon="battery"),
            W("eaton", "Eaton", "https://www.eaton.com/", icon="battery")])])
    pages["rgb"] = ("#c83cdc", P("RGB e refrigeração", "RGB and cooling"),
                    P("Iluminação, ventoinhas e sensores.", "Lighting, fans and sensors."), [
        section(P("RGB e refrigeração", "RGB and cooling"), [
            T("rgb-open", "OpenRGB", ["openrgb"], "RGB", "bulb", vendor="openrgb"),
            T("rgb-ckb", "ckb-next (Corsair)", ["ckb-next"], "CKB", "bulb"),
            T("rgb-liq", "liquidctl", ["liquidctl"], "COOL", "fan"),
            T("rgb-sens", "lm-sensors + fancontrol", ["lm-sensors", "fancontrol"], "FAN", "fan")])])
    pages["virtual"] = ("#e57000", P("Máquinas virtuais", "Virtual machines"),
                        P("Ferramentas para convidados e programas para criar máquinas virtuais.",
                          "Guest tools and programs to create virtual machines."), [
        section(P("Máquinas virtuais", "Virtual machines"), [
            T("vm-vmware", "VMware", ["open-vm-tools", "open-vm-tools-desktop"], "VM", "server"),
            T("vm-qemu", "QEMU / KVM", ["qemu-guest-agent", "spice-vdagent"], "KVM", "server"),
            T("vm-virt", "Virt-Manager", ["virt-manager", "qemu-system-x86", "libvirt-daemon-system"], "VM", "box"),
            T("vm-boxes", "GNOME Boxes", ["gnome-boxes"], "VM", "box")])])
    out = {}
    for key, (color, title, intro, sections) in pages.items():
        out[key] = page(title, intro, color, sections)
    return out


# --------------------------------------------------------------------- shared GPU sections

def nvidia_branches():
    return [
        # id, op, arg, label, hint, big, package that proves it is installed
        ("620", "nvidia-install-cuda", "620", "NVIDIA 620", P("Turing e posteriores: GTX 16xx, RTX 20/30/40/50",
                                                             "Turing and newer: GTX 16xx, RTX 20/30/40/50"), "620"),
        ("580", "nvidia-install-cuda", "580", "NVIDIA 580", P("De Maxwell a Blackwell (GTX 900 → RTX 5000)",
                                                             "Maxwell to Blackwell (GTX 900 → RTX 5000)"), "580"),
        ("nvidia-driver", "nvidia-install-repo", "nvidia-driver", "NVIDIA 550 (repo)",
         P("De Maxwell a Ada Lovelace", "Maxwell to Ada Lovelace"), "550"),
        ("nvidia-tesla-470-driver", "nvidia-install-repo", "nvidia-tesla-470-driver", "NVIDIA 470 (legacy)",
         P("De Kepler a Ampere — precisa do repositório Sid ativo", "Kepler to Ampere — needs the Sid repository"),
         "470"),
        ("nvidia-legacy-390xx-driver", "nvidia-install-repo", "nvidia-legacy-390xx-driver", "NVIDIA 390 (legacy)",
         P("Fermi e Kepler — precisa do repositório Sid ativo", "Fermi and Kepler — needs the Sid repository"), "390"),
        ("nvidia-legacy-340xx-driver", "nvidia-install-repo", "nvidia-legacy-340xx-driver", "NVIDIA 340 (legacy)",
         P("Arquitetura Tesla — precisa do repositório Sid ativo", "Tesla architecture — needs the Sid repository"),
         "340"),
    ]


def nvidia_branch_cards(ctx, gpu) -> List[dict]:
    installed, major = ctx["installed"], hw.nvidia_installed_major()
    rec = gpu["recommended"] if gpu else ""
    rec_id = rec.replace("nvidia-driver-", "") if rec.startswith("nvidia-driver-") else rec
    cards = []
    for bid, op, arg, label, hint, big in nvidia_branches():
        if bid in ("620", "580"):
            is_on = major == bid
        else:
            is_on = bid in installed
        status = "installed" if is_on else ("different" if (major or any(
            b[0] in installed for b in nvidia_branches()[2:])) else "missing")
        acts = []
        confirm = P("Isto remove primeiro qualquer driver NVIDIA existente, instala {l} e regenera o initramfs. "
                    "Depois será necessário reiniciar o computador.",
                    "This first removes any existing NVIDIA driver, installs {l} and regenerates the initramfs. "
                    "You will need to restart afterwards.").format(l=label)
        blocked = bid == "620" and gpu is not None and not hw.is_turing_or_newer(gpu["model"])
        if not is_on:
            lab = P("Mudar para {l}", "Switch to {l}").format(l=label) if status == "different" \
                else P("Instalar {l}", "Install {l}").format(l=label)
            acts.append(job(lab, op, [arg], label, confirm, enabled=not blocked,
                            reason=P("A sua placa é anterior à geração Turing.", "Your card is older than Turing.")
                            if blocked else ""))
        badge = t("st_recommended") if rec_id == bid else ""
        cards.append(card("nv-" + bid, label, hint, big, "gpu", status, acts, badge=badge))
    return cards


def amd_cards(ctx) -> List[dict]:
    inst = ctx["installed"]
    rocm_on = "rocm" in inst or "rocm-opencl-runtime" in inst
    cards = [apt_card(ctx, "amd-radeon", "AMD Radeon", hw.AMD_PKGS,
                      P("Drivers livres Mesa/Vulkan para todas as GPU AMD", "Free Mesa/Vulkan drivers for all AMD GPUs"),
                      "MESA", "gpu", removable=False)]
    rocm_note = P("Adiciona o repositório oficial AMD ROCm. Requer RDNA2 ou posterior (RX 6800+) ou aceleradores "
                  "Instinct; a série RX 5000 e as GPU integradas não são suportadas. Depois reinicie a sessão.",
                  "Adds the official AMD ROCm repository. Needs RDNA2 or newer (RX 6800+) or Instinct accelerators; "
                  "the RX 5000 series and integrated GPUs are not supported. Restart your session afterwards.")
    for cid, mode, title, hint, pkg in (
            ("amd-rocm-cl", "opencl", "ROCm OpenCL",
             P("Runtime OpenCL para GPU AMD (RDNA2+) — DaVinci Resolve, Blender HIP",
               "OpenCL runtime for AMD GPUs (RDNA2+) — DaVinci Resolve, Blender HIP"), "rocm-opencl-runtime"),
            ("amd-rocm-full", "full", "ROCm Full Suite",
             P("Plataforma ROCm completa para IA/ML em GPU AMD", "Full ROCm platform for AI/ML on AMD GPUs"), "rocm")):
        on = pkg in inst
        acts = [job(P("Remover o ROCm", "Remove ROCm"), "rocm-remove", [], "ROCm",
                    P("Isto removerá todos os pacotes ROCm e o repositório AMD ROCm.",
                      "This removes all ROCm packages and the AMD ROCm repository."), danger=True, primary=False)] \
            if on else [job(t("install"), "rocm-install", [mode], title, rocm_note)]
        cards.append(card(cid, title, hint, "ROCM", "chip", "installed" if on else "missing", acts))
    cards += [
        apt_card(ctx, "amd-rocm-deb", P("ROCm do Debian", "Debian ROCm"), ["rocm-opencl-icd", "rocminfo", "rocm-smi",
                                                                            "libamdhip64-6"],
                 P("OpenCL, HIP e ferramentas para ler a placa", "OpenCL, HIP and tools to read the card"), "ROCM",
                 "chip"),
        apt_card(ctx, "amd-hip", "HIP", ["hipcc", "libamdhip64-dev", "libhsa-runtime-dev", "rocm-cmake",
                                         "hipify-clang"], P("O necessário para compilar programas HIP",
                                                            "What it takes to build HIP programs"), "HIP", "chip"),
        apt_card(ctx, "amd-math", P("Bibliotecas matemáticas ROCm", "ROCm math libraries"),
                 ["librocblas-dev", "librocfft-dev", "librocsparse-dev", "librocsolver-dev", "libhipblas-dev"],
                 "rocBLAS, rocFFT, rocSPARSE, rocSOLVER, hipBLAS", "MATH", "chip"),
        apt_card(ctx, "amd-tools", P("Ferramentas AMD", "AMD tools"), ["radeontop", "nvtop", "vulkan-tools", "clinfo"],
                 P("Veja o que a placa está a fazer", "See what the card is doing"), "TOOLS", "gpu"),
    ]
    _ = rocm_on
    return cards


def intel_cards(ctx) -> List[dict]:
    inst = ctx["installed"]
    oneapi_on = "intel-oneapi-toolkit" in inst or hw.Path("/opt/intel/oneapi/setvars.sh").exists()
    oneapi = card("intel-oneapi", "Intel oneAPI Base Toolkit",
                  P("Compilador DPC++, MKL, TBB, VTune — para computação em GPU Intel Arc e CPU",
                    "DPC++ compiler, MKL, TBB, VTune — for Intel Arc GPU and CPU computing"), "ONEAPI", "chip",
                  "installed" if oneapi_on else "missing",
                  [job(P("Desinstalar", "Uninstall"), "oneapi-remove", [], "oneAPI",
                       P("Remover o Intel oneAPI?", "Remove Intel oneAPI?"), danger=True, primary=False)]
                  if oneapi_on else [job(t("install"), "oneapi-install", [], "Intel oneAPI",
                                         P("Isto adiciona o repositório oficial da Intel e instala o toolkit "
                                           "completo (descarga grande).",
                                           "This adds Intel's official repository and installs the full toolkit "
                                           "(large download).") )])
    return [
        apt_card(ctx, "intel-gpu", "Intel Graphics", hw.INTEL_PKGS,
                 P("Aceleração de vídeo e pilha Vulkan do Mesa", "Video acceleration and the Mesa Vulkan stack"),
                 "INTEL", "chip", removable=False),
        apt_card(ctx, "intel-compute", P("Computação Intel", "Intel compute"),
                 ["intel-opencl-icd", "libze-intel-gpu1", "libze1", "clinfo"], "OpenCL + Level Zero", "OPENCL",
                 "chip"),
        apt_card(ctx, "intel-media", P("Vídeo por hardware Intel", "Intel hardware video"),
                 ["libvpl2", "libvpl-dev", "vainfo"], "oneVPL + VA-API", "VPL", "video"),
        apt_card(ctx, "intel-tools", P("Ferramentas Intel", "Intel tools"),
                 ["intel-gpu-tools", "nvtop", "vulkan-tools"], P("Veja o que a placa está a fazer",
                                                                  "See what the card is doing"), "TOOLS", "gpu"),
        oneapi,
        apt_card(ctx, "oneapi-dpcpp", "oneAPI DPC++", ["intel-oneapi-compiler-dpcpp-cpp"], "DPC++", "DPC++", "chip",
                 vendor="oneapi-dpcpp"),
        apt_card(ctx, "oneapi-mkl", "oneAPI MKL", ["intel-oneapi-mkl-devel"], "MKL", "MKL", "chip",
                 vendor="oneapi-mkl"),
        apt_card(ctx, "oneapi-vtune", "oneAPI VTune", ["intel-oneapi-vtune"], "VTune", "VTUNE", "chip",
                 vendor="oneapi-vtune"),
    ]


def vm_cards(ctx, scan) -> List[dict]:
    vm = scan.get("vm", {}) if scan else {}
    inst = ctx["installed"]
    vbox_on = hw.vboxadd_enabled()
    cards = [
        apt_card(ctx, "vm-vmware", "VMware", ["open-vm-tools", "open-vm-tools-desktop"],
                 P("Ferramentas convidadas para máquinas virtuais VMware", "Guest tools for VMware virtual machines"),
                 "VM", "server"),
        apt_card(ctx, "vm-qemu", "QEMU/KVM", ["qemu-guest-agent", "spice-vdagent"],
                 P("Agente convidado e ferramentas SPICE para QEMU/KVM", "Guest agent and SPICE tools for QEMU/KVM"),
                 "KVM", "server"),
        card("vm-vbox", "VirtualBox Guest Additions", P("Guest Additions para o VirtualBox",
                                                        "Guest Additions for VirtualBox"), "VBOX", "server",
             "installed" if vbox_on else "missing",
             [job(t("remove"), "vbox-remove", [], "VirtualBox Guest Additions", P("Remover as Guest Additions?",
                                                                                 "Remove the Guest Additions?"),
                  danger=True, primary=False)] if vbox_on else
             [job(t("install"), "vbox-install", [], "VirtualBox Guest Additions")]),
        apt_card(ctx, "vm-hyperv", "Hyper-V", ["hyperv-daemons"], P("Serviços convidados do Hyper-V",
                                                                   "Hyper-V guest services"), "HV", "server"),
    ]
    _ = (vm, inst)
    return cards


def prime_section(ctx, scan) -> dict:
    hyb = scan.get("hybrid", {}) if scan else {}
    inst = ctx["installed"]
    if not hyb.get("isHybrid"):
        return section(P("Gráficos híbridos (NVIDIA PRIME)", "Hybrid graphics (NVIDIA PRIME)"), [
            card("prime-none", "NVIDIA PRIME", P("Não foi detetada uma configuração gráfica híbrida (integrada + NVIDIA).",
                                                 "No hybrid graphics setup (integrated + NVIDIA) was detected."),
                 "PRIME", "gpu")])
    ps = hw.prime_status(inst)
    cards = [card("prime-info", "NVIDIA PRIME",
                  P("Integrada: {i}\nDedicada: {d}", "Integrated: {i}\nDedicated: {d}").format(
                      i=hyb["integrated"], d=hyb["dedicated"]), "PRIME", "gpu")]
    if not ps["installed"]:
        cards.append(card("prime-install", P("Instalar nvidia-prime", "Install nvidia-prime"),
                          P("Instala o pacote necessário para alternar entre GPUs", "Installs the package needed to switch GPUs"),
                          "PKG", "package", "missing", [job(t("install"), "prime-install", [], "nvidia-prime")]))
        return section("NVIDIA PRIME", cards)
    ivendor = hyb.get("integratedVendor", "Intel").lower()
    profiles = (
        ("nvidia", P("NVIDIA (dedicada)", "NVIDIA (dedicated)"),
         P("Usa a GPU NVIDIA para tudo. Desempenho máximo, maior consumo de bateria.",
           "Uses the NVIDIA GPU for everything. Maximum performance, higher battery use.")),
        (ivendor, P("{v} (integrada)", "{v} (integrated)").format(v=hyb.get("integratedVendor", "Intel")),
         P("Usa a GPU integrada. Melhor autonomia de bateria.", "Uses the integrated GPU. Best battery life.")),
        ("on-demand", P("Sob procura", "On-demand"),
         P("Usa a GPU integrada por predefinição. Inicie apps com prime-run para usar a NVIDIA.",
           "Uses the integrated GPU by default. Start apps with prime-run to use NVIDIA.")),
    )
    for pid, label, hint in profiles:
        active = ps["profile"] in (pid, "offload" if pid == "on-demand" else pid)
        acts = [] if active else [job(P("Ativar", "Activate"), "prime-set", [pid], label,
                                      P("Mudar o perfil gráfico para {l}? Será necessário reiniciar.",
                                        "Switch the graphics profile to {l}? A restart is required.").format(l=label))]
        cards.append(card("prime-" + pid, label, hint, "GPU", "gpu", "active" if active else "", acts))
    return section("NVIDIA PRIME", cards)


# --------------------------------------------------------------------- Drivers menu pages

def hero_for_gpu(gpus, vendor, none_text):
    g = next((x for x in gpus if x["vendor"] == vendor), None)
    if not g:
        return None, {"title": none_text, "text": "", "status": ""}
    return g, {"title": f"{g['vendor']} {g['model']}", "status": g["status"],
               "text": P("Recomendado: {r}", "Recommended: {r}").format(r=g["recommended"]) if g["recommended"] else ""}


def nvidia_page(ctx, scan) -> dict:
    gpus = scan["gpus"] if scan else []
    gpu, hero = hero_for_gpu(gpus, "NVIDIA", P("Não foi detetada nenhuma GPU NVIDIA", "No NVIDIA GPU detected"))
    hero["statusText"] = t(STATUS_TEXT.get(hero.get("status", ""), "st_missing")) if hero.get("status") else ""
    inst = ctx["installed"]
    cuda12 = hw.Path("/usr/local/cuda/bin/nvcc").exists()
    extras = [
        apt_card(ctx, "nv-davinci", "DaVinci Resolve", ["ocl-icd-libopencl1", "nvidia-opencl-icd"],
                 P("Bibliotecas OpenCL e CUDA para o DaVinci Resolve", "OpenCL and CUDA libraries for DaVinci Resolve"),
                 "DAVINCI", "video"),
        apt_card(ctx, "nv-blender", "Blender CUDA", ["nvidia-cuda-toolkit"],
                 P("Toolkit CUDA para renderização em GPU no Blender", "CUDA toolkit for GPU rendering in Blender"),
                 "CUDA", "cube"),
        card("nv-cuda12", "CUDA 12 Toolkit",
             P("Toolkit CUDA 12 completo para PyTorch, TensorFlow e computação em GPU",
               "Full CUDA 12 toolkit for PyTorch, TensorFlow and GPU computing"), "CUDA12", "chip",
             "installed" if cuda12 else "missing",
             [job(P("Desinstalar", "Uninstall"), "cuda12-remove", [], "CUDA 12", P("Remover o CUDA 12?", "Remove CUDA 12?"),
                  danger=True, primary=False)] if cuda12 else
             [job(t("install"), "cuda12-install", [], "CUDA 12 Toolkit")]),
        apt_card(ctx, "nv-cuda", "CUDA Toolkit", ["cuda-toolkit"], P("Versão mais recente do repositório NVIDIA",
                                                                    "Latest version from the NVIDIA repository"),
                 "CUDA", "chip", vendor="cuda-toolkit"),
    ]
    any_nv = hw.nvidia_installed_major() is not None or any(p.startswith("nvidia-driver") for p in inst)
    tools = [
        card("nv-update", P("Procurar atualizações", "Check for updates"),
             P("Compara o driver instalado com o mais recente publicado para o seu ramo.",
               "Compares the installed driver with the newest one published for its branch."), "UPDATE", "refresh",
             "", [local(P("Procurar atualizações", "Check for updates"), "nvidia-update", primary=True)]),
        card("nv-remove", P("Desinstalar drivers NVIDIA", "Uninstall NVIDIA drivers"),
             P("Remove todos os pacotes NVIDIA e CUDA, os módulos DKMS e as fontes do repositório.",
               "Removes all NVIDIA and CUDA packages, the DKMS modules and the repository sources."), "REMOVE",
             "trash", "", [job(P("Desinstalar", "Uninstall"), "nvidia-remove", [], P("Remover drivers NVIDIA", "Remove NVIDIA drivers"),
                               P("Remove todos os pacotes NVIDIA e CUDA. Depois será necessário reiniciar.",
                                 "Removes all NVIDIA and CUDA packages. You will need to restart afterwards."),
                               danger=True, primary=False, enabled=any_nv,
                               reason=P("Não há nenhum driver NVIDIA instalado.", "No NVIDIA driver is installed."))]),
    ]
    return page(t("nav_nvidia"), P("Escolha o ramo do driver NVIDIA que corresponde à sua placa.",
                                   "Pick the NVIDIA driver branch that matches your card."), "#76b900", [
        section(P("Ramos do driver NVIDIA", "NVIDIA driver branches"), nvidia_branch_cards(ctx, gpu)),
        section(P("Extras NVIDIA", "NVIDIA extras"), extras),
        prime_section(ctx, scan),
        section(P("Manutenção", "Maintenance"), tools)], hero=hero)


def amd_page(ctx, scan) -> dict:
    _, hero = hero_for_gpu(scan["gpus"] if scan else [], "AMD", P("Não foi detetada nenhuma GPU AMD", "No AMD GPU detected"))
    hero["statusText"] = t(STATUS_TEXT[hero["status"]]) if hero.get("status") in STATUS_TEXT else ""
    return page(t("nav_amd"), P("Drivers livres e computação em GPU AMD.", "Free drivers and AMD GPU computing."),
                "#ed1c24", [section("AMD", amd_cards(ctx))], hero=hero)


def intel_page(ctx, scan) -> dict:
    _, hero = hero_for_gpu(scan["gpus"] if scan else [], "Intel", P("Não foi detetada nenhuma GPU Intel", "No Intel GPU detected"))
    hero["statusText"] = t(STATUS_TEXT[hero["status"]]) if hero.get("status") in STATUS_TEXT else ""
    return page(t("nav_intel"), P("Vídeo por hardware, computação e ferramentas para gráficos Intel.",
                                  "Hardware video, compute and tools for Intel graphics."), "#0071c5",
                [section("Intel", intel_cards(ctx))], hero=hero)


def wifi_page(ctx, scan) -> dict:
    wifi = scan["wifi"] if scan else []
    hero = {"title": wifi[0]["model"] if wifi else P("Não foi detetado nenhum adaptador Wi-Fi", "No Wi-Fi adapter detected"),
            "text": "", "status": wifi[0]["status"] if wifi else "", "statusText": ""}
    if wifi:
        hero["statusText"] = t(STATUS_TEXT[hero["status"]])
    cards = [
        apt_card(ctx, "w-intel", "Intel Wi-Fi", ["firmware-iwlwifi"], P("Firmware para placas sem fios Intel",
                                                                       "Firmware for Intel wireless cards"), "INTEL", "wifi"),
        apt_card(ctx, "w-realtek", "Realtek Wi-Fi", ["firmware-realtek"], P("Firmware para placas sem fios Realtek",
                                                                           "Firmware for Realtek wireless cards"), "RTL", "wifi"),
        apt_card(ctx, "w-bcm", "Broadcom Wi-Fi", ["firmware-b43-installer"], P("Firmware para placas sem fios Broadcom",
                                                                              "Firmware for Broadcom wireless cards"), "BRCM", "wifi"),
        apt_card(ctx, "w-bcm-sta", "Broadcom STA", ["broadcom-sta-dkms"],
                 P("Controlador proprietário para chips Broadcom sem driver livre (BCM4311, BCM4321, BCM43142…)",
                   "Proprietary driver for Broadcom chips without a free driver (BCM4311, BCM4321, BCM43142…)"),
                 "STA", "wifi"),
        apt_card(ctx, "w-bt", "Bluetooth", ["bluetooth", "bluez"], P("Pilha e ferramentas Bluetooth", "Bluetooth stack and tools"),
                 "BT", "bluetooth", removable=False),
    ]
    det = hw.detect_wifi_driver() if scan is not None else {"iface": "", "driver": ""}
    repair = card("w-repair", P("Reparar ligação Wi-Fi", "Repair Wi-Fi connection"),
                  P("Recarrega o driver e reinicia o NetworkManager — corrige a perda de ligação após reiniciar. "
                    "A ligação de rede será brevemente interrompida.",
                    "Reloads the driver and restarts NetworkManager — fixes the loss of connection after a restart. "
                    "The network connection will be briefly interrupted."), "REPAIR", "refresh", "",
                  [job(P("Reparar", "Repair"), "wifi-repair", [det["iface"] or "-", det["driver"] or "-"],
                       P("Reparar Wi-Fi", "Repair Wi-Fi"),
                       P("Driver detetado: {d}. Continuar?", "Detected driver: {d}. Continue?").format(d=det["driver"]),
                       enabled=bool(det["driver"]),
                       reason=P("Não foi possível detetar nenhum driver Wi-Fi.", "No Wi-Fi driver could be detected."))],
                  note=P("Driver detetado: {d}", "Detected driver: {d}").format(d=det["driver"] or "—"))
    return page(t("nav_wifi"), P("Firmware Wi-Fi, Bluetooth e reparação da ligação.",
                                 "Wi-Fi firmware, Bluetooth and connection repair."), "#2882f0",
                [section(P("Sem fios", "Wireless"), cards), section(P("Reparação", "Repair"), [repair])], hero=hero)


def vm_page(ctx, scan) -> dict:
    vm = scan["vm"] if scan else {"isVm": False}
    if vm.get("isVm"):
        hero = {"title": P("A correr em {t}", "Running in {t}").format(t=vm["type"]), "text": "",
                "status": vm["status"], "statusText": t(STATUS_TEXT[vm["status"]])}
    else:
        hero = {"title": P("Não está a correr numa máquina virtual", "Not running in a virtual machine"),
                "text": "", "status": "", "statusText": ""}
    return page(t("nav_vm"), P("Ferramentas para convidados de máquinas virtuais.", "Guest tools for virtual machines."),
                "#e57000", [section(t("nav_vm"), vm_cards(ctx, scan))], hero=hero)


def printers_w_page(ctx, scan) -> dict:
    pr = scan["printers"] if scan else None
    hero = {"title": pr["model"] if pr else P("Não foi detetada nenhuma impressora", "No printer detected"),
            "text": "", "status": pr["status"] if pr else "", "statusText": t(STATUS_TEXT[pr["status"]]) if pr else ""}
    return page(t("nav_printers_w"), P("Drivers para impressoras USB e de rede.", "Drivers for USB and network printers."),
                "#00a88c", [section(P("Impressoras", "Printers"), [
                    apt_card(ctx, "pw-all", P("Drivers de impressora", "Printer drivers"), ["cups", "printer-driver-all"],
                             P("Drivers para impressoras USB e de rede", "Drivers for USB and network printers"),
                             "CUPS", "printer", removable=False)])], hero=hero)


# --------------------------------------------------------------------- Hardware page

def hardware_page(ctx, scan) -> dict:
    if scan is None:
        return page(t("nav_hardware"), P("Prima «Analisar hardware» para detetar o seu computador.",
                                         "Press “Scan hardware” to detect your computer."), "#1fa3b8", [],
                    hero={"title": P("Deteção de hardware", "Hardware detection"), "text": "", "status": "", "statusText": ""},
                    hero_actions=[local(t("scan"), "scan", primary=True)])
    cpu, mem = scan["cpu"], scan["memory"]
    summary = [
        card("hw-cpu", P("Processador", "Processor"), f"{cpu['model']}\n" + P("{c} núcleos / {t} threads",
                                                                               "{c} cores / {t} threads").format(
            c=cpu["cores"], t=cpu["threads"]), "CPU", "cpu"),
        card("hw-mem", P("Memória RAM", "Memory"), P("{a} total — {b} disponível", "{a} total — {b} available").format(
            a=mem["total"], b=mem["available"]), "RAM", "memory"),
        card("hw-storage", P("Armazenamento", "Storage"), "\n".join(f"{d['name']} — {d['size']}" for d in scan["storage"])
             or P("Nenhum detetado", "None detected"), "DISK", "disk"),
        card("hw-net", P("Rede", "Network"), "\n".join(
            f"{n['name']} ({n['type']}) — " + (P("ligado", "connected") if n["up"] else P("desligado", "disconnected"))
            for n in scan["network"]) or P("Nenhum detetado", "None detected"), "NET", "network"),
    ]
    devices = []
    gpus = [g for g in scan["gpus"]]
    for g in gpus:
        acts = []
        if g["vendor"] == "NVIDIA" and g["status"] != "installed":
            rec = g["recommended"]
            if rec.startswith("nvidia-driver-"):
                ver = rec.rsplit("-", 1)[1]
                acts.append(job(t("install"), "nvidia-install-cuda", [ver], f"NVIDIA {ver}",
                                P("Isto remove qualquer driver NVIDIA existente, instala NVIDIA {v} e regenera o initramfs.",
                                  "This removes any existing NVIDIA driver, installs NVIDIA {v} and regenerates the initramfs.").format(v=ver)))
            elif rec == "nouveau":
                acts.append(job(P("Usar o driver livre", "Use the free driver"), "apt-install",
                                ["xserver-xorg-video-nouveau"], "nouveau"))
            else:
                acts.append(job(t("install"), "nvidia-install-repo", [rec], rec))
        elif g["vendor"] in ("AMD", "Intel") and g["status"] != "installed":
            pk = hw.AMD_PKGS if g["vendor"] == "AMD" else hw.INTEL_PKGS
            acts.append(job(P("Instalar o que falta", "Install what is missing"), "apt-install", pk, f"{g['vendor']} Graphics"))
        hint = P("Recomendado: {r}", "Recommended: {r}").format(r=g["recommended"]) if g["recommended"] else \
            P("Não é necessário nenhum driver proprietário.", "No proprietary driver is needed.")
        devices.append(card("hw-gpu-" + g["model"], P("Placa gráfica — {v} {m}", "Graphics card — {v} {m}").format(
            v=g["vendor"], m=g["model"]), hint, "GPU", "gpu", g["status"], acts))
    if not gpus:
        devices.append(card("hw-nogpu", P("Placa gráfica", "Graphics card"),
                            P("Não foi detetada nenhuma GPU dedicada que precise de driver.",
                              "No dedicated GPU that needs a driver was detected."), "GPU", "gpu"))
    hyb = scan["hybrid"]
    if hyb.get("isHybrid"):
        devices.append(card("hw-hybrid", P("Gráficos híbridos", "Hybrid graphics"),
                            P("Integrada: {i}\nDedicada: {d}", "Integrated: {i}\nDedicated: {d}").format(
                                i=hyb["integrated"], d=hyb["dedicated"]), "PRIME", "gpu", "active", [],
                            status_text=P("Híbrido", "Hybrid")))
    for w in scan["wifi"]:
        acts = [job(t("install"), "apt-install", [w["package"]], f"Wi-Fi {w['vendor']}")] if w["status"] != "installed" and w["package"] else []
        devices.append(card("hw-wifi-" + w["vendor"], f"Wi-Fi — {w['vendor']}", w["model"], "WIFI", "wifi", w["status"], acts))
    if not scan["wifi"]:
        devices.append(card("hw-nowifi", "Wi-Fi", P("Não foi detetado nenhum adaptador Wi-Fi", "No Wi-Fi adapter detected"),
                            "WIFI", "wifi"))

    def simple(cid, title, big, icon, d):
        acts = [job(t("install"), "apt-install", d["missing"], title)] if d["status"] != "installed" and d["missing"] and \
            all(not m[0].isupper() for m in d["missing"]) else []
        return card(cid, title, d["model"], big, icon, d["status"], acts)

    for i, a in enumerate(scan["audio"]):
        devices.append(simple(f"hw-audio{i}", P("Áudio", "Audio"), "AUDIO", "audio", a))
    if scan["bluetooth"]:
        devices.append(simple("hw-bt", "Bluetooth", "BT", "bluetooth", scan["bluetooth"]))
    if scan["printers"]:
        devices.append(simple("hw-print", P("Impressoras", "Printers"), "PRINT", "printer", scan["printers"]))
    vm = scan["vm"]
    if vm["isVm"]:
        acts = []
        if vm["status"] != "installed":
            if vm.get("vbox"):
                acts = [job(t("install"), "vbox-install", [], "VirtualBox Guest Additions")]
            elif vm.get("missing"):
                acts = [job(t("install"), "apt-install", vm["missing"], vm["type"])]
        devices.append(card("hw-vm", P("Máquina virtual", "Virtual machine"),
                            P("Tipo: {t}", "Type: {t}").format(t=vm["type"]), "VM", "server", vm["status"], acts))
    mac = scan["mac"]
    if mac["isMac"]:
        hints = {"mbpfan": P("Controlo das ventoinhas dos MacBook.", "Fan control for MacBooks."),
                 "tlp": P("Gestão de bateria e energia para portáteis.", "Battery and power management for laptops."),
                 "facetimehd": P("Câmara FaceTime HD (projeto experimental da comunidade).",
                                 "FaceTime HD camera (experimental community project).")}
        for it in mac["items"]:
            on = it["installed"]
            if it["id"] == "facetimehd":
                acts = [] if on else [job(t("install"), "vendor-install", ["facetimehd"], "FaceTime HD")]
            else:
                acts = [] if on else [job(t("install"), "apt-install", [it["id"]], it["id"])]
            devices.append(card("hw-mac-" + it["id"], f"Mac — {it['id']}", hints[it["id"]], "MAC", "laptop",
                                "installed" if on else "missing", acts))
    sections = [section(P("Resumo do computador", "Computer summary"), summary),
                section(P("Dispositivos detetados", "Detected devices"), devices)]
    un = scan["unnecessary"]
    if un:
        cards = []
        for u in un:
            if u["action"] == "nvidia":
                act = job(t("remove"), "nvidia-remove", [], u["name"], P("Remover {n}?", "Remove {n}?").format(n=u["name"]),
                          danger=True, primary=False)
            elif u["action"] == "vbox":
                act = job(t("remove"), "vbox-remove", [], u["name"], P("Remover {n}?", "Remove {n}?").format(n=u["name"]),
                          danger=True, primary=False)
            else:
                act = job(t("remove"), "apt-remove", u["packages"], u["name"],
                          P("Remover {n}?", "Remove {n}?").format(n=u["name"]), danger=True, primary=False)
            cards.append(card("hw-un-" + u["name"], u["name"], P("{c} pacote(s) instalado(s) sem hardware correspondente",
                                                                  "{c} package(s) installed without matching hardware").format(c=u["count"]),
                              "TRASH", "trash", "", [act]))
        sections.append(section(P("Software desnecessário detetado", "Unnecessary software detected"), cards))
    return page(t("nav_hardware"), P("O que o seu computador tem e que drivers lhe faltam.",
                                      "What your computer has and which drivers it lacks."), "#1fa3b8", sections,
                hero={"title": cpu["model"], "text": P("{c} núcleos / {t} threads · {m} de RAM",
                                                       "{c} cores / {t} threads · {m} RAM").format(
                    c=cpu["cores"], t=cpu["threads"], m=mem["total"]), "status": "", "statusText": ""},
                hero_actions=[local(t("scan"), "scan", primary=True)])


# --------------------------------------------------------------------- Install menu: graphics + printers

def graphics_page(ctx, scan) -> dict:
    gpus = scan["gpus"] if scan else hw.detect_gpus(hw.run(["lspci"]), ctx["installed"])
    gpu = next((g for g in gpus if g["vendor"] == "NVIDIA"), None)
    detected = P("Detetado: {g}", "Detected: {g}").format(g=", ".join(f"{g['vendor']} {g['model']}" for g in gpus)) \
        if gpus else P("Não foi detetada nenhuma GPU.", "No GPU was detected.")
    sections = [
        section("NVIDIA", nvidia_branch_cards(ctx, gpu)),
        section("AMD", [apt_card(ctx, "g-amd", "AMD Radeon", hw.AMD_PKGS, P("Mesa, Vulkan e firmware", "Mesa, Vulkan and firmware"),
                                 "MESA", "gpu", removable=False),
                        apt_card(ctx, "g-rocm", "ROCm", ["rocm-opencl-icd", "rocminfo", "rocm-smi", "libamdhip64-6"],
                                 "OpenCL + HIP", "ROCM", "chip"),
                        apt_card(ctx, "g-hip", "HIP", ["hipcc", "libamdhip64-dev", "libhsa-runtime-dev", "rocm-cmake",
                                                       "hipify-clang"], P("Compilar programas HIP", "Build HIP programs"), "HIP", "chip"),
                        apt_card(ctx, "g-amdtools", P("Ferramentas AMD", "AMD tools"),
                                 ["radeontop", "nvtop", "vulkan-tools", "clinfo"], "radeontop, nvtop", "TOOLS", "gpu")]),
        section("Intel", [apt_card(ctx, "g-intel", "Intel Graphics", hw.INTEL_PKGS, "VA-API + Vulkan", "INTEL", "chip",
                                   removable=False),
                          apt_card(ctx, "g-intelcl", P("Computação Intel", "Intel compute"),
                                   ["intel-opencl-icd", "libze-intel-gpu1", "libze1", "clinfo"], "OpenCL + Level Zero",
                                   "OPENCL", "chip"),
                          apt_card(ctx, "g-intelmedia", P("Vídeo Intel", "Intel video"), ["libvpl2", "libvpl-dev", "vainfo"],
                                   "oneVPL + VA-API", "VPL", "video"),
                          apt_card(ctx, "g-inteltools", P("Ferramentas Intel", "Intel tools"),
                                   ["intel-gpu-tools", "nvtop", "vulkan-tools"], "intel_gpu_top, nvtop", "TOOLS", "gpu"),
                          apt_card(ctx, "g-dpcpp", "oneAPI DPC++", ["intel-oneapi-compiler-dpcpp-cpp"], "DPC++", "DPC++",
                                   "chip", vendor="oneapi-dpcpp"),
                          apt_card(ctx, "g-mkl", "oneAPI MKL", ["intel-oneapi-mkl-devel"], "MKL", "MKL", "chip",
                                   vendor="oneapi-mkl"),
                          apt_card(ctx, "g-vtune", "oneAPI VTune", ["intel-oneapi-vtune"], "VTune", "VTUNE", "chip",
                                   vendor="oneapi-vtune"),
                          apt_card(ctx, "g-oneapibase", "oneAPI Base Toolkit", ["intel-oneapi-base-toolkit"], "Base", "BASE",
                                   "chip", vendor="oneapi-base"),
                          apt_card(ctx, "g-cuda", "CUDA Toolkit", ["cuda-toolkit"], "NVIDIA", "CUDA", "chip",
                                   vendor="cuda-toolkit")]),
    ]
    return page(t("nav_graphics"), P("Drivers e ferramentas para placas gráficas NVIDIA, AMD e Intel.",
                                     "Drivers and tools for NVIDIA, AMD and Intel graphics cards."), "#76b900", sections,
                hero={"title": detected, "text": "", "status": "", "statusText": ""})


PRINTER_SETS = {
    "cups": ["cups", "cups-filters", "ipp-usb", "system-config-printer"],
    "pdf": ["printer-driver-cups-pdf"], "gutenprint": ["printer-driver-gutenprint"],
    "hp": ["hplip", "hplip-gui", "printer-driver-postscript-hp"], "brother": ["printer-driver-brlaser"],
    "epson": ["printer-driver-escpr"], "xerox": ["printer-driver-fujixerox", "printer-driver-foo2zjs"],
    "ricoh": ["printer-driver-sag-gdi"], "oki": ["printer-driver-oki"], "samsung": ["printer-driver-splix"],
}
PRINTER_BRANDS = [  # id, name, url, big
    ("hp", "HP", "https://support.hp.com/", "HPLIP"), ("brother", "Brother", "https://support.brother.com/", "BRL"),
    ("epson", "Epson", "https://support.epson.net/linux/Printer/LSB_distribution_pages/en/escpr2.php", "ESCPR"),
    ("canon", "Canon", "https://global.canon/en/support/", "WEB"),
    ("xerox", "Xerox", "https://www.support.xerox.com/", "DEB"), ("ricoh", "Ricoh", "https://www.ricoh.com/support", "DEB"),
    ("kyocera", "Kyocera", "https://www.kyoceradocumentsolutions.com/", "WEB"),
    ("lexmark", "Lexmark", "https://support.lexmark.com/", "WEB"), ("oki", "OKI", "https://www.oki.com/", "DEB"),
    ("konicaminolta", "Konica Minolta", "https://www.konicaminolta.com/", "WEB"),
    ("samsung", "Samsung", "https://www.samsung.com/uk/support/hp-support/", "DEB"),
    ("pantum", "Pantum", "https://global.pantum.com/", "WEB"),
]


def printers_page(ctx, scan) -> dict:
    found = hw.usb_printers()
    base = [apt_card(ctx, "p-cups", P("Sistema de impressão (CUPS)", "Printing system (CUPS)"), PRINTER_SETS["cups"],
                     P("Imprimir, descobrir impressoras de rede e configurá-las", "Print, discover network printers and set them up"),
                     "CUPS", "printer", removable=False),
            apt_card(ctx, "p-pdf", P("Imprimir para PDF", "Print to PDF"), PRINTER_SETS["pdf"],
                     P("Uma impressora virtual que cria ficheiros PDF", "A virtual printer that creates PDF files"),
                     "PDF", "file"),
            apt_card(ctx, "p-guten", "Gutenprint", PRINTER_SETS["gutenprint"],
                     P("Drivers genéricos para muitas impressoras", "Generic drivers for many printers"), "ALL", "printer")]
    makers = []
    for bid, name, url, big in PRINTER_BRANDS:
        pk = PRINTER_SETS.get(bid)
        mine = [p for p in found if p["brand"] == bid]
        hint = (P("Detetada: {m}", "Detected: {m}").format(m=mine[0]["model"]) if mine else "")
        if pk:
            c = apt_card(ctx, "p-" + bid, name, pk, hint or P("Drivers do Debian para {n}", "Debian drivers for {n}").format(n=name),
                         big, "printer", badge=P("Detetada", "Detected") if mine else "")
            c["actions"].append(url_action(t("open_site"), url))
            makers.append(c)
        else:
            c = web_card("p-" + bid, name, url, hint, big, "printer")
            if mine:
                c["badge"] = P("Detetada", "Detected")
            makers.append(c)
    hero = {"title": (P("Detetada: {m}", "Detected: {m}").format(m=f"{found[0]['vendor']} {found[0]['model']}".strip())
                      if found else P("Não foi detetada nenhuma impressora", "No printer detected")),
            "text": "", "status": "", "statusText": ""}
    return page(t("nav_printers"), P("Sistema de impressão e drivers por fabricante.", "Printing system and drivers by maker."),
                "#0096d6", [section(_tools_title(), base), section(_makers_title(), makers)], hero=hero)


# --------------------------------------------------------------------- entry point

def build_page(page_id: str, scan=None) -> dict:
    ctx = {"installed": hw.installed_names()}
    builders: Dict[str, Callable] = {
        "hardware": hardware_page, "nvidia": nvidia_page, "amd": amd_page, "intel": intel_page, "wifi": wifi_page,
        "vm": vm_page, "printers_w": printers_w_page, "graphics": graphics_page, "printers": printers_page,
    }
    if page_id in builders:
        data = builders[page_id](ctx, scan)
    else:
        simple = simple_pages(ctx)
        data = simple.get(page_id) or page(page_id, "", "#1fa3b8", [])
    data["id"] = page_id
    return data
