"""测绘记录领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class SurveyMappingService(BaseModuleService):
    MODULE = "survey_mapping"
    ENTITY = "测绘数据"
    OPERATION_TERM = "开始测绘"
    ACTION_HOLD = None
    LIST_FIELDS = ["测绘对象", "测绘方法", "控制点数量", "测图比例", "测绘成果", "测绘人", "测绘日期", "备注说明"]
    REQUIRED_FIELDS = ["测绘对象", "测绘方法", "控制点数量"]
    STATUS_ORDER = ["待测绘", "已测绘", "已出图", "已归档"]
    ACTION_RULES = {"开始测绘": "已测绘", "提交成果": "已出图", "归档图纸": "已归档"}
    NEGATIVE_ACTIONS = []
