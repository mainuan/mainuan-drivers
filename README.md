<div align="center">

<p align="center"><img src="art/preview.png" alt="Mainuan Drivers" width="160"></p>

# Mainuan Drivers

![Versão](https://img.shields.io/badge/versão-1.1.1-0fb5c4)
![Licença](https://img.shields.io/badge/licença-GPL--3.0--or--later-blue)
![Plataforma](https://img.shields.io/badge/plataforma-Linux-lightgrey)
![Idiomas](https://img.shields.io/badge/idiomas-PT%20%7C%20BR%20%7C%20EN%20%7C%20FR%20%7C%20ES-0fb5c4)

Detect your computer's hardware and install the right drivers, all in one place.

</div>

## Screenshots

<div align="center">
  <img src="assets/screenshots/screenshot1.png" width="32%" alt="Meus Drivers"/>
  <img src="assets/screenshots/screenshot2.png" width="32%" alt="Meus Drivers com menu extendido"/>
</div>

## Features

- **Meus Drivers** – hardware summary, NVIDIA (driver branches, PRIME, CUDA, updates), AMD (Mesa, ROCm), Intel (compute, video), Wi-Fi and Bluetooth, virtual machine guest tools and printers.
- **Instalar Drivers** – 16 categories of drivers and tools: graphics, printers, scanners, graphics tablets, 2-in-1 laptops, labels, capture cards, gaming, wireless, laptops and makers, pro audio, network, fingerprints and security, UPS, RGB and cooling, virtual machines.
- **Acerca** – logo, name, version and creator.
- Collapsible sidebar with icons, light and dark theme.
- Languages: pt-PT, pt-BR, Spanish, French and English. The app uses the system language automatically; any other system language falls back to English. There is no language selector.

## Requirements

Debian or a derivative, with Python 3, PySide6 (Qt 6), polkit (`pkexec`), `pciutils` and `usbutils`. They are pulled in as dependencies of the `.deb`.

## Install

Download the `.deb` from the Releases page and run:

```sh
sudo apt install ./mainuan-drivers_1.1.1_all.deb
```

Then open **Mainuan Drivers** from the application menu, or run `mainuan-drivers`.

## Build the package

```sh
./build-deb.sh        # creates release/mainuan-drivers_<version>_all.deb
```

## Project layout

```
art/                                  icon source (SVG) and preview
pkg/DEBIAN/                           package control files and scripts
pkg/usr/bin/mainuan-drivers           launcher
pkg/usr/lib/mainuan-drivers/          privileged helper (run through pkexec)
pkg/usr/share/mainuan-drivers/python/ application code (PySide6)
pkg/usr/share/mainuan-drivers/qml/    user interface (QML) and sidebar icons
pkg/usr/share/{applications,icons,metainfo,polkit-1,doc}/  desktop integration
release/                              built packages and release notes
build-deb.sh                          package build script
CHANGELOG.md  LICENSE  README.md
```

## Security

Installing or removing software needs administrator rights. The app asks for them through polkit (`pkexec`) and runs `/usr/lib/mainuan-drivers/helper.py`, which accepts only a fixed list of actions and validates package names before calling `apt`.

## Run from source (development)

```sh
MAINUAN_DRIVERS_SHARE=$PWD/pkg/usr/share/mainuan-drivers \
PYTHONPATH=pkg/usr/share/mainuan-drivers/python python3 -m mainuan_drivers
```

### Licença

Distribuído sob a licença **GPL-3.0 ou posterior**. Vê o ficheiro [LICENSE](LICENSE).

## Autor

**David Caixinha** — tugatechlabDC

## Contribuição

Reporta problemas em [Issues](https://github.com/mainuan/mainuan-drivers/issues)
e envia alterações através de *pull request* para o ramo `main`. Todas as PR têm de passar
nas verificações de [CI](https://github.com/mainuan/mainuan-drivers/actions/workflows/ci.yml),
que têm de estar todas verdes (a passar). Regista qualquer alteração visível em
[CHANGELOG.md](CHANGELOG.md).

