"""业务路由汇总：所有模块共用一套资源路由，由领域服务完成分派。"""
from __future__ import annotations

from app.routers import resource, restoration

# 修复专用路由含固定前缀，须先于通用动态 /api/{module} 路由注册。
ROUTERS = [restoration, resource]
