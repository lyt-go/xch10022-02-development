"""学术论文领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class AcademicPaperService(BaseModuleService):
    MODULE = "academic_paper"
    ENTITY = "论文档案"
    OPERATION_TERM = "确认登记"
    ACTION_HOLD = None
    LIST_FIELDS = ["论文标题", "研究遗址", "作者团队", "发表期刊", "发表年份", "关键词", "登记人", "备注说明"]
    REQUIRED_FIELDS = ["论文标题", "研究遗址", "作者团队"]
    STATUS_ORDER = ["待登记", "已登记", "已发表", "已引用"]
    ACTION_RULES = {"确认登记": "已登记", "标记发表": "已发表", "记录引用": "已引用"}
    NEGATIVE_ACTIONS = []
