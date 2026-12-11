#!/usr/bin/python3
"""Mainuan Drivers: the part that needs administrator rights.

Run through pkexec only (`pkexec python3 helper.py <action> <args>`). It accepts a closed list of actions and
checks every argument again, so authorization cannot be used to run anything else. Output goes to stdout.
"""
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

PKG_RE = re.compile(r"^[a-z0-9][a-z0-9+.\-]{0,99}$")
IDENT_RE = re.compile(r"^[A-Za-z0-9_\-]{1,40}$")

NVIDIA_REPO_PACKAGES = ("nvidia-driver", "nvidia-tesla-470-driver", "nvidia-legacy-390xx-driver",
                        "nvidia-legacy-340xx-driver")
NVIDIA_CUDA_BRANCHES = ("580", "620")
PRIME_PROFILES = ("nvidia", "intel", "amd", "on-demand")

VENDOR_ITEMS = {
    "oneapi-dpcpp": ["intel-oneapi-compiler-dpcpp-cpp"],
    "oneapi-mkl": ["intel-oneapi-mkl-devel"],
    "oneapi-vtune": ["intel-oneapi-vtune"],
    "oneapi-base": ["intel-oneapi-base-toolkit"],
    "cuda-toolkit": ["cuda-toolkit"],
    "openrgb": ["openrgb"],
    "facetimehd": ["facetimehd-dkms"],
}

FACETIMEHD_COMMIT = "6dc8cd85e87993ff21cb01eb333ff42afb058551"
FACETIMEHD_FIRMWARE_COMMIT = "60ee21228d9ca00a7bd84fdaefaff00a81f1db91"

ENV = dict(os.environ, DEBIAN_FRONTEND="noninteractive", PATH="/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin")


def fail(msg: str, code: int = 2):
    print(msg, file=sys.stderr, flush=True)
    sys.exit(code)


def run_script(script: str) -> int:
    with tempfile.NamedTemporaryFile("w", suffix=".sh", delete=False) as fh:
        fh.write(script)
        path = fh.name
    try:
        return subprocess.call(["bash", path], env=ENV, stdin=subprocess.DEVNULL)
    finally:
        os.unlink(path)


def apt(args) -> int:
    return subprocess.call(["apt-get", "-q=0", *args], env=ENV, stdin=subprocess.DEVNULL)


# --------------------------------------------------------------------- shell building blocks

BOOT_FUNCTIONS = r"""
mainuan_bootloader() {
    if dpkg-query -W -f='${Status}' systemd-boot 2>/dev/null | grep -q "install ok installed"; then
        for esp in /boot/efi /efi /boot; do
            if [ -d "$esp/loader" ]; then echo systemd-boot; return; fi
        done
    fi
    echo grub
}
mainuan_kernel_cmdline() {
    if [ ! -s /etc/kernel/cmdline ]; then
        mkdir -p /etc/kernel
        sed -e 's/BOOT_IMAGE=[^ ]* *//' -e 's/initrd=[^ ]* *//g' /proc/cmdline > /etc/kernel/cmdline
    fi
}
mainuan_cmdline_add() {
    local param="$1"
    case "$(mainuan_bootloader)" in
        grub)
            if ! grep -qF -- "$param" /etc/default/grub; then
                sed -i "s|GRUB_CMDLINE_LINUX_DEFAULT=\"\([^\"]*\)\"|GRUB_CMDLINE_LINUX_DEFAULT=\"\1 $param\"|" /etc/default/grub
            fi ;;
        *)
            mainuan_kernel_cmdline
            if ! grep -qF -- "$param" /etc/kernel/cmdline; then sed -i "s|\$| $param|" /etc/kernel/cmdline; fi ;;
    esac
}
mainuan_cmdline_remove() {
    local param="$1" file=/etc/default/grub
    [ "$(mainuan_bootloader)" = grub ] || file=/etc/kernel/cmdline
    [ -f "$file" ] && sed -i "s| $param||g" "$file"
    return 0
}
mainuan_boot_update() {
    case "$(mainuan_bootloader)" in
        systemd-boot)
            echo "Updating the boot entries..."
            for image in /boot/vmlinuz-*; do
                [ -e "$image" ] || continue
                version="${image#/boot/vmlinuz-}"
                if [ -f "/boot/initrd.img-$version" ]; then kernel-install add "$version" "$image" "/boot/initrd.img-$version"
                else kernel-install add "$version" "$image"; fi
            done ;;
        *)
            echo "Updating the boot menu..."
            if [ -x /usr/sbin/update-grub ]; then /usr/sbin/update-grub; else update-grub; fi ;;
    esac
}
"""

LLVM_TOOLCHAIN = r"""
if grep -q "CONFIG_CC_IS_CLANG=y" "/boot/config-$(uname -r)" 2>/dev/null; then
    echo "The running kernel was built with LLVM/Clang: installing the toolchain DKMS needs..."
    apt-get install -y clang lld llvm
fi
"""

DKMS_CLEAN = r"""
echo "Removing NVIDIA DKMS modules from all kernels..."
for entry in $(dkms status | grep -i nvidia | awk -F'[:,]' '{print $1"/"$2}' | tr -d ' '); do
    dkms remove --force "$entry" --all 2>/dev/null || true
done
for kver in $(ls /lib/modules/); do
    rm -f /lib/modules/$kver/updates/dkms/nvidia*.ko*
    depmod -a "$kver" 2>/dev/null || true
done
rm -rf /var/lib/dkms/nvidia*
"""

HEADERS = r"""
apt-get install -y dkms build-essential
apt-get install -y linux-headers-$(uname -r) || true
@LLVM@
if [ ! -e "/lib/modules/$(uname -r)/build/Makefile" ]; then
    echo "Kernel build tree missing or broken, reinstalling headers..."
    apt-get install -y --reinstall linux-headers-$(uname -r) || true
fi
if [ ! -e "/lib/modules/$(uname -r)/build/Makefile" ]; then
    echo "ERROR: no usable kernel build tree for $(uname -r)."
    echo "DKMS cannot build the NVIDIA module, so the driver is NOT installed."
    exit 1
fi
""".replace("@LLVM@", LLVM_TOOLCHAIN)

FINISH_NVIDIA = r"""
echo "Rebuilding NVIDIA DKMS modules..."
dkms autoinstall || true
if ! dkms status | grep -qi "nvidia.*installed"; then
    echo "WARNING: the NVIDIA DKMS module did not build. Run 'dkms autoinstall' before restarting."
fi
if command -v dracut >/dev/null 2>&1; then
    mkdir -p /etc/dracut.conf.d
    echo 'omit_drivers+=" nouveau "' > /etc/dracut.conf.d/blacklist-nouveau.conf
    rm -f /etc/dracut.conf.d/nvidia.conf
fi
update-initramfs -u -k all
echo "Adding nvidia-drm.modeset=1 to the kernel command line..."
mainuan_cmdline_add nvidia-drm.modeset=1
mainuan_boot_update
"""

# The patches only touch module sources that need them (same checks as the original scripts).
PATCH_SCRIPT = r"""
for NVIDIA_SRC in /usr/src/nvidia-*/; do
  for NV_SUB in '' 'kernel-open/'; do
    NV_ROOT="${NVIDIA_SRC}${NV_SUB}"
    NV_MMAP="${NV_ROOT}nvidia/nv-mmap.c"
    if [ -f "$NV_MMAP" ] && ! grep -q 'VM_REFCNT_EXCLUDE_READERS_FLAG' "$NV_MMAP" && grep -q 'VMA_LOCK_OFFSET' "$NV_MMAP"; then
        echo "Applying NVIDIA VMA lock patch to ${NV_ROOT}..."
        patch --fuzz=5 -p1 -d "$NV_ROOT" < "$PATCH_DIR/mmap.patch" || echo "Warning: VMA patch failed for ${NV_ROOT}."
    fi
    NV_OSIF="${NV_ROOT}nvidia/os-interface.c"
    if [ -f "$NV_OSIF" ]; then
        if ! grep -q '#include <linux/string.h>' "$NV_OSIF"; then
            echo "Applying NVIDIA string.h patch to ${NV_ROOT}..."
            patch --fuzz=5 -p1 -d "$NV_ROOT" < "$PATCH_DIR/string.patch" || echo "Warning: string.h patch failed."
        fi
        if grep -q 'NV_USE_DMEM_CGROUP_API' "$NV_OSIF" && ! grep -q 'dmem_cgroup_register_region(&init' "$NV_OSIF" \
           && grep -q 'dmem_cgroup_register_region(size' "$NV_OSIF"; then
            echo "Applying NVIDIA dmem cgroup patch to ${NV_ROOT}..."
            patch --fuzz=5 -p1 -d "$NV_ROOT" < "$PATCH_DIR/dmem.patch" || echo "Warning: dmem patch failed."
        fi
    fi
    NV_LINUXH="${NV_ROOT}common/inc/nv-linux.h"
    if [ -f "$NV_LINUXH" ] && [ -f "$NV_OSIF" ] \
       && grep -q '^#include <linux/of_gpio.h>' "$NV_LINUXH" && ! grep -q '__has_include(<linux/of_gpio.h>)' "$NV_LINUXH" \
       && grep -q 'strncpy(buf, current->comm, len - 1)' "$NV_OSIF"; then
        if grep -q 'NV_LINUX_OF_GPIO_H_PRESENT' "$NV_LINUXH"; then P="$PATCH_DIR/c550.patch"; N=550
        elif [ -f "${NV_ROOT}nvidia-uvm/uvm_hmm.c" ]; then P="$PATCH_DIR/c590.patch"; N=590
        else P=""; N=""; fi
        if [ -n "$P" ]; then
            if patch --fuzz=5 -p1 -d "$NV_ROOT" --dry-run < "$P" > /dev/null 2>&1; then
                echo "Applying NVIDIA $N compatibility patch to ${NV_ROOT}..."
                patch --fuzz=5 -p1 -d "$NV_ROOT" < "$P" || echo "Warning: compatibility patch failed."
            else
                echo "Warning: the NVIDIA $N compatibility patch does not apply cleanly to ${NV_ROOT}."
            fi
        fi
    fi
  done
done
"""


def with_patches(script: str) -> int:
    from nvidia_patches import PATCHES
    with tempfile.TemporaryDirectory() as tmp:
        names = {"mmap.patch": "nv_mmap_vma_lock_patch", "string.patch": "nv_string_h_patch",
                 "dmem.patch": "nv_dmem_cgroup_init_patch", "c550.patch": "nv_550_kernel72_compat_patch",
                 "c590.patch": "nv_590_kernel72_compat_patch"}
        for fname, key in names.items():
            with open(os.path.join(tmp, fname), "w", encoding="utf-8") as fh:
                fh.write(PATCHES[key])
        return run_script(script.replace("@PATCH_DIR@", tmp))


def nvidia_repo_script(package: str) -> str:
    return """set -e
export PATCH_DIR=@PATCH_DIR@
""" + BOOT_FUNCTIONS + f"""
echo "Installing the NVIDIA driver from the repository..."
apt-get update -q || true
{DKMS_CLEAN}
echo "Removing existing NVIDIA packages to prevent conflicts..."
apt-get purge -y 'nvidia-driver*' 'nvidia-kernel*' 'libnvidia*' 'nvidia-modprobe' 'nvidia-settings' 'nvidia-smi' 'nvidia-opencl*' 'nvidia-cuda*' 'cuda-drivers*' 'xserver-xorg-video-nvidia*' 2>/dev/null || true
{HEADERS}
apt-get install -y {package} nvidia-smi nvidia-settings nvidia-modprobe libglu1-mesa || echo "First attempt failed (the DKMS build runs before the patch); patching the sources and retrying..."
echo "Applying NVIDIA DKMS compatibility patches where needed..."
{PATCH_SCRIPT}
dpkg --configure -a
apt-get install -y {package} nvidia-smi nvidia-settings nvidia-modprobe libglu1-mesa
{FINISH_NVIDIA}
echo "=== Installation completed ==="
echo "NVIDIA driver installed. Restart the computer to apply the changes."
"""


def nvidia_cuda_script(version: str) -> str:
    distro = "debian12" if version == "580" else "debian13"
    install = f"apt-get install -y nvidia-driver-pinning-{version}\n"
    install += "apt-get install -y --allow-downgrades cuda-drivers-580" if version == "580" else \
        "apt-get install -y nvidia-open"
    return """set -e
export PATCH_DIR=@PATCH_DIR@
""" + BOOT_FUNCTIONS + f"""
echo "=== NVIDIA {version} - official NVIDIA repository ({distro}) ==="
echo "[1/6] Removing existing NVIDIA/CUDA packages..."
{DKMS_CLEAN}
rm -f /etc/dracut.conf.d/nvidia.conf /etc/dracut.conf.d/blacklist-nouveau.conf /etc/apt/apt.conf.d/99nvidia-sha1-exception
apt-get purge -y 'nvidia*' 'cuda*' 'libnvidia*' 2>/dev/null || true
apt-get -f install -y 2>/dev/null || true
echo "[2/6] Installing kernel headers and DKMS build dependencies..."
{HEADERS}
echo "[3/6] Setting up the NVIDIA repository ({distro})..."
TEMP_DIR=$(mktemp -d)
trap 'rm -rf "$TEMP_DIR"; apt-get purge -y cuda-keyring >/dev/null 2>&1 || true; rm -f /etc/apt/sources.list.d/cuda-{distro}-x86_64.list' EXIT
wget -q -O "$TEMP_DIR/cuda-keyring.deb" https://developer.download.nvidia.com/compute/cuda/repos/{distro}/x86_64/cuda-keyring_1.1-1_all.deb
if [ ! -s "$TEMP_DIR/cuda-keyring.deb" ]; then echo "ERROR: Failed to download the NVIDIA repository key."; exit 1; fi
dpkg -i "$TEMP_DIR/cuda-keyring.deb"
echo "[4/6] Installing NVIDIA driver {version}..."
apt-get update -q
{install} || echo "First attempt failed (the DKMS build runs before the patch); patching the sources and retrying..."
{PATCH_SCRIPT}
dpkg --configure -a
{install}
apt-get purge -y cuda-keyring || true
rm -f /etc/apt/sources.list.d/cuda-{distro}-x86_64.list
apt-get update -q || true
echo "[5/6] Configuring the boot files..."
{FINISH_NVIDIA}
echo "[6/6] Done."
echo "NVIDIA driver {version} installed. Restart the computer to apply the changes."
"""


def nvidia_remove_script() -> str:
    return BOOT_FUNCTIONS + r"""
echo "=== Removing all NVIDIA drivers ==="
echo "[0/7] Removing NVIDIA DKMS modules from all kernels..."
""" + DKMS_CLEAN + r"""
echo "[1/7] Fixing any interrupted package state..."
dpkg --configure -a 2>/dev/null || true
echo "[2/7] Removing NVIDIA and CUDA packages..."
NVIDIA_PKGS=$(dpkg -l | grep -iE '^[a-z]+[[:space:]]+(nvidia|libnvidia|cuda)' | awk '{print $2}' | tr '\n' ' ')
if [ -n "$NVIDIA_PKGS" ]; then
    apt-get purge -y $NVIDIA_PKGS 2>/dev/null || dpkg --purge --force-depends $NVIDIA_PKGS
else
    echo "No NVIDIA/CUDA packages found."
fi
echo "[3/7] Removing NVIDIA repository sources..."
rm -f /etc/apt/sources.list.d/cuda-*.list /etc/apt/sources.list.d/nvidia*.list /usr/share/keyrings/cuda-*.gpg /usr/share/keyrings/nvidia*.gpg
apt-get update -q || true
echo "[4/7] Removing NVIDIA boot configuration..."
rm -f /etc/dracut.conf.d/nvidia.conf /etc/dracut.conf.d/blacklist-nouveau.conf /etc/apt/apt.conf.d/99nvidia-sha1-exception
echo "[5/7] Regenerating initramfs..."
update-initramfs -u -k all || true
echo "[6/7] Removing nvidia-drm.modeset=1 from the kernel command line..."
mainuan_cmdline_remove nvidia-drm.modeset=1
mainuan_boot_update || true
echo "[7/7] Done. Restart the computer before installing a new driver version."
"""


def vendor_script(item: str) -> str:
    pkgs = " ".join(VENDOR_ITEMS[item])
    if item == "facetimehd":
        return r"""set -e
export DEBIAN_FRONTEND=noninteractive
echo "=== FaceTime HD camera (community driver) ==="
apt-get install -y dkms build-essential git curl xz-utils ca-certificates
apt-get install -y linux-headers-$(uname -r) || true
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT
fetch_commit() {
    mkdir -p "$WORK/$1"
    git -C "$WORK/$1" init -q
    git -C "$WORK/$1" fetch -q --depth 1 "$2" "$3"
    git -C "$WORK/$1" checkout -q FETCH_HEAD
    if [ "$(git -C "$WORK/$1" rev-parse HEAD)" != "$3" ]; then echo "ERROR: $1 is not the expected commit."; exit 1; fi
}
echo "Downloading the driver sources..."
fetch_commit driver https://github.com/patjak/facetimehd @C1@
fetch_commit firmware https://github.com/patjak/facetimehd-firmware @C2@
echo "Downloading the camera firmware and checking it..."
bash "$WORK/firmware/facetimehd-firmware-install.sh"
if [ ! -s /usr/lib/firmware/facetimehd/firmware.bin ] && [ ! -s /lib/firmware/facetimehd/firmware.bin ]; then
    echo "ERROR: the camera firmware was not installed."; exit 1
fi
VERSION=$(sed -n 's/^PACKAGE_VERSION=//p' "$WORK/driver/dkms.conf" | tr -d '"')
[ -n "$VERSION" ] || { echo "ERROR: could not read the driver version."; exit 1; }
PKG="$WORK/pkg"; SRC="$PKG/usr/src/facetimehd-$VERSION"
mkdir -p "$PKG/DEBIAN" "$SRC" "$PKG/usr/lib/modprobe.d"
cp -a "$WORK/driver/." "$SRC/"; rm -rf "$SRC/.git"
printf 'blacklist bdc_pci\n' > "$PKG/usr/lib/modprobe.d/facetimehd.conf"
cat > "$PKG/DEBIAN/control" <<CONTROL
Package: facetimehd-dkms
Version: $VERSION+git@C3@
Section: kernel
Priority: optional
Architecture: all
Depends: dkms
Maintainer: Mainuan Drivers <noreply@mainuan.invalid>
Description: FaceTime HD (Broadcom 1570) camera driver, DKMS source
 Community driver of the PCIe webcam of recent MacBooks, built locally by Mainuan Drivers.
CONTROL
cat > "$PKG/DEBIAN/postinst" <<POSTINST
#!/bin/sh
set -e
if [ "\$1" = configure ]; then dkms add -m facetimehd -v $VERSION > /dev/null 2>&1 || true; fi
POSTINST
cat > "$PKG/DEBIAN/prerm" <<PRERM
#!/bin/sh
set -e
if [ "\$1" = remove ]; then dkms remove -m facetimehd -v $VERSION --all > /dev/null 2>&1 || true; fi
PRERM
cat > "$PKG/DEBIAN/postrm" <<POSTRM
#!/bin/sh
set -e
if [ "\$1" = remove ] || [ "\$1" = purge ]; then rm -rf /usr/lib/firmware/facetimehd /lib/firmware/facetimehd; fi
POSTRM
chmod 755 "$PKG/DEBIAN/postinst" "$PKG/DEBIAN/prerm" "$PKG/DEBIAN/postrm"
dpkg-deb --root-owner-group --build "$PKG" "$WORK/facetimehd-dkms.deb"
apt-get install -y --no-remove "$WORK/facetimehd-dkms.deb"
echo "Building the module for the running kernel..."
if ! dkms install -m facetimehd -v "$VERSION" -k "$(uname -r)"; then
    echo "ERROR: the module did not build for $(uname -r)."
    apt-get remove -y facetimehd-dkms || true
    exit 1
fi
modprobe -r bdc_pci 2> /dev/null || true
modprobe facetimehd || echo "The module could not be loaded now; restart the computer."
echo "FaceTime HD camera driver installed."
""".replace("@C1@", FACETIMEHD_COMMIT).replace("@C2@", FACETIMEHD_FIRMWARE_COMMIT).replace("@C3@", FACETIMEHD_COMMIT[:7])
    if item == "openrgb":
        return f"""export DEBIAN_FRONTEND=noninteractive
echo "Installing OpenRGB..."
apt-get install -y {pkgs}
echo "Installing the udev rules..."
mkdir -p /etc/udev/rules.d
openrgb --print-udev-rules > /etc/udev/rules.d/60-openrgb.rules.new
if [ ! -s /etc/udev/rules.d/60-openrgb.rules.new ]; then
    rm -f /etc/udev/rules.d/60-openrgb.rules.new
    echo "ERROR: OpenRGB did not generate its udev rules."; exit 1
fi
mv /etc/udev/rules.d/60-openrgb.rules.new /etc/udev/rules.d/60-openrgb.rules
echo i2c-dev > /etc/modules-load.d/mainuan-openrgb.conf
modprobe i2c-dev || true
udevadm control --reload-rules
udevadm trigger
echo "OpenRGB installed with its udev rules."
"""
    if item == "cuda-toolkit":
        return f"""set -e
echo "=== CUDA Toolkit from the official NVIDIA repository ==="
TEMP_DIR=$(mktemp -d)
trap 'rm -rf "$TEMP_DIR"; apt-get purge -y cuda-keyring >/dev/null 2>&1 || true; rm -f /etc/apt/sources.list.d/cuda-debian13-x86_64.list; apt-get update -q || true' EXIT
wget -q -O "$TEMP_DIR/cuda-keyring.deb" https://developer.download.nvidia.com/compute/cuda/repos/debian13/x86_64/cuda-keyring_1.1-1_all.deb
[ -s "$TEMP_DIR/cuda-keyring.deb" ] || {{ echo "ERROR: Failed to download the repository key."; exit 1; }}
dpkg -i "$TEMP_DIR/cuda-keyring.deb"
apt-get update -q
apt-get install -y --no-remove {pkgs}
"""
    return f"""set -e
echo "=== Intel oneAPI from the official Intel repository ==="
KEY=/usr/share/keyrings/oneapi-archive-keyring.asc
LIST=/etc/apt/sources.list.d/oneAPI.list
trap 'rm -f "$LIST" "$KEY"; apt-get update -q || true' EXIT
wget -q -O "$KEY" https://apt.repos.intel.com/intel-gpg-keys/GPG-PUB-KEY-INTEL-SW-PRODUCTS.PUB
[ -s "$KEY" ] || {{ echo "ERROR: Failed to download the Intel signing key."; exit 1; }}
echo "deb [signed-by=$KEY] https://apt.repos.intel.com/oneapi all main" > "$LIST"
apt-get update -q
apt-get install -y --no-remove {pkgs}
"""


ONEAPI_REMOVE = r"""set -e
echo "=== Removing Intel oneAPI ==="
apt-get purge -y 'intel-basekit*' 'intel-oneapi-*' 2>/dev/null || true
rm -f /etc/apt/sources.list.d/intel-oneapi.list /etc/apt/keyrings/intel-oneapi.gpg /etc/apt/preferences.d/intel-oneapi-pin-600
apt-get update -q || true
echo "Intel oneAPI removed."
"""

ONEAPI_INSTALL = r"""set -e
echo "=== Intel oneAPI Base Toolkit ==="
echo "[1/3] Setting up the Intel repository..."
mkdir -p /etc/apt/keyrings
apt-get install -y curl gpg ca-certificates
curl -fsSL https://apt.repos.intel.com/intel-gpg-keys/GPG-PUB-KEY-INTEL-SW-PRODUCTS.PUB | gpg --dearmor --yes -o /etc/apt/keyrings/intel-oneapi.gpg
echo "deb [arch=amd64 signed-by=/etc/apt/keyrings/intel-oneapi.gpg] https://apt.repos.intel.com/oneapi all main" > /etc/apt/sources.list.d/intel-oneapi.list
cat > /etc/apt/preferences.d/intel-oneapi-pin-600 <<'PINEOF'
Package: *
Pin: release o=Intel Corporation
Pin-Priority: 600
PINEOF
echo "[2/3] Updating package lists..."
apt-get update -q
echo "[3/3] Installing the toolkit..."
apt-get install -y intel-oneapi-toolkit
echo "Done. Run 'source /opt/intel/oneapi/setvars.sh' to activate the environment."
"""

CUDA12_INSTALL = r"""set -e
echo "=== CUDA 12 Toolkit ==="
TEMP_DIR=$(mktemp -d)
trap 'rm -rf "$TEMP_DIR"; apt-get purge -y cuda-keyring >/dev/null 2>&1 || true; rm -f /etc/apt/sources.list.d/cuda-debian12-x86_64.list; apt-get update -q || true' EXIT
echo "[1/3] Setting up the NVIDIA repository..."
wget -q -O "$TEMP_DIR/cuda-keyring.deb" https://developer.download.nvidia.com/compute/cuda/repos/debian12/x86_64/cuda-keyring_1.1-1_all.deb
[ -s "$TEMP_DIR/cuda-keyring.deb" ] || { echo "ERROR: Failed to download the repository key."; exit 1; }
dpkg -i "$TEMP_DIR/cuda-keyring.deb"
echo "[2/3] Updating package lists..."
apt-get update -q
echo "[3/3] Installing the CUDA 12 toolkit..."
apt-get install -y cuda-toolkit-12
echo "Done. Run 'nvcc --version' to verify."
"""

CUDA12_REMOVE = r"""set -e
echo "=== Removing the CUDA 12 Toolkit ==="
apt-get purge -y 'cuda-toolkit-12*' 'cuda-compiler-12*' 'cuda-libraries-12*' 'cuda-tools-12*' 'cuda-documentation-12*' 'cuda-nvml-dev-12*' 2>/dev/null || true
rm -f /etc/apt/sources.list.d/cuda-debian12-x86_64.list
apt-get update -q || true
echo "CUDA 12 Toolkit removed."
"""


def rocm_install(mode: str) -> str:
    pkg, label = ("rocm-opencl-runtime", "ROCm OpenCL") if mode == "opencl" else ("rocm", "ROCm Full Suite")
    return f"""set -e
echo "=== AMD {label} ==="
echo "[1/5] Removing any leftover ROCm repository..."
rm -f /etc/apt/sources.list.d/rocm.list /etc/apt/keyrings/rocm.gpg /etc/apt/preferences.d/rocm-pin-600
echo "[2/5] Setting up the AMD ROCm repository..."
mkdir -p /etc/apt/keyrings
apt-get install -y curl gpg ca-certificates
curl -fsSL https://repo.radeon.com/rocm/rocm.gpg.key | gpg --dearmor --yes -o /etc/apt/keyrings/rocm.gpg
echo "deb [arch=amd64 signed-by=/etc/apt/keyrings/rocm.gpg] https://repo.radeon.com/rocm/apt/latest noble main" > /etc/apt/sources.list.d/rocm.list
cat > /etc/apt/preferences.d/rocm-pin-600 <<'PINEOF'
Package: *
Pin: release o=repo.radeon.com
Pin-Priority: 600
PINEOF
echo "[3/5] Updating package lists..."
apt-get update -q
echo "[4/5] Installing {label}..."
apt-get install -y {pkg}
echo "[5/5] Adding the user to the render and video groups..."
REAL_USER=$(getent passwd "${{PKEXEC_UID:-0}}" | cut -d: -f1)
if [ -n "$REAL_USER" ] && [ "$REAL_USER" != root ]; then usermod -aG render,video "$REAL_USER"; fi
echo "ROCm installed. Restart your session to apply the group membership."
"""


ROCM_REMOVE = r"""set -e
echo "=== Removing ROCm ==="
apt-get purge -y 'rocm*' 'hip*' 'hsa*' 'comgr*' 'rocblas*' 'rocsolver*' 2>/dev/null || true
rm -f /etc/apt/sources.list.d/rocm.list /etc/apt/keyrings/rocm.gpg /etc/apt/preferences.d/rocm-pin-600
apt-get update -q || true
echo "ROCm removed."
"""

VBOX_INSTALL = r"""set -e
echo "=== VirtualBox Guest Additions ==="
apt-get update -q || true
apt-get install -y build-essential dkms linux-headers-$(uname -r)
""" + LLVM_TOOLCHAIN + r"""
apt-get install -y virtualbox-guest-utils virtualbox-guest-x11 virtualbox-guest-dkms
echo "Guest Additions installed. Restart the computer to apply the changes."
"""

VBOX_REMOVE = r"""
UNINSTALLER=$(ls -d /opt/VBoxGuestAdditions-*/uninstall.sh 2>/dev/null | head -1)
if [ -n "$UNINSTALLER" ] && [ -x "$UNINSTALLER" ]; then
    echo "Running the Guest Additions uninstaller..."
    "$UNINSTALLER" || true
elif command -v rcvboxadd >/dev/null 2>&1; then
    rcvboxadd cleanup || true
fi
apt-get purge -y virtualbox-guest-utils virtualbox-guest-x11 virtualbox-guest-dkms 2>/dev/null || true
echo "Guest Additions removed."
"""


def prime_script(profile: str) -> str:
    if profile == "on-demand":
        return r"""echo "=== Configuring PRIME render offload ==="
if command -v prime-select >/dev/null 2>&1; then prime-select on-demand 2>/dev/null || true; fi
rm -f /etc/X11/xorg.conf.d/10-nvidia-prime.conf /etc/X11/xorg.conf /etc/environment.d/10-nvidia-primary.conf
rm -f /etc/udev/rules.d/61-nvidia-prime.rules /etc/udev/rules.d/61-gdm-nvidia.rules
cat > /usr/local/bin/prime-run << 'PRIMERUN'
#!/bin/bash
export __NV_PRIME_RENDER_OFFLOAD=1
export __NV_PRIME_RENDER_OFFLOAD_PROVIDER=NVIDIA-G0
export __GLX_VENDOR_LIBRARY_NAME=nvidia
export __VK_LAYER_NV_optimus=NVIDIA_only
export __EGL_VENDOR_LIBRARY_FILENAMES=/usr/share/glvnd/egl_vendor.d/10_nvidia.json
export GBM_BACKEND=nvidia-drm
exec "$@"
PRIMERUN
chmod +x /usr/local/bin/prime-run
echo "PRIME render offload configured. Use 'prime-run <command>' to run an app on the NVIDIA GPU."
"""
    if profile == "nvidia":
        return BOOT_FUNCTIONS + r"""echo "=== Configuring NVIDIA as the primary GPU ==="
if command -v prime-select >/dev/null 2>&1; then prime-select nvidia 2>/dev/null || true; fi
mainuan_cmdline_add nvidia-drm.modeset=1
mainuan_boot_update || true
mkdir -p /etc/environment.d /etc/X11/xorg.conf.d
cat > /etc/environment.d/10-nvidia-primary.conf << 'ENVCONF'
__EGL_VENDOR_LIBRARY_FILENAMES=/usr/share/glvnd/egl_vendor.d/10_nvidia.json
__GLX_VENDOR_LIBRARY_NAME=nvidia
ENVCONF
cat > /etc/X11/xorg.conf.d/10-nvidia-prime.conf << 'XORGCONF'
Section "OutputClass"
    Identifier "nvidia"
    MatchDriver "nvidia-drm"
    Driver "nvidia"
    Option "AllowEmptyInitialConfiguration"
    Option "PrimaryGPU" "yes"
    ModulePath "/usr/lib/x86_64-linux-gnu/nvidia/xorg"
EndSection
XORGCONF
echo "NVIDIA configured as the primary GPU. Restart the computer to apply the changes."
"""
    return f"""echo "=== Configuring the integrated GPU ({profile}) ==="
if command -v prime-select >/dev/null 2>&1; then prime-select {profile} 2>/dev/null || true; fi
rm -f /etc/X11/xorg.conf.d/10-nvidia-prime.conf /etc/environment.d/10-nvidia-primary.conf
echo "Integrated GPU mode configured. Restart the computer to apply the changes."
"""


# --------------------------------------------------------------------- dispatcher

def packages(args):
    if not args or not all(PKG_RE.match(a) for a in args):
        fail("Invalid package list")
    return list(args)


def main(argv) -> int:
    if len(argv) < 2:
        fail("Missing action")
    action, rest = argv[1], argv[2:]
    if action == "apt-install":
        pk = packages(rest)
        apt(["update"])
        return apt(["install", "-y", "--no-remove", *pk])
    if action == "apt-remove":
        return apt(["remove", "-y", *packages(rest)])
    if action == "nvidia-install-repo" and len(rest) == 1 and rest[0] in NVIDIA_REPO_PACKAGES:
        return with_patches(nvidia_repo_script(rest[0]))
    if action == "nvidia-install-cuda" and len(rest) == 1 and rest[0] in NVIDIA_CUDA_BRANCHES:
        return with_patches(nvidia_cuda_script(rest[0]))
    if action == "nvidia-remove" and not rest:
        return run_script(nvidia_remove_script())
    if action == "vendor-install" and len(rest) == 1 and rest[0] in VENDOR_ITEMS:
        return run_script(vendor_script(rest[0]))
    if action == "oneapi-install" and not rest:
        return run_script(ONEAPI_INSTALL)
    if action == "oneapi-remove" and not rest:
        return run_script(ONEAPI_REMOVE)
    if action == "cuda12-install" and not rest:
        return run_script(CUDA12_INSTALL)
    if action == "cuda12-remove" and not rest:
        return run_script(CUDA12_REMOVE)
    if action == "rocm-install" and len(rest) == 1 and rest[0] in ("opencl", "full"):
        return run_script(rocm_install(rest[0]))
    if action == "rocm-remove" and not rest:
        return run_script(ROCM_REMOVE)
    if action == "vbox-install" and not rest:
        return run_script(VBOX_INSTALL)
    if action == "vbox-remove" and not rest:
        return run_script(VBOX_REMOVE)
    if action == "prime-install" and not rest:
        return apt(["install", "-y", "nvidia-prime"])
    if action == "prime-set" and len(rest) == 1 and rest[0] in PRIME_PROFILES:
        return run_script(prime_script(rest[0]))
    if action == "wifi-repair" and len(rest) == 2 and all(r == "-" or IDENT_RE.match(r) for r in rest):
        iface = "" if rest[0] == "-" else rest[0]
        drv = rest[1]
        if drv == "-":
            fail("Invalid driver name")
        return run_script(f"""IFACE="{iface}"
[ -n "$IFACE" ] && ip link set "$IFACE" down 2>/dev/null || true
modprobe -r {drv} 2>/dev/null || true
sleep 1
modprobe {drv}
systemctl restart NetworkManager
echo "Wi-Fi repair completed. Driver: {drv}"
""")
    fail("Invalid action or arguments")
    return 2


if __name__ == "__main__":
    if os.geteuid() != 0 and os.environ.get("MAINUAN_DRIVERS_NO_PKEXEC") != "1":
        fail("This helper must run through pkexec", 1)
    sys.exit(main(sys.argv))
