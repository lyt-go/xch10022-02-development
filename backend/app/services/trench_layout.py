"""探方布设领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class TrenchLayoutService(BaseModuleService):
    MODULE = "trench_layout"
    ENTITY = "探方档案"
    OPERATION_TERM = "确认探方"
    ACTION_HOLD = None
    LIST_FIELDS = ["探方编号", "所属遗址", "边长尺寸", "探方坐标", "发掘层位", "布设人", "布设日期", "备注说明"]
    REQUIRED_FIELDS = ["探方编号", "所属遗址", "边长尺寸"]
    STATUS_ORDER = ["待布设", "已布设", "发掘中", "已发掘"]
    ACTION_RULES = {"确认探方": "已布设", "开始发掘": "发掘中", "完成发掘": "已发掘"}
    NEGATIVE_ACTIONS = []
