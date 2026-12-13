#!/usr/bin/env python3
"""
Assemble a valid, installable iOS .ipa archive from a compiled arm64 Mach-O binary,
optional asset directories, and app metadata.

Works cross-platform (Linux, macOS, Windows, Termux) using only the Python standard library,
and optionally invokes `ldid` or `zsign` if installed on PATH.
"""

import argparse
import os
import plistlib
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path


def validate_macho(binary_path: Path) -> None:
    """Verify the input binary has a valid Mach-O 64-bit magic header."""
    with binary_path.open("rb") as f:
        magic = f.read(4)
    # MH_MAGIC_64 (0xfeedfacf) little-endian: cf fa ed fe, or FAT_CIGAM: be ba fe ca
    valid_magics = {b"\xcf\xfa\xed\xfe", b"\xfe\xed\xfa\xcf", b"\xca\xfe\xba\xbe", b"\xbe\xba\xfe\xca"}
    if magic not in valid_magics:
        print(
            f"[WARNING] {binary_path} does not start with a standard Mach-O 64-bit header "
            f"(got {magic.hex()}). Ensure it was compiled for aarch64-apple-ios.",
            file=sys.stderr,
        )


def build_info_plist(
    app_name: str,
    bundle_id: str,
    version: str,
    build_number: str,
    min_ios: str,
    device_family: list[int],
) -> bytes:
    """Generate a compliant binary/XML Info.plist for an iOS application bundle."""
    plist_data = {
        "CFBundleDevelopmentRegion": "en",
        "CFBundleDisplayName": app_name,
        "CFBundleExecutable": app_name,
        "CFBundleIdentifier": bundle_id,
        "CFBundleInfoDictionaryVersion": "6.0",
        "CFBundleName": app_name,
        "CFBundlePackageType": "APPL",
        "CFBundleShortVersionString": version,
        "CFBundleVersion": build_number,
        "LSRequiresIPhoneOS": True,
        "MinimumOSVersion": min_ios,
        "UIDeviceFamily": device_family,
        "UILaunchScreen": {},
        "UIRequiredDeviceCapabilities": ["arm64"],
        "UISupportedInterfaceOrientations": [
            "UIInterfaceOrientationPortrait",
            "UIInterfaceOrientationLandscapeLeft",
            "UIInterfaceOrientationLandscapeRight",
        ],
    }
    return plistlib.dumps(plist_data, fmt=plistlib.FMT_XML)


def try_adhoc_sign(app_dir: Path, entitlements: Path | None) -> None:
    """Optionally apply ad-hoc signing with ldid if available."""
    ldid_bin = shutil.which("ldid")
    if not ldid_bin:
        print("[INFO] 'ldid' not found on PATH; skipping ad-hoc pseudo-signing (AltStore/SideStore will sign on install).")
        return

    cmd = [ldid_bin]
    if entitlements and entitlements.exists():
        cmd.append(f"-S{entitlements}")
    else:
        cmd.append("-S")
    cmd.append(str(app_dir))
    subprocess.run(cmd, check=True)
    print(f"[OK] Ad-hoc signed {app_dir} using ldid.")


def create_ipa(
    binary_path: Path,
    app_name: str,
    bundle_id: str,
    version: str,
    build_number: str,
    min_ios: str,
    device_family: list[int],
    assets_dir: Path | None,
    custom_plist: Path | None,
    entitlements: Path | None,
    output_ipa: Path,
) -> None:
    if not binary_path.is_file():
        raise FileNotFoundError(f"Compiled binary not found: {binary_path}")

    validate_macho(binary_path)

    staging_root = output_ipa.parent / f".staging_{app_name}"
    if staging_root.exists():
        shutil.rmtree(staging_root)

    app_dir = staging_root / "Payload" / f"{app_name}.app"
    app_dir.mkdir(parents=True, exist_ok=True)

    # 1. Copy executable and set 0755 permissions
    dest_bin = app_dir / app_name
    shutil.copy2(binary_path, dest_bin)
    os.chmod(dest_bin, 0o755)

    # 2. Write Info.plist
    dest_plist = app_dir / "Info.plist"
    if custom_plist and custom_plist.is_file():
        shutil.copy2(custom_plist, dest_plist)
    else:
        dest_plist.write_bytes(
            build_info_plist(app_name, bundle_id, version, build_number, min_ios, device_family)
        )

    # 3. Write PkgInfo
    (app_dir / "PkgInfo").write_bytes(b"APPL????")

    # 4. Copy optional assets directory
    if assets_dir and assets_dir.is_dir():
        for item in assets_dir.iterdir():
            target = app_dir / item.name
            if item.is_dir():
                shutil.copytree(item, target)
            else:
                shutil.copy2(item, target)

    # 5. Optional ad-hoc signing
    try_adhoc_sign(app_dir, entitlements)

    # 6. Zip Payload/<AppName>.app into .ipa preserving Unix executable bits
    output_ipa.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output_ipa, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for root, dirs, files in os.walk(staging_root):
            root_path = Path(root)
            for d in sorted(dirs):
                dir_path = root_path / d
                rel_dir = dir_path.relative_to(staging_root).as_posix() + "/"
                zinfo = zipfile.ZipInfo(rel_dir)
                zinfo.create_system = 3  # Unix
                zinfo.external_attr = (0o755 << 16) | 0x10
                zf.writestr(zinfo, b"")
            for f in sorted(files):
                file_path = root_path / f
                rel_file = file_path.relative_to(staging_root).as_posix()
                zinfo = zipfile.ZipInfo(rel_file)
                zinfo.create_system = 3  # Unix
                mode = 0o755 if file_path == dest_bin else 0o644
                zinfo.external_attr = mode << 16
                zf.writestr(zinfo, file_path.read_bytes(), compress_type=zipfile.ZIP_DEFLATED)

    shutil.rmtree(staging_root)
    print(f"[SUCCESS] Packaged IPA created at: {output_ipa} ({output_ipa.stat().st_size:,} bytes)")


def main() -> None:
    parser = argparse.ArgumentParser(description="Package a compiled arm64 binary into an iOS .ipa file.")
    parser.add_argument("--binary", required=True, type=Path, help="Path to compiled arm64 Mach-O executable")
    parser.add_argument("--app-name", required=True, help="Application bundle name (e.g., MyApp)")
    parser.add_argument("--bundle-id", default="com.example.myapp", help="CFBundleIdentifier")
    parser.add_argument("--version", default="1.0.0", help="CFBundleShortVersionString")
    parser.add_argument("--build", default="1", help="CFBundleVersion")
    parser.add_argument("--min-ios", default="15.0", help="MinimumOSVersion")
    parser.add_argument(
        "--family",
        default="1,2",
        help="Comma-separated UIDeviceFamily integers (1=iPhone, 2=iPad). Default: 1,2",
    )
    parser.add_argument("--assets", type=Path, default=None, help="Optional directory of resources to bundle")
    parser.add_argument("--plist", type=Path, default=None, help="Optional custom Info.plist to use")
    parser.add_argument("--entitlements", type=Path, default=None, help="Optional entitlements.plist for ldid")
    parser.add_argument("--output", required=True, type=Path, help="Output .ipa file path")

    args = parser.parse_args()
    families = [int(x.strip()) for x in args.family.split(",") if x.strip()]
    create_ipa(
        binary_path=args.binary,
        app_name=args.app_name,
        bundle_id=args.bundle_id,
        version=args.version,
        build_number=args.build,
        min_ios=args.min_ios,
        device_family=families,
        assets_dir=args.assets,
        custom_plist=args.plist,
        entitlements=args.entitlements,
        output_ipa=args.output,
    )


if __name__ == "__main__":
    main()
