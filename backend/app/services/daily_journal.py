"""发掘日志领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class DailyJournalService(BaseModuleService):
    MODULE = "daily_journal"
    ENTITY = "日志档案"
    OPERATION_TERM = "提交日志"
    ACTION_HOLD = None
    LIST_FIELDS = ["发掘日期", "所属探方", "工作内容", "重要发现", "环境条件", "记录人", "到场人员", "备注说明"]
    REQUIRED_FIELDS = ["发掘日期", "所属探方", "工作内容"]
    STATUS_ORDER = ["待填写", "已填写", "已审阅", "需补充"]
    ACTION_RULES = {"提交日志": "已填写", "审阅通过": "已审阅", "退回补充": "需补充"}
    NEGATIVE_ACTIONS = []
