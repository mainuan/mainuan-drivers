#!/bin/sh
# Builds the .deb package into ./release
set -e
cd "$(dirname "$0")"
VERSION=$(sed -n 's/^Version: //p' pkg/DEBIAN/control)
find pkg -name __pycache__ -type d -prune -exec rm -rf {} +
chmod 755 pkg/DEBIAN/postinst pkg/DEBIAN/postrm pkg/usr/bin/mainuan-drivers pkg/usr/lib/mainuan-drivers/helper.py
mkdir -p release
dpkg-deb --root-owner-group --build pkg "release/mainuan-drivers_${VERSION}_all.deb"
echo "Built release/mainuan-drivers_${VERSION}_all.deb"
