"""遗迹记录领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class FeatureRecordService(BaseModuleService):
    MODULE = "feature_record"
    ENTITY = "遗迹档案"
    OPERATION_TERM = "确认遗迹"
    ACTION_HOLD = None
    LIST_FIELDS = ["遗迹编号", "所属探方", "遗迹类型", "开口层位", "打破关系", "记录人", "记录日期", "备注说明"]
    REQUIRED_FIELDS = ["遗迹编号", "所属探方", "遗迹类型"]
    STATUS_ORDER = ["待记录", "已记录", "已绘图", "已发表"]
    ACTION_RULES = {"确认遗迹": "已记录", "完成绘图": "已绘图", "发表记录": "已发表"}
    NEGATIVE_ACTIONS = []
