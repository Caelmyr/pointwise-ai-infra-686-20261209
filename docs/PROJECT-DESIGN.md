# 工程划分

## 功能模块

| 编号 | 模块 | 独立职责 | 核心文件 | 单元测试 |
|---|---|---|---|---|
| M1 | 终端 | 分行、请求检查与真实回复流 | `beadrail/wire/frames.py` `beadrail/wire/commands.py` `beadrail/wire/output.py` | `tests/test_wire.py` |
| M2 | 印记卡 | 独立来源收卡、标记和实际到货量 | `beadrail/ribbon/card.py` `beadrail/ribbon/store.py` `beadrail/ribbon/ledger.py` | `tests/test_ribbon.py` |
| M3 | 纸票 | 有序样球印记签票与实际比对 | `beadrail/order/tickets.py` `beadrail/order/inspection.py` `beadrail/order/audit.py` | `tests/test_order.py` |
| M4 | 料道 | 真实排队和实取盒档 | `beadrail/rail/track.py` `beadrail/rail/workbench.py` `beadrail/rail/selection.py` `beadrail/rail/inspection.py` | `tests/test_rail.py` |

## 边界用例

| 编号 | 场景 | 文件 | 测试 |
|---|---|---|---|
| TRAP-55 | 两试台各自的 UTF-8 料签遇到任意外层字节切点 | `beadrail/wire/frames.py` | `tests/test_wire.py::TestWire::test_widths` |
| TRAP-57 | 拒绝整片尾部错误卡号并保住已签卡和待取球 | `beadrail/ribbon/store.py` | `tests/test_ribbon.py::TestRibbon::test_bad_serial_holds_prior_delivery` |
| TRAP-58 | 无末换行的实际样盒查询 | `beadrail/wire/frames.py` | `tests/test_wire.py::TestWire::test_final_box_line` |
| TRAP-23 | 4096 字节实际卡体与末位物理标记 | `beadrail/ribbon/card.py` | `tests/test_ribbon.py::TestRibbon::test_largest_card` |
| TRAP-41 | 标样与实取盒保留不同物证 | `beadrail/rail/workbench.py` | `tests/test_rail.py::TestRail::test_sample_provenance` |
