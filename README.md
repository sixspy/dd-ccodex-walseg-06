# WAL 段实验室 · walseg

## 所属领域

- **领域**：系统与存储
- **子方向**：畸形字节流对抗编解码
- **场景**：数据库 WAL 段文件（512 字节定长页、TLV 变长记录、页脚 CRC）

## 一键起栈

```bash
docker compose up -d --build
```

浏览器访问 `http://127.0.0.1:15416/`。

环境变量：`WALSEG_DB` 默认 `data/walseg.sqlite`（容器内为 `/data/walseg.sqlite`）。

## 开发自检

```bash
set PYTHONPATH=backend
set WALSEG_DB=data/walseg.sqlite
set WALSEG_FIXTURES=fixtures
uvicorn walseg.app:app --port 15411
pytest -q
python scripts/count_loc.py
```

## 登录

- 账号：`walseg01`
- 密码：`walseg01`

## 主链路

段卷列表 → 字节投喂 → TLV 解码预览 → 回放日志册。页级畸形由编解码层拒收或隔离，正式段与隔离廊分册记账。

## walseg-06 · 未登记记录类型禁入正式段卷

落库路径**拍定为甲路径（无状态硬拒）**，口径固化在 `backend/walseg/wal/type_policy.py`，全链路唯一，严禁与乙路径（隔离廊版本留证/修订重跑/坏页冻结）混用：

- 携带未挂号 TLV 类型码（含历史被豁免的 `0x00`/`0xFF`）的段页当场拒译；
- 正式段卷零增：`used_pages` 不增，纯拒页不立 `segment_files` 段行；
- 隔离廊不保存坏页载荷（`quarantine_rows` 不出现 `TYPE_UNREG` 行）；
- 仅递增 `type_reject_ledger` 未注册类型拒译台账，等待上游重发合规页流；
- 页尾零填充在 TLV 扫描面截断，不再被解析成 `rtype=0x00` 伪记录。

三处假绿同闸：页型目录闸（`type_unreg` 已接线）、正式段卷（零增无段行）、解码预览栏（`TYPE_UNREG` 显红）。压测指标见 `tests/test_type_unreg_stress.py`（服务不崩 + 单页拒纳中位耗时预算）。
