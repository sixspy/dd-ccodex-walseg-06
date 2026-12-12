"""切口 06 · 页型 0xa6。

walseg-06 已接线，落库口径拍定为甲路径（无状态硬拒），见
walseg.wal.type_policy：未登记 TLV 类型码页当场拒译，正式段卷零增、
隔离廊不留坏页载荷，仅递增未注册类型拒译台账。
"""

CUT_ID = 6
PAGE_TYPE = 0xa6
SLUG = 'type_unreg'
TITLE = '记录类型未登记'
SYMPTOM = '未登记记录类型仍入主日志'
H3_AXIS = "拒页 vs 隔离页卷"


def wired() -> bool:
    from walseg.wal.type_policy import hard_reject_enabled

    return hard_reject_enabled()
