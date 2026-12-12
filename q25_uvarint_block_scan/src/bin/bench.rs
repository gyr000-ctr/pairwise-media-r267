//! 打印变长整数块流解码的吞吐指标。
use std::time::Instant;

use q25_uvarint_block_scan::scan_blocks;

fn lcg(state: &mut u64) -> u64 {
    *state = state
        .wrapping_mul(6364136223846793005)
        .wrapping_add(1442695040888963407);
    *state
}

fn push_varint_width(body: &mut Vec<u8>, v: u64, width: usize) {
    for j in 0..width {
        let b = ((v >> (7 * j)) & 0x7f) as u8;
        if j + 1 < width {
            body.push(b | 0x80);
        } else {
            body.push(b);
        }
    }
}

fn build_stream(seed: u64, blocks: usize, maxn: usize) -> Vec<u8> {
    let mut state = seed | 1;
    let mut data: Vec<u8> = Vec::new();
    for _ in 0..blocks {
        let n = (lcg(&mut state) as usize % maxn) + 1;
        let mut body: Vec<u8> = Vec::new();
        for _ in 0..n {
            let r = lcg(&mut state);
            let width = (r as usize % 10) + 1;
            let bits = (width * 7).min(64);
            let mut v = r >> (64 - bits).min(63);
            if bits < 64 {
                v &= (1u64 << bits) - 1;
            }
            push_varint_width(&mut body, v, width);
        }
        data.extend_from_slice(&(n as u16).to_le_bytes());
        data.extend_from_slice(&body);
        let mut x: u8 = 0;
        for b in &body {
            x ^= *b;
        }
        data.push(x);
    }
    data
}

fn main() {
    let data = build_stream(0x1234_5678, 40_000, 200);
    let mut out = vec![0u64; data.len()];
    let chunks: Vec<&[u8]> = data.chunks(977).collect();

    let start = Instant::now();
    let got = scan_blocks(&chunks, &mut out).expect("合法输入被拒绝");
    let elapsed = start.elapsed();

    println!("bytes        : {}", data.len());
    println!("chunks       : {}", chunks.len());
    println!("integers     : {}", got);
    println!("first[0..6]  : {:?}", &out[..6]);
    println!("seconds      : {:.6}", elapsed.as_secs_f64());
    println!(
        "integers/sec : {:.0}",
        got as f64 / elapsed.as_secs_f64().max(1e-9)
    );
}
