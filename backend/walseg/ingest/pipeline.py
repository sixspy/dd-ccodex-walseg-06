"""投喂作业：扫页、记账、隔离。

walseg-06 口径（甲路径 · 无状态硬拒，拍定后唯一）：
- TYPE_UNREG 页当场拒译，不写 quarantine_rows（不保存坏页载荷）；
- 正式段卷零增：used_pages 只按好页增；全段皆拒时不写 segment_files 行；
- 拒译事实仅递增 type_reject_ledger 台账，等待上游重发合规页流。
其他页级畸形（CRC、魔数、长度等）维持隔离廊留证，两种处置永不混用。
"""

from __future__ import annotations

import secrets
from dataclasses import dataclass, field

from walseg.store.repos import (
    IngestRepo,
    JournalRepo,
    QuarantineRepo,
    SegmentRepo,
    TypeRejectRepo,
    VolumeRepo,
)
from walseg.store.sqlite_store import SqliteStore
from walseg.wal.page_codec import summarize_records
from walseg.wal.segment_scan import scan_segment_bytes
from walseg.wal.type_policy import TYPE_UNREG_CODE, hard_reject_enabled


@dataclass(slots=True)
class IngestOutcome:
    job_key: str
    good_pages: int
    bad_pages: int
    state: str
    type_unreg_rejects: int = 0
    quarantined_pages: int = 0
    rtype_breakdown: list[dict] = field(default_factory=list)


class IngestPipeline:
    def __init__(self, store: SqliteStore) -> None:
        self.store = store
        self.jobs = IngestRepo(store)
        self.volumes = VolumeRepo(store)
        self.segments = SegmentRepo(store)
        self.journal = JournalRepo(store)
        self.quarantine = QuarantineRepo(store)
        self.type_rejects = TypeRejectRepo(store)

    def run(
        self,
        operator_id: int,
        vol_key: str,
        source_name: str,
        raw: bytes,
        strict_crc: bool = True,
    ) -> IngestOutcome:
        if not hard_reject_enabled():
            # 双保险：乙路径在本实验室禁止启用，防止接线前后不一。
            raise RuntimeError("未登记记录类型落库口径异常：甲路径硬拒被关闭")
        with self.store.shared_connection():
            return self._run(operator_id, vol_key, source_name, raw, strict_crc)

    def _run(
        self,
        operator_id: int,
        vol_key: str,
        source_name: str,
        raw: bytes,
        strict_crc: bool,
    ) -> IngestOutcome:
        volume = self.volumes.by_key(vol_key)
        if volume is None:
            raise ValueError("段卷不存在")
        volume_id = int(volume["id"])
        job_key = f"ing-{secrets.token_hex(6)}"
        job_id = self.jobs.create_job(job_key, operator_id, volume_id, source_name)
        rows = scan_segment_bytes(raw, strict_crc=strict_crc)
        good = 0
        bad = 0
        quarantined = 0
        type_unreg = 0
        max_epoch = 0
        max_lsn = 0
        reject_ledger: list[dict] = []
        rtype_counts: dict[int, int] = {}
        for row in rows:
            if row.ok and row.page is not None:
                good += 1
                header = row.page.header
                max_epoch = max(max_epoch, header.epoch)
                max_lsn = max(max_lsn, header.lsn)
                preview = summarize_records(row.page.records)
                self.jobs.add_page_row(job_id, row.index, header.lsn, "accept", None, preview)
            else:
                bad += 1
                code = row.code or "UNKNOWN"
                self.jobs.add_page_row(job_id, row.index, None, "reject", code, [])
                if code == TYPE_UNREG_CODE:
                    # 甲路径：无状态硬拒。不抽页、不存载荷、不进隔离廊，只记台账。
                    type_unreg += 1
                    rtype = int(row.rtype) if row.rtype is not None else -1
                    rtype_counts[rtype] = rtype_counts.get(rtype, 0) + 1
                    reject_ledger.append(
                        {
                            "volume_id": volume_id,
                            "job_id": job_id,
                            "page_index": row.index,
                            "rtype": rtype,
                            "source_name": source_name,
                        }
                    )
                else:
                    # 非类型类畸形维持隔离廊留证（与类型拒译严格分册）。
                    quarantined += 1
                    chunk = (
                        raw[row.offset : row.offset + 512]
                        if row.offset + 512 <= len(raw)
                        else b""
                    )
                    self.quarantine.add(volume_id, row.index, code, chunk.hex())
        self.type_rejects.add_many(reject_ledger)

        state = "done" if bad == 0 else "done_with_rejects"
        self.jobs.finish_job(job_id, state, good, bad)
        if good > 0:
            # 正式段卷只按好页净增；全段皆拒（含纯未登记类型页）时零增且不立段行。
            page_count = good + quarantined
            self.volumes.bump_used_pages(volume_id, good)
            self.segments.upsert_segment(
                volume_id,
                seg_no=max_epoch or 1,
                epoch=max_epoch or 1,
                path_label=source_name,
                byte_size=len(raw),
                page_count=page_count,
                formal_status="formal" if bad == 0 else "mixed",
            )
        if good > 0:
            self.journal.append(
                volume_id,
                max_epoch or 1,
                max_lsn,
                "ingest",
                f"{source_name}:{good}/{good + quarantined}",
            )
        if type_unreg > 0:
            # 拒译动作上日志册（仅摘要，无载荷），值班可在日志页核对硬拒次数。
            self.journal.append(
                volume_id,
                max_epoch or 1,
                max_lsn,
                "type_unreg_reject",
                f"{source_name}:未登记类型硬拒 {type_unreg} 页，正式卷零增，等待上游重发",
            )
        breakdown = [
            {"rtype": rtype, "rejects": count}
            for rtype, count in sorted(rtype_counts.items())
        ]
        return IngestOutcome(
            job_key=job_key,
            good_pages=good,
            bad_pages=bad,
            state=state,
            type_unreg_rejects=type_unreg,
            quarantined_pages=quarantined,
            rtype_breakdown=breakdown,
        )
