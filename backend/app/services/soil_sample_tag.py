"""土样采集领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class SoilSampleTagService(BaseModuleService):
    MODULE = "soil_sample_tag"
    ENTITY = "土样档案"
    OPERATION_TERM = "登记样品"
    ACTION_HOLD = None
    LIST_FIELDS = ["样品编号", "取样探方", "取样层位", "取样目的", "取样方法", "取样人", "取样日期", "备注说明"]
    REQUIRED_FIELDS = ["样品编号", "取样探方", "取样层位"]
    STATUS_ORDER = ["待取样", "已取样", "已送检", "已分析"]
    ACTION_RULES = {"登记样品": "已取样", "送检分析": "已送检", "记录结果": "已分析"}
    NEGATIVE_ACTIONS = []
