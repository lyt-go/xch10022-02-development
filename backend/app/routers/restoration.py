"""文物修复工位受理接口：工位队列、可受理工位查询、开始修复与受理历史回查。"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services import service_for
from app.services.restoration_record import RestorationRecordService

router = APIRouter(prefix="/api/restoration", tags=["文物修复工位受理"])


class StartRestorationPayload(BaseModel):
    workstation_id: str | None = Field(default=None, description="指定工位编号；不传则自动派可受理工位")
    shift: str | None = Field(default=None, description="班次，如 2026-12-01 早班；缺省取当日早班")
    remark: str | None = None


def restoration_service() -> RestorationRecordService:
    service = service_for("restoration_record")
    assert isinstance(service, RestorationRecordService)
    return service


@router.get("/stations/queue")
def station_queue() -> dict[str, Any]:
    """工作人员工位受理队列：各工位环境放行、席位占用与候位申请一览。"""
    return restoration_service().station_queue()


@router.get("/records/{entry_id}/stations")
def eligible_stations(entry_id: int) -> dict[str, Any]:
    """从病害、处理要求与保存空间环境读数推导该申请的可受理工位。"""
    result = restoration_service().eligibility(entry_id)
    if result is None:
        raise HTTPException(status_code=404, detail=f"修复档案 {entry_id} 不存在或已归档")
    return result


@router.get("/records/{entry_id}/assignments")
def assignment_history(entry_id: int) -> dict[str, Any]:
    """回查历史开工时签收的环境读数、空间与受理编号。"""
    result = restoration_service().assignment_history(entry_id)
    if result is None:
        raise HTTPException(status_code=404, detail=f"修复档案 {entry_id} 不存在或已归档")
    return result


@router.post("/records/{entry_id}/start")
def start_restoration(entry_id: int, payload: StartRestorationPayload) -> dict[str, Any]:
    """修复师提交开始修复；返回仍可开工/须重新预约/应改派到另一空间等核验结论。"""
    return restoration_service().start_restoration(
        entry_id,
        workstation_id=payload.workstation_id,
        shift=payload.shift,
        remark=payload.remark,
    )
