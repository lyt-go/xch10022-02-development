"""陶器类型学领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class CeramicTypologyService(BaseModuleService):
    MODULE = "ceramic_typology"
    ENTITY = "类型记录"
    OPERATION_TERM = "确认分期"
    ACTION_HOLD = None
    LIST_FIELDS = ["器物编号", "器型类型", "纹饰描述", "胎质描述", "制作工艺", "分期断代", "鉴定人", "备注说明"]
    REQUIRED_FIELDS = ["器物编号", "器型类型", "纹饰描述"]
    STATUS_ORDER = ["待鉴定", "已鉴定", "已分期", "已发表"]
    ACTION_RULES = {"确认分期": "已鉴定", "提交复核": "已分期", "发表成果": "已发表"}
    NEGATIVE_ACTIONS = []
