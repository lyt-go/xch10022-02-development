"""地层记录领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class StratumRecordService(BaseModuleService):
    MODULE = "stratum_record"
    ENTITY = "地层档案"
    OPERATION_TERM = "确认层位"
    ACTION_HOLD = None
    LIST_FIELDS = ["所属探方", "层位编号", "土层描述", "包含物特征", "土质土色", "层厚数据", "记录人", "备注说明"]
    REQUIRED_FIELDS = ["所属探方", "层位编号", "土层描述"]
    STATUS_ORDER = ["待记录", "已记录", "已复核", "需补充"]
    ACTION_RULES = {"确认层位": "已记录", "提交复核": "已复核", "补充信息": "需补充"}
    NEGATIVE_ACTIONS = []
