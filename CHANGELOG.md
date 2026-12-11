# Changelog

Todas as alterações relevantes deste projeto são registadas neste ficheiro.

O formato segue o [Keep a Changelog](https://keepachangelog.com/pt-PT/1.1.0/).

## [1.1.1] - 2026-12-11
### Changed
- The "Drivers" menu is now called **Meus Drivers** (My Drivers / Mis Drivers / Mes Pilotes, depending on the language).
- The "Hardware" sub-menu is now called **Meu Hardware** (My Hardware / Mi Hardware / Mon Matériel).

## [1.1.0] - 2026-12-10
### Added
- Languages: Portuguese (Portugal), Portuguese (Brazil), Spanish, French and English.
- Automatic language detection from the system. Unsupported system languages fall back to English. There is no language selector.
- Translated launcher entry and AppStream metadata.
### Fixed
- The sidebar scroll bar no longer covers the icons or the menu names, in both the collapsed and the expanded sidebar.

## [1.0.0] - 2026-12-09
### Added
- First release.
- **Meus Drivers** menu: Hardware, NVIDIA, AMD, Intel, Wi-Fi and others, VM tools and Printers.
- **Instalar Drivers** menu with 16 categories: graphics, printers, scanners, graphics tablets, 2-in-1 laptops, labels and receipts, capture cards, gaming peripherals, Wi-Fi and Bluetooth, laptops and makers, pro audio, network, fingerprints and security, UPS, RGB and cooling, virtual machines.
- **Acerca** page with the logo, name, version and creator (David Caixinha).
- Collapsible sidebar with icons, light and dark theme following the desktop.
- Privileged operations through `pkexec` with a polkit policy and a helper that accepts only a closed list of actions.

## Author

Desenvolvido e mantido por David Caixinha

## Contribute

Para reportar erros ou pedir funcionalidades:
- **Issues**: https://github.com/mainuan/mainuan-drivers/issues
- **Discussions**: https://github.com/mainuan/mainuan-drivers/discussions
- **Email**: info@mainuanlinux.com

