"""保存环境领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class ConservationEnvService(BaseModuleService):
    MODULE = "conservation_env"
    ENTITY = "环境记录"
    OPERATION_TERM = "记录数据"
    ACTION_HOLD = None
    LIST_FIELDS = ["保存空间", "温度读数", "湿度读数", "光照强度", "空气质量", "记录人", "记录日期", "备注说明"]
    REQUIRED_FIELDS = ["保存空间", "温度读数", "湿度读数"]
    STATUS_ORDER = ["正常", "已超标", "已调整", "持续异常"]
    ACTION_RULES = {"记录数据": "正常", "标记超标": "已超标", "调整环境": "已调整"}
    NEGATIVE_ACTIONS = []
