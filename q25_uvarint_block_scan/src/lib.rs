//! 变长整数块流解码（待实现）。

/// 输入不被接受。
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct BlockError;

/// 解码变长整数块流，把解出的整数按序写进 `out`，返回写入的个数。
///
/// `chunks` 是同一段字节流按任意粒度切出的块，块边界可落在块头或变长整数中间；
/// 返回写入的整数个数，`out` 容量不足或输入非法时返回错误。
pub fn scan_blocks(chunks: &[&[u8]], out: &mut [u64]) -> Result<u64, BlockError> {
    let _ = (chunks, out);
    todo!()
}
