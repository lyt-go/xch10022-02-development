"""合作团队领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class CooperationTeamService(BaseModuleService):
    MODULE = "cooperation_team"
    ENTITY = "团队档案"
    OPERATION_TERM = "确认协作"
    ACTION_HOLD = None
    LIST_FIELDS = ["团队名称", "所属机构", "参与人员", "分工内容", "参与周期", "负责人", "协作状态", "备注说明"]
    REQUIRED_FIELDS = ["团队名称", "所属机构", "参与人员"]
    STATUS_ORDER = ["待确认", "已确认", "参与中", "已结束"]
    ACTION_RULES = {"确认协作": "已确认", "启动参与": "参与中", "结束参与": "已结束"}
    NEGATIVE_ACTIONS = []
