/** 文物修复工位受理专用接口：工位队列、资格查询、开始修复、受理历史回查。 */
import { request } from './client'

export type EnvBasis = {
  环境记录: number
  保存空间: string
  记录日期: string
  环境状态: string
  温度读数: string | number
  湿度读数: string | number
}

export type SeatOccupancy = {
  席位编号: string
  修复档案: number
  修复对象: string
  受理编号: string
  班次: string
}

export type StationQueueItem = {
  工位编号: string
  工位名称: string
  工位类型: string
  保存空间: string
  席位数: number
  空闲席位: string[]
  当前占用: SeatOccupancy[]
  环境放行: boolean
  阻断原因: string
  环境依据: EnvBasis | null
}

export type WaitlistItem = {
  修复档案: number
  修复对象: string
  病害类型: string
  修复状态: string
  登记时间: string
  期望班次: string
  要求工位类型: string
  关联工位: string[]
  原受理编号: string | null
  原因: string
  下一步安排: string
}

export type StationEvaluation = {
  工位编号: string
  工位名称: string
  工位类型: string
  保存空间: string
  席位数: number
  空闲席位: string[]
  当前占用: SeatOccupancy[]
  病害匹配: boolean
  环境放行: boolean
  席位空闲: boolean
  可受理: boolean
  阻断原因: string[]
  环境依据: EnvBasis | null
}

export type EligibilityResult = {
  修复档案: number
  修复对象: string
  病害类型: string
  修复方法: string
  修复状态: string
  原受理编号: string | null
  要求工位类型: string
  可受理工位: StationEvaluation[]
  全部工位评估: StationEvaluation[]
  候位登记: WaitlistItem | null
  结论: string
}

export type AssignmentSnapshot = {
  受理编号: string
  工位编号: string
  工位名称: string
  工位类型: string
  席位编号: string
  保存空间: string
  班次: string
  受理时间: string
  温湿度要求: Record<string, number>
  环境依据: EnvBasis
  受理依据: { 病害类型: string; 修复方法: string; 要求工位类型: string }
  备注: string
}

export type AssignmentHistory = {
  修复档案: number
  修复对象: string
  修复状态: string
  当前受理: AssignmentSnapshot | null
  受理历史: AssignmentSnapshot[]
  候位登记: WaitlistItem | null
  候位历史: WaitlistItem[]
}

export type StartResult = {
  ok: boolean
  decision: string
  message: string
  entry?: Record<string, unknown>
  assignment?: AssignmentSnapshot
  booking?: WaitlistItem
  suggested?: StationEvaluation[]
  eligibility?: EligibilityResult
}

async function getJson<T>(path: string): Promise<T> {
  const response = await request(path)
  if (!response.ok) throw new Error('工位受理数据读取失败')
  return (await response.json()) as T
}

export function fetchStationQueue(): Promise<{
  工位队列: StationQueueItem[]
  候位申请: WaitlistItem[]
  占用席位数: number
}> {
  return getJson('/api/restoration/stations/queue')
}

export function fetchEligibility(entryId: number): Promise<EligibilityResult> {
  return getJson(`/api/restoration/records/${entryId}/stations`)
}

export function fetchAssignmentHistory(entryId: number): Promise<AssignmentHistory> {
  return getJson(`/api/restoration/records/${entryId}/assignments`)
}

export async function startRestoration(
  entryId: number,
  payload: { workstation_id?: string; shift?: string; remark?: string },
): Promise<StartResult> {
  const response = await request(`/api/restoration/records/${entryId}/start`, {
    method: 'POST',
    body: JSON.stringify(payload),
  })
  return (await response.json()) as StartResult
}
