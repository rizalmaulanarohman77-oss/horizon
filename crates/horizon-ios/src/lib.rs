//! Clean-room iOS entry point for Horizon (ported from Horizon-Android v1.0.1).
//!
//! Subsystem mapping from Android (`libhorizon_android.so`):
//! - `ANativeActivity_onCreate` / `android_main` -> `horizon_ios_main` called by UIKit `AppDelegate`
//! - `AAssetManager_open` -> `NSBundle.mainBundle.resourcePath` (`engine-data.zip`)
//! - `HorizonDocumentsProvider` -> iOS Sandbox `Documents/` (`UIFileSharingEnabled = true`)
//! - `wgpu` Vulkan / GLES backend -> `wgpu` Metal backend (`MTLCreateSystemDefaultDevice`)
//! - `libaaudio.so` -> CoreAudio / `AVAudioSession` via `cpal`

use std::ffi::CStr;
use std::os::raw::c_char;

/// Called from the thin Objective-C/Swift `main.m` / `AppDelegate` after `UIApplicationMain`
/// or before `winit` takes over the `UIApplication` run loop.
///
/// # Safety
/// `documents_dir` and `bundle_dir` must be valid null-terminated UTF-8 C strings.
#[no_mangle]
pub unsafe extern "C" fn horizon_ios_init_paths(
    documents_dir: *const c_char,
    bundle_dir: *const c_char,
) {
    if documents_dir.is_null() || bundle_dir.is_null() {
        return;
    }
    let docs = CStr::from_ptr(documents_dir).to_string_lossy();
    let bundle = CStr::from_ptr(bundle_dir).to_string_lossy();

    // Redirect Horizon's data & Minecraft 26.3 resource paths to iOS sandbox directories
    std::env::set_var("HORIZON_HOME", docs.as_ref());
    std::env::set_var("HORIZON_ASSETS_DIR", bundle.as_ref());
    std::env::set_var("WGPU_BACKEND", "metal");
}

#[no_mangle]
pub extern "C" fn horizon_ios_main() {
    // Invoke Horizon's winit-based client entry point here once linked in the workspace:
    // horizon_client::run_ios();
}
