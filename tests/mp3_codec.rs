#![cfg(feature = "specialist-bs")]

use candle_roformer::wav;
use rusty_mp3::error::Error as Mp3Error;
use rusty_mp3::{Mp3Encoder, Mp3EncoderConfig};
use std::io::Write;
use std::time::{SystemTime, UNIX_EPOCH};

#[test]
fn synthetic_stereo_mp3_round_trip_without_model() {
    let rate = 44_100u32;
    let frames = 8_820usize;
    let mut pcm = Vec::with_capacity(frames * 2);
    for frame in 0..frames {
        let value = (2.0 * std::f32::consts::PI * 440.0 * frame as f32 / rate as f32).sin() * 0.2;
        pcm.extend_from_slice(&[value, value]);
    }
    let mut encoder = Mp3Encoder::new(Mp3EncoderConfig {
        bitrate_kbps: 320,
        vbr_quality: None,
    });
    encoder.push_pcm_f32(&pcm, 2, rate).unwrap();
    encoder.finish();

    let nonce = SystemTime::now().duration_since(UNIX_EPOCH).unwrap().as_nanos();
    let path = std::env::temp_dir().join(format!("stem-codec-{}-{nonce}.mp3", std::process::id()));
    let mut file = std::fs::File::create(&path).unwrap();
    loop {
        match encoder.next_packet() {
            Ok(packet) => file.write_all(&packet).unwrap(),
            Err(Mp3Error::Eof) => break,
            Err(Mp3Error::Again) => continue,
            Err(error) => panic!("MP3 encode: {error:?}"),
        }
    }
    file.flush().unwrap();
    drop(file);

    let decoded = wav::read_audio(&path).unwrap();
    assert_eq!(decoded.channels, 2);
    assert_eq!(decoded.sample_rate, rate);
    assert!(decoded.planar.len() / 2 >= frames);
    assert!(decoded.planar.iter().all(|sample| sample.is_finite()));
    let rms = (decoded.planar.iter().map(|sample| f64::from(*sample).powi(2)).sum::<f64>()
        / decoded.planar.len() as f64)
        .sqrt();
    assert!(rms > 0.05, "decoded audio unexpectedly quiet: {rms}");
}
