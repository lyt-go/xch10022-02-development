"""文物修复领域服务。

在通用资源骨架之上叠加修复工位受理规则：
- 「开始修复」必须先过工位资格核验（病害/处理要求 + 保存空间环境复测 + 实际席位）；
- 一件器物在任一时点只持有一个实际受理席，候位登记不占席、不构成环境放行；
- 每次开工都把当时的环境读数与空间快照进受理信息，历史数据可回查；
- 修复师再次提交开始修复时，按原受理编号给出「仍可开工 / 须重新预约 / 应改派到另一空间」结论。
"""
from __future__ import annotations

from datetime import date, datetime
from typing import Any

from app.services import workstation
from app.services.base import BaseModuleService
from app.store import store


class RestorationRecordService(BaseModuleService):
    MODULE = "restoration_record"
    ENTITY = "修复档案"
    OPERATION_TERM = "开始修复"
    ACTION_HOLD = None
    LIST_FIELDS = ["修复对象", "病害类型", "修复方法", "修复材料", "修复周期", "修复师", "修复状态", "备注说明"]
    REQUIRED_FIELDS = ["修复对象", "病害类型", "修复方法"]
    STATUS_ORDER = ["待修复", "修复中", "已修复", "需重做"]
    ACTION_RULES = {"开始修复": "修复中", "完成修复": "已修复", "申请重做": "需重做"}
    NEGATIVE_ACTIONS = []

    # ---- 登记 ----------------------------------------------------------------

    def _create_entry(self, values: dict[str, Any]) -> tuple[dict[str, Any] | None, list[str]]:
        entry, missing = super()._create_entry(values)
        if entry is not None:
            entry["受理信息"] = None
            entry["受理历史"] = []
            entry["候位登记"] = None
            entry["候位历史"] = []
        return entry, missing

    # ---- 工位查询（供工作人员排队查看） --------------------------------------

    def station_queue(self) -> dict[str, Any]:
        return workstation.queue_snapshot()

    def eligibility(self, entry_id: int) -> dict[str, Any] | None:
        record = store.find(self.MODULE, entry_id)
        if record is None:
            return None
        return workstation.evaluate_record(record)

    def assignment_history(self, entry_id: int) -> dict[str, Any] | None:
        record = store.find(self.MODULE, entry_id)
        if record is None:
            return None
        return {
            "修复档案": record.get("id"),
            "修复对象": record.get("修复对象"),
            "修复状态": record.get("status"),
            "当前受理": record.get("受理信息"),
            "受理历史": record.get("受理历史") or [],
            "候位登记": record.get("候位登记"),
            "候位历史": record.get("候位历史") or [],
        }

    # ---- 开始修复（资格核验驱动） --------------------------------------------

    def start_restoration(
        self,
        entry_id: int,
        *,
        workstation_id: str | None = None,
        shift: str | None = None,
        remark: str | None = None,
    ) -> dict[str, Any]:
        # 通用动作入口已持有本模块写事务时直接复用，避免嵌套 BEGIN 造成数据库锁。
        active = store.active.get()
        if active is not None and active[1] == self.MODULE:
            return self._start_restoration(entry_id, workstation_id, shift, remark)
        with store.edit(self.MODULE):
            return self._start_restoration(entry_id, workstation_id, shift, remark)

    def _start_restoration(
        self,
        entry_id: int,
        workstation_id: str | None,
        shift: str | None,
        remark: str | None,
    ) -> dict[str, Any]:
        record = store.find(self.MODULE, entry_id)
        if record is None:
            return {"ok": False, "decision": "档案不存在", "message": f"修复档案 {entry_id} 不存在或已归档"}
        if record.get("status") == "已修复":
            return {
                "ok": False,
                "decision": "流程已结束",
                "message": "该器物已完成修复，如需再处理请先申请重做",
                "entry": record,
            }
        if record.get("status") == "修复中" and record.get("受理信息"):
            assignment = record["受理信息"]
            return {
                "ok": False,
                "decision": "已占受理席",
                "message": (
                    f"一件器物只能占一个实际受理席：本档案已在"
                    f"{assignment['工位名称']}（{assignment['席位编号']}，受理编号 "
                    f"{assignment['受理编号']}）开工，须先完成修复或申请重做"
                ),
                "entry": record,
            }

        record.setdefault("受理历史", [])
        record.setdefault("候位历史", [])
        previous = record.get("受理信息")
        previous_no = previous.get("受理编号") if previous else (
            record["受理历史"][-1]["受理编号"] if record["受理历史"] else None
        )
        shift_value = shift or f"{date.today().isoformat()} 早班"

        evaluation = workstation.evaluate_record(record)
        eligible = evaluation["可受理工位"]
        blocked_view = evaluation["全部工位评估"]

        # 指定工位的尝试
        if workstation_id:
            target = workstation.workstation(workstation_id)
            if target is None:
                return {
                    "ok": False,
                    "decision": "工位不存在",
                    "message": f"工位 {workstation_id} 未登记",
                    "entry": record,
                    "eligibility": evaluation,
                }
            target_view = next(
                (item for item in blocked_view if item["工位编号"] == workstation_id), None
            )
            if target_view is None or not target_view["可受理"]:
                reasons = target_view["阻断原因"] if target_view else ["工位未参与评估"]
                if eligible:
                    return {
                        "ok": False,
                        "decision": "应改派到另一空间",
                        "message": (
                            f"原受理工位「{target['工位名称']}」当前不能开工："
                            f"{'；'.join(reasons)}。可改派至 "
                            f"{'、'.join(item['工位编号'] for item in eligible)}"
                        ),
                        "suggested": eligible,
                        "entry": record,
                        "eligibility": evaluation,
                    }
                return self._book_waitlist(
                    record, evaluation, shift_value, previous_no,
                    reason=f"指定工位「{target['工位名称']}」不能开工：{'；'.join(reasons)}",
                )
            accepted = self._accept(record, target_view, shift_value, remark, previous, previous_no)
            return accepted

        # 不指定工位：有可受理工位则自动派第一个，否则登记候位
        if not eligible:
            return self._book_waitlist(
                record, evaluation, shift_value, previous_no,
                reason="全部工位均不满足受理条件",
            )
        target_view = eligible[0]
        return self._accept(record, target_view, shift_value, remark, previous, previous_no)

    def _accept(
        self,
        record: dict[str, Any],
        station_view: dict[str, Any],
        shift: str,
        remark: str | None,
        previous: dict[str, Any] | None,
        previous_no: str | None,
    ) -> dict[str, Any]:
        station = workstation.workstation(station_view["工位编号"])
        limits = station["温湿度要求"]
        same_station = bool(previous and previous.get("工位编号") == station["工位编号"])

        if same_station and previous_no:
            # 原受理编号在同一工位仍可开工：沿用编号，不新增席位占用记录。
            decision = "仍可开工"
            acceptance_no = previous_no
            message = f"原受理编号 {acceptance_no} 核验通过，可在{station['工位名称']}继续开工"
        else:
            if previous:
                # 原工位不能用、换到另一空间：旧受理归档，重新派席。
                record["受理历史"].append(previous)
                record["受理信息"] = None
                decision = "应改派到另一空间"
            else:
                decision = "可开工"
            acceptance_no = self._next_acceptance_no(shift)
            message = f"已在{station['工位名称']}（{station_view['空闲席位'][0]}）受理，受理编号 {acceptance_no}"

        seat = station_view["空闲席位"][0]
        snapshot = {
            "受理编号": acceptance_no,
            "工位编号": station["工位编号"],
            "工位名称": station["工位名称"],
            "工位类型": station["工位类型"],
            "席位编号": seat,
            "保存空间": station["保存空间"],
            "班次": shift,
            "受理时间": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "温湿度要求": dict(limits),
            "环境依据": station_view["环境依据"],
            "受理依据": {
                "病害类型": record.get("病害类型"),
                "修复方法": record.get("修复方法"),
                "要求工位类型": workstation.required_station_type(
                    record.get("病害类型"), record.get("修复方法")
                ),
            },
            "备注": remark or "",
        }
        record["受理信息"] = snapshot
        record["候位登记"] = None
        record["status"] = "修复中"
        record["pending"] = False
        return {
            "ok": True,
            "decision": decision,
            "message": message,
            "entry": record,
            "assignment": snapshot,
        }

    def _book_waitlist(
        self,
        record: dict[str, Any],
        evaluation: dict[str, Any],
        shift: str,
        previous_no: str | None,
        *,
        reason: str,
    ) -> dict[str, Any]:
        booking = {
            "登记时间": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "期望班次": shift,
            "要求工位类型": evaluation["要求工位类型"],
            "关联工位": [item["工位编号"] for item in evaluation["全部工位评估"]],
            "阻断原因": [
                {"工位编号": item["工位编号"], "原因": item["阻断原因"]}
                for item in evaluation["全部工位评估"]
                if not item["可受理"]
            ],
            "原受理编号": previous_no,
            "原因": reason,
            "下一步安排": "等待目标空间环境复测合格并出现空席后，由修复师重新提交开始修复",
        }
        record["候位登记"] = booking
        record.setdefault("候位历史", []).append(booking)
        return {
            "ok": False,
            "decision": "须重新预约",
            "message": (
                f"须重新预约：暂无可受理工位，已登记{shift}候位"
                f"（不占席位、不作为环境放行依据）：{reason}"
            ),
            "entry": record,
            "booking": booking,
            "eligibility": evaluation,
        }

    def _next_acceptance_no(self, shift: str) -> str:
        prefix_date = shift[:10] if len(shift) >= 10 and shift[4] == "-" else date.today().isoformat()
        prefix = f"SL-{prefix_date.replace('-', '')}-"
        existing = []
        for row in store.rows(self.MODULE):
            current = row.get("受理信息")
            if current and str(current.get("受理编号", "")).startswith(prefix):
                existing.append(current["受理编号"])
            for item in row.get("受理历史") or []:
                if str(item.get("受理编号", "")).startswith(prefix):
                    existing.append(item["受理编号"])
        serial = len(set(existing)) + 1
        return f"{prefix}{serial:02d}"

    # ---- 通用动作入口适配 ----------------------------------------------------

    def _run_action(self, entry_id: int, action: str) -> tuple[dict[str, Any] | None, str]:
        if action == "开始修复":
            result = self.start_restoration(entry_id)
            if not result["ok"]:
                return None, result["message"]
            return result["entry"], result["message"]

        entry, message = super()._run_action(entry_id, action)
        if entry is None:
            return entry, message

        if action == "完成修复":
            # 释放实际受理席，但把开工时签收的读数快照留存在受理历史中供回查。
            assignment = entry.get("受理信息")
            if assignment:
                entry.setdefault("受理历史", []).append(assignment)
                entry["受理信息"] = None
            entry["候位登记"] = None
        elif action == "申请重做":
            # 保留原受理信息与受理编号，重新提交时按最新复测判断仍可开工/改派/重约。
            entry["pending"] = True
        return entry, message
