"""Translations: pt-PT, pt-BR, Spanish, French and English. The language follows the system."""
from __future__ import annotations

import os
import re
from typing import Iterable

from . import translations

_language = "en"
SUPPORTED = ("pt", "pt_BR", "es", "fr", "en")


def _normalise(code: str) -> str:
    return code.split(".")[0].split("@")[0].replace("-", "_").strip()


def match(code: str) -> str:
    """Map a locale code to one of the supported languages ('' if unsupported)."""
    c = _normalise(code).lower()
    if c in ("", "c", "posix"):
        return ""
    lang, _, region = c.partition("_")
    if lang == "pt":
        return "pt_BR" if region.startswith("br") else "pt"
    if lang in ("es", "fr", "en"):
        return lang
    return ""


def detect(extra: Iterable[str] = (), environ=None) -> str:
    """Pick the language from the system settings. Anything unsupported gives English."""
    env = os.environ if environ is None else environ
    cands = [c for c in env.get("LANGUAGE", "").split(":") if c]
    cands += [env.get(n, "") for n in ("LC_ALL", "LC_MESSAGES", "LANG")]
    cands += list(extra)
    for c in cands:
        n = _normalise(c).lower()
        if n in ("", "c", "posix"):
            continue
        m = match(c)
        if m:
            return m
    return "en"


def set_language(lang: str) -> None:
    global _language
    _language = lang if lang in SUPPORTED else "en"


def language() -> str:
    return _language


_BR_WORDS = [
    (r"\bno ecrã\b", "na tela"), (r"\bNo ecrã\b", "Na tela"), (r"\bdo ecrã\b", "da tela"),
    (r"\bpossível contactar o\b", "possível conectar ao"),
    (r"\bImprimir para PDF\b", "Imprimir em PDF"),
    (r"\bPortáteis\b", "Notebooks"), (r"\bportáteis\b", "notebooks"),
    (r"\bdetet", "detect"), (r"\bDetet", "Detect"), (r"\bDeteção\b", "Detecção"),
    (r"\becrãs\b", "telas"), (r"\becrã\b", "tela"),
    (r"\bficheiros?\b", lambda m: "arquivo" + m.group(0)[8:]),
    (r"\bligação à Internet\b", "conexão com a Internet"),
    (r"\bligação\b", "conexão"), (r"\bLigação\b", "Conexão"),
    (r"\bdesligado\b", "desconectado"), (r"\bligado\b", "conectado"),
    (r"\bpor predefinição\b", "por padrão"),
    (r"\bPrima\b", "Pressione"), (r"\bratos\b", "mouses"), (r"\bRatos\b", "Mouses"),
    (r"\bcomandos\b", "controles"), (r"\bdescarga\b", "download"),
    (r"\bsem fios\b", "sem fio"), (r"\bcom fios\b", "com fio"),
    (r"\btalões\b", "recibos"), (r"\bencerramento seguro\b", "desligamento seguro"),
    (r"\bSob procura\b", "Sob demanda"), (r"\bGestão\b", "Gerenciamento"),
    (r"\bmonitorização\b", "monitoramento"), (r"\bemissão em direto\b", "transmissão ao vivo"),
    (r"\bCâmara\b", "Câmera"), (r"\bcâmara\b", "câmera"), (r"\bControlo\b", "Controle"),
    (r"\bControlador\b", "Driver"),
]
_BR_FULL = {
    "A carregar…": "Carregando…", "A detetar…": "Detectando…", "A analisar…": "Analisando…",
    "A executar: {name}": "Executando: {name}", "A correr em {t}": "Executando em {t}",
}


def to_br(pt: str) -> str:
    """European Portuguese -> Brazilian Portuguese for the vocabulary used in this app."""
    if pt in _BR_FULL:
        return _BR_FULL[pt]
    out = pt
    for pat, rep in _BR_WORDS:
        out = re.sub(pat, rep, out)
    return out


def pick(pt: str, en: str) -> str:
    lang = _language
    if lang == "pt":
        return pt
    if lang == "en":
        return en
    if lang == "pt_BR":
        return to_br(pt)
    entry = translations.PAGES.get(en)
    if entry is None:
        return en
    return entry[0] if lang == "es" else entry[1]


TABLE = {
    "app_title": ("Mainuan Drivers", "Mainuan Drivers"),
    "about_subtitle": ("Detete o seu hardware e instale os drivers certos, num só lugar.",
                       "Detect your hardware and install the right drivers, all in one place."),
    "grp_drivers": ("Meus Drivers", "My Drivers"),
    "grp_install": ("Instalar Drivers", "Install Drivers"),
    "nav_about": ("Acerca", "About"),
    "sidebar_expand": ("Expandir o menu", "Expand the menu"),
    "sidebar_collapse": ("Recolher o menu", "Collapse the menu"),
    "close_busy": ("Aguarde: há uma instalação em curso.", "Please wait: an installation is running."),
    # Drivers menu
    "nav_hardware": ("Meu Hardware", "My Hardware"),
    "nav_nvidia": ("NVIDIA", "NVIDIA"),
    "nav_amd": ("AMD", "AMD"),
    "nav_intel": ("Intel", "Intel"),
    "nav_wifi": ("Wi-Fi e outros", "Wi-Fi and others"),
    "nav_vm": ("Ferramentas VM", "VM tools"),
    "nav_printers_w": ("Impressoras", "Printers"),
    # Install menu (categories)
    "nav_graphics": ("Gráficas", "Graphics"),
    "nav_printers": ("Impressoras", "Printers"),
    "nav_scanners": ("Scanners", "Scanners"),
    "nav_tablets": ("Tablets gráficos", "Graphics tablets"),
    "nav_convertibles": ("Portáteis 2 em 1", "2-in-1 laptops"),
    "nav_labels": ("Etiquetas e talões", "Labels and receipts"),
    "nav_capture": ("Placas de captura", "Capture cards"),
    "nav_gaming": ("Periféricos gaming", "Gaming peripherals"),
    "nav_wireless": ("Wi-Fi e Bluetooth", "Wi-Fi and Bluetooth"),
    "nav_laptops": ("Portáteis e fabricantes", "Laptops and makers"),
    "nav_audio": ("Áudio profissional", "Pro audio"),
    "nav_network": ("Rede", "Network"),
    "nav_security": ("Impressões digitais e segurança", "Fingerprints and security"),
    "nav_ups": ("UPS", "UPS"),
    "nav_rgb": ("RGB e refrigeração", "RGB and cooling"),
    "nav_virtual": ("Máquinas virtuais", "Virtual machines"),
    # Generic
    "install": ("Instalar", "Install"),
    "remove": ("Remover", "Remove"),
    "cancel": ("Cancelar", "Cancel"),
    "confirm": ("Confirmar", "Confirm"),
    "close": ("Fechar", "Close"),
    "loading": ("A carregar…", "Loading…"),
    "detecting": ("A detetar…", "Detecting…"),
    "show_output": ("Mostrar detalhes", "Show details"),
    "hide_output": ("Ocultar detalhes", "Hide details"),
    "job_running": ("A executar: {name}", "Running: {name}"),
    "job_done": ("Concluído: {name}", "Done: {name}"),
    "job_failed": ("Falhou: {name}", "Failed: {name}"),
    "job_cancelled": ("Autorização cancelada.", "Authorization cancelled."),
    "dismiss": ("Dispensar", "Dismiss"),
    "open_site": ("Abrir o site oficial", "Open the official site"),
    "st_installed": ("Instalado", "Installed"),
    "st_missing": ("Não instalado", "Not installed"),
    "st_partial": ("Incompleto", "Incomplete"),
    "st_different": ("Outra versão", "Other version"),
    "st_active": ("Ativo", "Active"),
    "st_recommended": ("Recomendado", "Recommended"),
    "st_soon": ("Em breve", "Coming soon"),
    "scan": ("Analisar hardware", "Scan hardware"),
    "scanning": ("A analisar…", "Scanning…"),
    "install_missing": ("Instalar o que falta", "Install what is missing"),
    "remove_all_detected": ("Remover tudo o que foi detetado", "Remove everything detected"),
    "reboot_note": ("Depois de instalar, reinicie o computador.", "After installing, restart the computer."),
    # About
    "about_version": ("Versão", "Version"),
    "about_creator": ("Criador", "Creator"),
    "about_copyright": ("Direitos de autor", "Copyright"),
    "about_license": ("Licença", "License"),
    "about_license_text": ("GNU GPL v3 ou posterior", "GNU GPL v3 or later"),
    "created_by": ("Criado por {name}", "Created by {name}"),
}


def t(key: str, **kw) -> str:
    entry = TABLE.get(key)
    if entry is None:
        return key
    lang = _language
    if lang == "pt":
        text = entry[0]
    elif lang == "pt_BR":
        text = to_br(entry[0])
    elif lang == "en":
        text = entry[1]
    else:
        extra = translations.TABLE.get(key)
        text = extra[0 if lang == "es" else 1] if extra else entry[1]
    if kw:
        try:
            return text.format(**kw)
        except (KeyError, IndexError):
            return text
    return text
