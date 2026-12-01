"""修复工位受理领域规则。

可受理工位由三类事实推导：
1. 修复档案上的病害类型与处理要求（修复方法），决定需要哪一类工位；
2. 工位绑定保存空间的最新环境读数与复测状态，决定环境是否放行；
3. 工位实际受理席的占用情况，决定是否还有空位。

本模块只做只读判断；席位占用、候位登记、受理快照等写操作在
``restoration_record`` 服务里完成。保存环境复测结果一经写入
``conservation_env`` 模块，这里的下一次查询就会读到，无需额外同步。
"""
from __future__ import annotations

import re
from typing import Any

from app.store import store

# 命中任一关键词即判定必须进隔离台：盐害、生物病害以及对应的隔离处理。
ISOLATION_KEYWORDS = (
    "盐析", "泛盐", "可溶盐", "霉变", "霉菌", "虫害", "生物病害",
    "脱盐", "除菌", "除虫", "隔离",
)

# 工位策略：工位编号、席位与温湿度要求属于场地基础数据，随领域规则登记。
WORKSTATIONS: list[dict[str, Any]] = [
    {
        "工位编号": "ISO-01",
        "工位名称": "隔离台",
        "工位类型": "隔离台",
        "保存空间": "隔离修复间",
        "席位数": 1,
        "温湿度要求": {"温度下限": 15.0, "温度上限": 22.0, "湿度下限": 35.0, "湿度上限": 55.0},
        "适用病害": ["盐析", "泛盐", "霉变", "虫害"],
        "适用处理": ["脱盐处理", "除菌处理", "除虫处理"],
    },
    {
        "工位编号": "ISO-02",
        "工位名称": "备用隔离台",
        "工位类型": "隔离台",
        "保存空间": "备用隔离修复间",
        "席位数": 1,
        "温湿度要求": {"温度下限": 15.0, "温度上限": 22.0, "湿度下限": 35.0, "湿度上限": 55.0},
        "适用病害": ["盐析", "泛盐", "霉变", "虫害"],
        "适用处理": ["脱盐处理", "除菌处理", "除虫处理"],
    },
    {
        "工位编号": "STD-01",
        "工位名称": "普通台",
        "工位类型": "普通台",
        "保存空间": "普通修复室",
        "席位数": 2,
        "温湿度要求": {"温度下限": 15.0, "温度上限": 25.0, "湿度下限": 40.0, "湿度上限": 65.0},
        "适用病害": ["残缺", "裂隙", "剥落", "变形", "松动", "锈蚀"],
        "适用处理": ["粘接", "补配", "加固", "整形", "表面清理"],
    },
]

# 复测失败或调整效果尚未确认的环境状态，一律不得开工。
BLOCKED_ENV_STATUSES = ("已超标", "持续异常")
UNCONFIRMED_ENV_STATUSES = ("已调整",)


def workstation(workstation_id: str) -> dict[str, Any] | None:
    return next((item for item in WORKSTATIONS if item["工位编号"] == workstation_id), None)


def required_station_type(disease: Any, treatment: Any) -> str:
    """根据病害与处理要求判定应受理的工位类型。"""
    text = f"{disease or ''}{treatment or ''}"
    if any(keyword in text for keyword in ISOLATION_KEYWORDS):
        return "隔离台"
    return "普通台"


def parse_reading(value: Any) -> float | None:
    """把「68%」「22℃」之类读数解析成数值；无法解析返回 None。"""
    if isinstance(value, (int, float)):
        return float(value)
    match = re.search(r"-?\d+(?:\.\d+)?", str(value or ""))
    return float(match.group()) if match else None


def latest_env_row(space: str) -> dict[str, Any] | None:
    """取某保存空间最近一次环境记录：先比记录日期，再比记录 id。"""
    rows = [row for row in store.rows("conservation_env") if row.get("保存空间") == space]
    return max(
        rows,
        key=lambda row: (str(row.get("记录日期") or ""), int(row.get("id", 0))),
        default=None,
    )


def evaluate_environment(station: dict[str, Any]) -> dict[str, Any]:
    """评估工位绑定空间的环境放行结论，附依据读数与阻断原因。"""
    space = station["保存空间"]
    limits = station["温湿度要求"]
    latest = latest_env_row(space)
    if latest is None:
        return {
            "环境放行": False,
            "阻断原因": f"保存空间「{space}」尚无环境读数，无法核验放行",
            "环境依据": None,
        }

    humidity = parse_reading(latest.get("湿度读数"))
    temperature = parse_reading(latest.get("温度读数"))
    basis = {
        "环境记录": latest.get("id"),
        "保存空间": space,
        "记录日期": latest.get("记录日期"),
        "环境状态": latest.get("status"),
        "温度读数": latest.get("温度读数"),
        "湿度读数": latest.get("湿度读数"),
    }
    status = str(latest.get("status") or "")
    reading_text = f"温度 {latest.get('温度读数')}，湿度 {latest.get('湿度读数')}"
    if status in BLOCKED_ENV_STATUSES:
        return {
            "环境放行": False,
            "阻断原因": (
                f"保存空间「{space}」最近复测（环境记录 {latest.get('id')}，"
                f"{latest.get('记录日期')}，{reading_text}）状态为{status}，环境复测未通过，不能开工"
            ),
            "环境依据": basis,
        }
    if status in UNCONFIRMED_ENV_STATUSES:
        return {
            "环境放行": False,
            "阻断原因": (
                f"保存空间「{space}」已调整但尚无合格复测确认调整效果"
                f"（环境记录 {latest.get('id')}，{reading_text}），不能开工"
            ),
            "环境依据": basis,
        }
    if humidity is None or temperature is None:
        return {
            "环境放行": False,
            "阻断原因": (
                f"保存空间「{space}」最新读数无法解析（温度 {latest.get('温度读数')}，"
                f"湿度 {latest.get('湿度读数')}），不能开工"
            ),
            "环境依据": basis,
        }

    violations = []
    if humidity > limits["湿度上限"]:
        violations.append(f"湿度 {humidity:g}% 高于上限 {limits['湿度上限']:g}%")
    if humidity < limits["湿度下限"]:
        violations.append(f"湿度 {humidity:g}% 低于下限 {limits['湿度下限']:g}%")
    if temperature > limits["温度上限"]:
        violations.append(f"温度 {temperature:g}℃ 高于上限 {limits['温度上限']:g}℃")
    if temperature < limits["温度下限"]:
        violations.append(f"温度 {temperature:g}℃ 低于下限 {limits['温度下限']:g}℃")
    if violations:
        return {
            "环境放行": False,
            "阻断原因": f"保存空间「{space}」读数未达工位要求：{'；'.join(violations)}",
            "环境依据": basis,
        }
    return {"环境放行": True, "阻断原因": "", "环境依据": basis}


def active_occupancy() -> dict[tuple[str, str], dict[str, Any]]:
    """当前实际占用的受理席 -> 受理信息。仅统计修复中且持受理快照的档案。"""
    occupied: dict[tuple[str, str], dict[str, Any]] = {}
    for row in store.rows("restoration_record"):
        if row.get("status") != "修复中":
            continue
        assignment = row.get("受理信息")
        if not assignment:
            continue
        occupied[(assignment["工位编号"], assignment["席位编号"])] = {
            "修复档案": row.get("id"),
            "修复对象": row.get("修复对象"),
            "受理编号": assignment.get("受理编号"),
            "班次": assignment.get("班次"),
        }
    return occupied


def seat_ids(station: dict[str, Any]) -> list[str]:
    return [f"{station['工位编号']}-S{index}" for index in range(1, int(station["席位数"]) + 1)]


def evaluate_station(
    station: dict[str, Any],
    record: dict[str, Any],
    occupancy: dict[tuple[str, str], dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """单个工位对某条修复申请的受理资格评估。"""
    occupancy = occupancy if occupancy is not None else active_occupancy()
    needed_type = required_station_type(record.get("病害类型"), record.get("修复方法"))
    disease_match = station["工位类型"] == needed_type
    reasons: list[str] = []
    if not disease_match:
        reasons.append(
            f"病害/处理要求须由{needed_type}受理，本工位为{station['工位类型']}"
        )

    env_result = evaluate_environment(station)
    if not env_result["环境放行"]:
        reasons.append(env_result["阻断原因"])

    taken = [
        {"席位编号": seat, **info}
        for (station_id, seat), info in occupancy.items()
        if station_id == station["工位编号"]
    ]
    free_seats = [seat for seat in seat_ids(station)
                  if (station["工位编号"], seat) not in occupancy]
    seat_free = bool(free_seats)
    if not seat_free:
        reasons.append("工位实际受理席已全部占用，无空位")

    eligible = disease_match and env_result["环境放行"] and seat_free
    return {
        "工位编号": station["工位编号"],
        "工位名称": station["工位名称"],
        "工位类型": station["工位类型"],
        "保存空间": station["保存空间"],
        "席位数": station["席位数"],
        "空闲席位": free_seats,
        "当前占用": taken,
        "病害匹配": disease_match,
        "环境放行": env_result["环境放行"],
        "席位空闲": seat_free,
        "可受理": eligible,
        "阻断原因": reasons,
        "环境依据": env_result["环境依据"],
    }


def evaluate_record(record: dict[str, Any]) -> dict[str, Any]:
    """一条修复申请在全部工位上的受理资格，供工作人员排队查看。"""
    occupancy = active_occupancy()
    stations = [evaluate_station(station, record, occupancy) for station in WORKSTATIONS]
    eligible = [station for station in stations if station["可受理"]]
    needed_type = required_station_type(record.get("病害类型"), record.get("修复方法"))
    return {
        "修复档案": record.get("id"),
        "修复对象": record.get("修复对象"),
        "病害类型": record.get("病害类型"),
        "修复方法": record.get("修复方法"),
        "修复状态": record.get("status"),
        "原受理编号": (record.get("受理信息") or {}).get("受理编号")
        if record.get("受理信息")
        else _last_acceptance_no(record),
        "要求工位类型": needed_type,
        "可受理工位": eligible,
        "全部工位评估": stations,
        "候位登记": record.get("候位登记"),
        "结论": "存在可受理工位" if eligible else "暂无可受理工位，须重新预约",
    }


def _last_acceptance_no(record: dict[str, Any]) -> str | None:
    history = record.get("受理历史") or []
    return history[-1].get("受理编号") if history else None


def queue_snapshot() -> dict[str, Any]:
    """工作人员工位受理队列：工位环境/席位实况 + 候位申请。"""
    occupancy = active_occupancy()
    station_views = []
    for station in WORKSTATIONS:
        env_result = evaluate_environment(station)
        taken = [
            {"席位编号": seat, **info}
            for (station_id, seat), info in occupancy.items()
            if station_id == station["工位编号"]
        ]
        free_seats = [seat for seat in seat_ids(station)
                      if (station["工位编号"], seat) not in occupancy]
        station_views.append({
            "工位编号": station["工位编号"],
            "工位名称": station["工位名称"],
            "工位类型": station["工位类型"],
            "保存空间": station["保存空间"],
            "席位数": station["席位数"],
            "空闲席位": free_seats,
            "当前占用": taken,
            "环境放行": env_result["环境放行"],
            "阻断原因": env_result["阻断原因"],
            "环境依据": env_result["环境依据"],
        })

    waitlist = []
    for row in store.rows("restoration_record"):
        booking = row.get("候位登记")
        if booking:
            waitlist.append({
                "修复档案": row.get("id"),
                "修复对象": row.get("修复对象"),
                "病害类型": row.get("病害类型"),
                "修复状态": row.get("status"),
                **booking,
            })
    return {
        "工位队列": station_views,
        "候位申请": waitlist,
        "占用席位数": len(occupancy),
    }
