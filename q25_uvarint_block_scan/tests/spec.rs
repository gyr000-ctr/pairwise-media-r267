//! 性质测试：切块不变性、慢解一致、非法拒绝、八线程一致、零堆分配、吞吐下限。
use std::alloc::{GlobalAlloc, Layout, System};
use std::cell::Cell;
use std::sync::Arc;
use std::time::Instant;

use q25_uvarint_block_scan::scan_blocks;

fn lcg(state: &mut u64) -> u64 {
    *state = state
        .wrapping_mul(6364136223846793005)
        .wrapping_add(1442695040888963407);
    *state
}

fn push_varint(body: &mut Vec<u8>, v: u64) {
    let mut left = v;
    loop {
        let b = (left & 0x7f) as u8;
        left >>= 7;
        if left == 0 {
            body.push(b);
            break;
        }
        body.push(b | 0x80);
    }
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

/// 生成合法块流：位宽 1..10 混排，段内条数随机。
fn build_stream(seed: u64, blocks: usize, maxn: usize, wide: bool) -> Vec<u8> {
    let mut state = seed | 1;
    let mut data: Vec<u8> = Vec::new();
    for _ in 0..blocks {
        let n = (lcg(&mut state) as usize % maxn) + 1;
        let mut body: Vec<u8> = Vec::new();
        for _ in 0..n {
            let r = lcg(&mut state);
            let width = if wide { (r as usize % 10) + 1 } else { 1 };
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

/// 测试侧慢解：整段连续字节上的朴素实现。
fn naive_scan(data: &[u8]) -> Result<Vec<u64>, ()> {
    let mut out: Vec<u64> = Vec::new();
    let mut i = 0usize;
    while i < data.len() {
        if i + 2 > data.len() {
            return Err(());
        }
        let n = u16::from_le_bytes([data[i], data[i + 1]]) as usize;
        i += 2;
        if n == 0 {
            return Err(());
        }
        let mut x: u8 = 0;
        for _ in 0..n {
            let mut v: u64 = 0;
            let mut got = 0usize;
            loop {
                if i >= data.len() || got == 10 {
                    return Err(());
                }
                let b = data[i];
                i += 1;
                x ^= b;
                got += 1;
                if got == 10 {
                    if b > 1 {
                        return Err(());
                    }
                    v |= (b as u64) << 63;
                    break;
                }
                v |= ((b & 0x7f) as u64) << (7 * (got - 1));
                if b < 0x80 {
                    break;
                }
            }
            out.push(v);
        }
        if i >= data.len() {
            return Err(());
        }
        if data[i] != x {
            return Err(());
        }
        i += 1;
    }
    Ok(out)
}

fn split(data: &[u8], seed: u64, limit: usize) -> Vec<&[u8]> {
    let mut chunks: Vec<&[u8]> = Vec::new();
    let mut state = seed | 1;
    let mut i = 0usize;
    while i < data.len() {
        let step = (lcg(&mut state) as usize % limit) + 1;
        let end = (i + step).min(data.len());
        chunks.push(&data[i..end]);
        i = end;
    }
    if chunks.is_empty() {
        chunks.push(&data[0..0]);
    }
    chunks
}

#[test]
fn chunk_boundaries_do_not_change_values() {
    for &(seed, blocks, maxn, wide) in &[
        (11u64, 40usize, 8usize, false),
        (29, 120, 32, true),
        (77, 600, 64, true),
    ] {
        let data = build_stream(seed, blocks, maxn, wide);
        let want = naive_scan(&data).expect("语料本身非法");
        assert!(!want.is_empty());
        for limit in [1usize, 3, 7, 10, 11, 64, 997] {
            let chunks = split(&data, seed ^ (limit as u64), limit);
            let mut out = vec![0u64; want.len() + 8];
            let got = scan_blocks(&chunks, &mut out).expect("合法输入被拒绝");
            assert_eq!(got as usize, want.len(), "seed={} limit={} 个数不一致", seed, limit);
            assert_eq!(&out[..got as usize], &want[..], "seed={} limit={} 整数不一致", seed, limit);
        }
        let mut out = vec![0u64; want.len() + 8];
        let got = scan_blocks(&[&data[..]], &mut out).expect("整段输入被拒绝");
        assert_eq!(&out[..got as usize], &want[..]);
    }
}

#[test]
fn empty_stream_and_capacity() {
    let mut out = [0u64; 4];
    assert_eq!(scan_blocks(&[], &mut out).unwrap(), 0);
    let data = build_stream(5, 12, 8, true);
    let want = naive_scan(&data).unwrap();
    let mut small = vec![0u64; want.len() - 1];
    assert!(scan_blocks(&[&data[..]], &mut small).is_err(), "容量不足未拒绝");
    let mut exact = vec![0u64; want.len()];
    assert_eq!(scan_blocks(&[&data[..]], &mut exact).unwrap() as usize, want.len());
}

#[test]
fn rejects_malformed_and_recovers() {
    let mut good_body: Vec<u8> = Vec::new();
    for v in [1u64, 300, 70000] {
        push_varint(&mut good_body, v);
    }
    let mut x: u8 = 0;
    for b in &good_body {
        x ^= *b;
    }
    let mut good: Vec<u8> = Vec::new();
    good.extend_from_slice(&(3u16).to_le_bytes());
    good.extend_from_slice(&good_body);
    good.push(x);

    let mut zero_block: Vec<u8> = Vec::new();
    zero_block.extend_from_slice(&(0u16).to_le_bytes());
    zero_block.push(0);

    let mut long_run: Vec<u8> = Vec::new();
    long_run.extend_from_slice(&(1u16).to_le_bytes());
    for _ in 0..11 {
        long_run.push(0x80);
    }
    long_run.push(0x01);
    long_run.push(0);

    let mut bad_xor = good.clone();
    let last = bad_xor.len() - 1;
    bad_xor[last] ^= 0x40;

    let truncated = &good[..good.len() - 1];
    let trailing = {
        let mut t = good.clone();
        t.push(0x7f);
        t
    };
    let only_head = &good[..1];

    for (name, bytes) in [
        ("条数为零", &zero_block[..]),
        ("续位超长", &long_run[..]),
        ("校验被伪造", &bad_xor[..]),
        ("段被截断", truncated),
        ("尾部残字节", &trailing[..]),
        ("块头不全", only_head),
    ] {
        let mut out = [0u64; 16];
        assert!(
            scan_blocks(&[bytes], &mut out).is_err(),
            "畸形样本未被拒绝：{}",
            name
        );
    }

    // 拒绝之后入口仍可用
    let mut out = [7u64; 16];
    let got = scan_blocks(&[&good[..]], &mut out).expect("拒绝之后入口不可用");
    assert_eq!(got, 3);
    assert_eq!(&out[..3], &[1u64, 300, 70000]);
    // 同一段被切碎后仍然一致
    let chunks = split(&good, 913, 2);
    let mut out2 = [0u64; 16];
    let got2 = scan_blocks(&chunks, &mut out2).expect("切碎后被拒绝");
    assert_eq!(got2, 3);
    assert_eq!(&out2[..3], &[1u64, 300, 70000]);
}

struct Counting;

thread_local! {
    static ARMED: Cell<bool> = const { Cell::new(false) };
    static COUNT: Cell<u64> = const { Cell::new(0) };
}

unsafe impl GlobalAlloc for Counting {
    unsafe fn alloc(&self, layout: Layout) -> *mut u8 {
        if ARMED.try_with(|a| a.get()).unwrap_or(false) {
            let _ = COUNT.try_with(|c| c.set(c.get() + 1));
        }
        System.alloc(layout)
    }

    unsafe fn dealloc(&self, ptr: *mut u8, layout: Layout) {
        System.dealloc(ptr, layout)
    }

    unsafe fn realloc(&self, ptr: *mut u8, layout: Layout, new_size: usize) -> *mut u8 {
        if ARMED.try_with(|a| a.get()).unwrap_or(false) {
            let _ = COUNT.try_with(|c| c.set(c.get() + 1));
        }
        System.realloc(ptr, layout, new_size)
    }
}

#[global_allocator]
static ALLOC: Counting = Counting;

#[test]
fn call_allocates_nothing_on_heap() {
    let data = build_stream(9, 400, 32, true);
    let want = naive_scan(&data).unwrap();
    let chunks = split(&data, 1234, 13);
    let mut out = vec![0u64; want.len() + 4];
    COUNT.with(|c| c.set(0));
    ARMED.with(|a| a.set(true));
    let result = scan_blocks(&chunks, &mut out);
    ARMED.with(|a| a.set(false));
    let allocs = COUNT.with(|c| c.get());
    assert!(result.is_ok(), "合法输入被拒绝");
    assert_eq!(allocs, 0, "调用期间发生 {} 次堆分配", allocs);
}

#[test]
fn eight_threads_agree_with_single() {
    let data = Arc::new(build_stream(101, 300, 48, true));
    let want = naive_scan(&data).unwrap();
    let mut single = vec![0u64; want.len() + 4];
    let n = scan_blocks(&[&data[..]], &mut single).unwrap() as usize;
    assert_eq!(n, want.len());

    let mut handles = Vec::new();
    for t in 0..8u64 {
        let shared = Arc::clone(&data);
        handles.push(std::thread::spawn(move || {
            let chunks = split(&shared, 7 + t, 9 + t as usize);
            let mut out = vec![0u64; want_len_guess(&shared)];
            let got = scan_blocks(&chunks, &mut out).expect("线程里合法输入被拒绝");
            out[..got as usize].to_vec()
        }));
    }
    for h in handles {
        let got = h.join().expect("线程 panic");
        assert_eq!(got, want, "八线程结果与单线程不一致");
    }
}

fn want_len_guess(data: &[u8]) -> usize {
    data.len()
}

#[test]
fn throughput_meets_floor() {
    let data = build_stream(0x5EED, 40_000, 200, true);
    let want = naive_scan(&data).unwrap();
    let mut out = vec![0u64; want.len()];
    let start = Instant::now();
    let got = scan_blocks(&[&data[..]], &mut out).expect("合法输入被拒绝");
    let elapsed = start.elapsed();
    let rate = got as f64 / elapsed.as_secs_f64().max(1e-9);
    assert_eq!(got as usize, want.len());
    assert_eq!(&out[..got as usize], &want[..]);
    assert!(rate >= 1.0e8, "吞吐仅 {:.3e} 个整数/秒", rate);
}
