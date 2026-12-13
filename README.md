# Horizon iOS Porting Kit (v1.0.1)

Hasil reverse engineering statis dari `Horizon-Android-v1.0.1-arm64-v8a.apk` beserta scaffold, mapping subsistem, aset portabel (`engine-data.zip`), dan pipeline build `.ipa` untuk iPhone/iPad (`aarch64-apple-ios`).

## Catatan Penting
- `libhorizon_android.so` (67 MB) di dalam APK adalah biner ELF ARM64 Linux/Android yang sudah di-strip, sehingga tidak dapat dijalankan langsung di iOS (iOS mewajibkan biner Mach-O `arm64-apple-ios` yang ditautkan ke Apple iOS SDK).
- Karena Horizon adalah proyek open-source Rust (`github.com/horizon-rust/horizon`), kompilasi `.ipa` yang sesungguhnya dilakukan dengan mengompilasi ulang source code Rust ke target `aarch64-apple-ios` menggunakan Xcode / macOS runner (`macos-latest` di GitHub Actions).
- Paket ini sudah menyertakan `extracted_assets/engine-data.zip`, `ios/Info.plist`, `crates/horizon-ios/`, `scripts/build_horizon_ipa.sh`, `scripts/package_ipa.py`, dan `.github/workflows/build-horizon-ipa.yml` untuk langsung menghasilkan `Horizon-iOS-v1.0.1-arm64.ipa` yang siap di-sideload via AltStore, SideStore, Sideloadly, atau TrollStore.
