"""绘图档案领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class DrawingArchiveService(BaseModuleService):
    MODULE = "drawing_archive"
    ENTITY = "绘图记录"
    OPERATION_TERM = "完成绘图"
    ACTION_HOLD = None
    LIST_FIELDS = ["绘图编号", "绘图对象", "绘图类型", "绘图比例", "绘图材料", "绘图人", "绘图日期", "备注说明"]
    REQUIRED_FIELDS = ["绘图编号", "绘图对象", "绘图类型"]
    STATUS_ORDER = ["绘制中", "已完成", "已扫描", "已归档"]
    ACTION_RULES = {"完成绘图": "已完成", "扫描归档": "已扫描", "入库保存": "已归档"}
    NEGATIVE_ACTIONS = []
