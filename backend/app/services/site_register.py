"""遗址登记领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class SiteRegisterService(BaseModuleService):
    MODULE = "site_register"
    ENTITY = "遗址档案"
    OPERATION_TERM = "确认入库"
    ACTION_HOLD = None
    LIST_FIELDS = ["遗址编号", "遗址名称", "所属年代", "遗址类型", "地理位置", "发现日期", "登记人", "备注说明"]
    REQUIRED_FIELDS = ["遗址编号", "遗址名称", "所属年代"]
    STATUS_ORDER = ["待登记", "已入库", "发掘中", "已回填"]
    ACTION_RULES = {"确认入库": "已入库", "开始发掘": "发掘中", "完成回填": "已回填"}
    NEGATIVE_ACTIONS = []
