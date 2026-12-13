#!/usr/bin/env bash
set -euo pipefail

# Build Horizon for iOS (aarch64-apple-ios) on macOS / GitHub Actions macos-latest
# Prerequisites: Xcode + Command Line Tools, Rust + `rustup target add aarch64-apple-ios`

SDK_PATH="$(xcrun --sdk iphoneos --show-sdk-path)"
MIN_IOS="15.0"

echo "[1/4] Building Rust static library (aarch64-apple-ios)..."
cargo build --release --target aarch64-apple-ios -p horizon-ios

echo "[2/4] Compiling UIKit entry point & linking against iOS frameworks..."
mkdir -p build
clang -arch arm64   -isysroot "${SDK_PATH}"   -miphoneos-version-min="${MIN_IOS}"   -fobjc-arc   ios/main.m   target/aarch64-apple-ios/release/libhorizon_ios.a   -framework UIKit   -framework Foundation   -framework Metal   -framework QuartzCore   -framework CoreAudio   -framework AudioToolbox   -framework GameController   -framework CoreGraphics   -lc++ -lz   -o build/Horizon

echo "[3/4] Packaging Payload/Horizon.app into Horizon-iOS-v1.0.1-arm64.ipa..."
mkdir -p dist
python3 scripts/package_ipa.py   --binary build/Horizon   --app-name Horizon   --bundle-id dev.horizon.ios   --version 1.0.1   --min-ios "${MIN_IOS}"   --assets extracted_assets   --plist ios/Info.plist   --entitlements ios/Entitlements.plist   --output dist/Horizon-iOS-v1.0.1-arm64.ipa

echo "[4/4] Done: dist/Horizon-iOS-v1.0.1-arm64.ipa"
