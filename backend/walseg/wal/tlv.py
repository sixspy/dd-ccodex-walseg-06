"""页内 TLV 扫描与序列化。"""

from __future__ import annotations

import struct
from dataclasses import dataclass

from walseg.wal.constants import FOOTER_CRC_OFFSET, HEADER_SIZE, MAX_TLV_PAYLOAD


@dataclass(slots=True)
class TlvRecord:
    rtype: int
    payload: bytes
    offset: int


class TlvError(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def iter_records(page: bytes, start: int = HEADER_SIZE) -> list[TlvRecord]:
    records: list[TlvRecord] = []
    off = start
    while off + 3 <= FOOTER_CRC_OFFSET:
        rtype = page[off]
        (length,) = struct.unpack_from("<H", page, off + 1)
        if rtype == 0x00 and length == 0:
            # 页尾零填充：非 TLV 记录，游标到此为止。
            # 正常页记录序列之后的 0x00 全是填充，继续解析会把整段填充误判成
            # rtype=0x00 伪记录（walseg-06 假绿根因），必须在记录扫描面截断。
            if not _rest_is_zero_padding(page, off):
                # 填充区里混入非零字节说明声明长度与游标推进不连续，属畸形页。
                raise TlvError("LEN_PAST_PAGE", "零填充区内出现非零字节，记录游标不连续")
            break
        end = off + 3 + length
        if length > MAX_TLV_PAYLOAD:
            raise TlvError("LEN_PAST_PAGE", f"记录长度 {length} 超出页界")
        if end > FOOTER_CRC_OFFSET:
            raise TlvError("LEN_PAST_PAGE", "记录体穿出页脚 CRC 区")
        payload = bytes(page[off + 3 : end])
        # rtype=0x00 但长度非零是真实的未登记记录（不是填充），照常产出，
        # 交由页型目录闸按 walseg-06 甲路径硬拒。
        records.append(TlvRecord(rtype=rtype, payload=payload, offset=off))
        off = end
    return records


def _rest_is_zero_padding(page: bytes, off: int) -> bool:
    return not any(page[off:FOOTER_CRC_OFFSET])


def pack_record(rtype: int, payload: bytes) -> bytes:
    if len(payload) > MAX_TLV_PAYLOAD:
        raise TlvError("LEN_PAST_PAGE", "载荷过长")
    return bytes([rtype & 0xFF]) + struct.pack("<H", len(payload)) + payload


def records_byte_size(records: list[tuple[int, bytes]]) -> int:
    total = 0
    for _rtype, payload in records:
        total += 3 + len(payload)
    return total
