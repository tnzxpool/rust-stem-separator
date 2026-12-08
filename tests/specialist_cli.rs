#![cfg(feature = "specialist-bs")]

use std::process::Command;
use std::time::{SystemTime, UNIX_EPOCH};

#[test]
fn rejects_traversal_stem_before_creating_output() {
    let nonce = SystemTime::now().duration_since(UNIX_EPOCH).unwrap().as_nanos();
    let output_dir = std::env::temp_dir().join(format!("stem-specialist-invalid-{}-{nonce}", std::process::id()));
    assert!(!output_dir.exists());

    let result = Command::new(env!("CARGO_BIN_EXE_stem-specialist"))
        .args(["missing.mp3", "missing.safetensors", "missing.yaml"])
        .arg(&output_dir)
        .arg("../escape")
        .output()
        .unwrap();

    assert!(!result.status.success());
    assert!(String::from_utf8_lossy(&result.stderr).contains("STEM_ID"));
    assert!(!output_dir.exists());
}
