"""摄影记录领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class PhotographyLogService(BaseModuleService):
    MODULE = "photography_log"
    ENTITY = "照片档案"
    OPERATION_TERM = "整理归档"
    ACTION_HOLD = None
    LIST_FIELDS = ["拍摄对象", "拍摄类型", "拍摄角度", "比例尺", "存储位置", "拍摄人", "拍摄日期", "备注说明"]
    REQUIRED_FIELDS = ["拍摄对象", "拍摄类型", "拍摄角度"]
    STATUS_ORDER = ["待整理", "已整理", "已归档", "需重拍"]
    ACTION_RULES = {"整理归档": "已整理", "添加标注": "已归档", "申请重拍": "需重拍"}
    NEGATIVE_ACTIONS = []
