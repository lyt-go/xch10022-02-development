"""测年鉴定领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class DatingTestService(BaseModuleService):
    MODULE = "dating_test"
    ENTITY = "测年记录"
    OPERATION_TERM = "送检测试"
    ACTION_HOLD = None
    LIST_FIELDS = ["送检样品", "测年方法", "测年结果", "误差范围", "置信区间", "检测机构", "检测日期", "备注说明"]
    REQUIRED_FIELDS = ["送检样品", "测年方法", "测年结果"]
    STATUS_ORDER = ["待送检", "已送检", "已出结果", "已确认"]
    ACTION_RULES = {"送检测试": "已送检", "记录结果": "已出结果", "确认年代": "已确认"}
    NEGATIVE_ACTIONS = []
