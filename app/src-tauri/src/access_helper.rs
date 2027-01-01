//! The floating drag helper beside System Settings (AppKit, see
//! `native/macos/AccessHelper.m`): the app's icon to drag into the Full Disk
//! Access list. No second webview and no window of the app's own.
use std::ffi::{c_char, CString};

extern "C" {
    fn RDXAccessHelperShow(label: *const c_char, close_label: *const c_char, bundle: *const c_char);
    fn RDXAccessHelperHide();
}

/// Shows the helper. False outside an app bundle (`tauri dev`), where there is
/// nothing real to drag: the caller keeps the Finder reveal as its fallback.
#[tauri::command]
pub(crate) fn show_access_helper(label: String, close_label: String) -> bool {
    let Some(bundle) = std::env::current_exe().ok().and_then(|exe| crate::app_bundle_of(&exe)) else {
        return false;
    };
    let (Ok(label), Ok(close_label), Ok(bundle)) = (
        CString::new(label),
        CString::new(close_label),
        CString::new(bundle.to_string_lossy().into_owned()),
    ) else {
        return false;
    };
    unsafe { RDXAccessHelperShow(label.as_ptr(), close_label.as_ptr(), bundle.as_ptr()); }
    true
}

#[tauri::command]
pub(crate) fn hide_access_helper() {
    unsafe { RDXAccessHelperHide(); }
}

#[cfg(test)]
mod placement_tests {
    extern "C" {
        fn RDXAccessHelperPlacement(
            sx: f64, sy: f64, sw: f64, sh: f64, primary_height: f64,
            vx: f64, vy: f64, vw: f64, vh: f64, pw: f64, ph: f64,
            out_x: *mut f64, out_y: *mut f64,
        );
    }

    /// Settings window (top-left coordinates) and the screen's visible frame
    /// (bottom-left coordinates) on a 1000 x 800 display; the helper is 200 x 80.
    fn place(settings: (f64, f64, f64, f64)) -> (f64, f64) {
        let (mut x, mut y) = (0.0, 0.0);
        unsafe {
            RDXAccessHelperPlacement(
                settings.0, settings.1, settings.2, settings.3, 800.0,
                0.0, 0.0, 1000.0, 780.0, 200.0, 80.0, &mut x, &mut y,
            );
        }
        (x, y)
    }

    #[test]
    fn sits_to_the_right_level_with_the_middle_of_the_window() {
        // Window top 100, height 400: its middle is 300 from the top = 500 from the bottom.
        let (x, y) = place((100.0, 100.0, 500.0, 400.0));
        assert_eq!(x, 612.0);
        assert_eq!(y, 460.0);
    }

    #[test]
    fn goes_to_the_left_when_the_right_has_no_room() {
        let (x, _) = place((400.0, 100.0, 500.0, 400.0));
        assert_eq!(x, 188.0);
    }

    #[test]
    fn overlaps_the_right_edge_when_neither_side_has_room() {
        let (x, _) = place((50.0, 100.0, 900.0, 400.0));
        assert_eq!(x, 800.0);
    }

    #[test]
    fn stays_inside_the_visible_frame_vertically() {
        let (_, y) = place((100.0, 0.0, 500.0, 40.0));
        assert_eq!(y, 700.0, "clamped under the menu bar");
        let (_, y) = place((100.0, 780.0, 500.0, 40.0));
        assert_eq!(y, 0.0, "clamped above the bottom edge");
    }
}
