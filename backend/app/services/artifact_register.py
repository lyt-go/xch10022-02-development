"""遗物登记领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class ArtifactRegisterService(BaseModuleService):
    MODULE = "artifact_register"
    ENTITY = "遗物档案"
    OPERATION_TERM = "确认遗物"
    ACTION_HOLD = None
    LIST_FIELDS = ["遗物编号", "出土地点", "出土层位", "遗物类型", "器物名称", "完整程度", "登记人", "备注说明"]
    REQUIRED_FIELDS = ["遗物编号", "出土地点", "出土层位"]
    STATUS_ORDER = ["待登记", "已登记", "已清洗", "已入库"]
    ACTION_RULES = {"确认遗物": "已登记", "清洗登记": "已清洗", "入库归档": "已入库"}
    NEGATIVE_ACTIONS = []
