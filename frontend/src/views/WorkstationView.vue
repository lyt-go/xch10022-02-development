<template>
  <section class="page" data-module="restoration-workstation">
    <header class="page-head">
      <div>
        <h2>修复工位受理队列</h2>
        <p class="page-desc">
          依据病害类型、处理要求与保存空间环境复测读数推导可受理工位；候位登记不占实际席位、不作为环境放行依据。
        </p>
      </div>
      <div class="page-actions">
        <button class="btn" data-testid="refresh-queue" type="button" @click="reloadQueue">刷新队列</button>
        <RouterLink class="btn" to="/restoration_record">返回修复档案</RouterLink>
      </div>
    </header>

    <div class="stat-row">
      <article class="stat-card">
        <span class="stat-label">工位总数</span>
        <strong class="stat-value">{{ queue?.工位队列.length ?? 0 }}</strong>
      </article>
      <article class="stat-card">
        <span class="stat-label">已占实际受理席</span>
        <strong class="stat-value">{{ queue?.占用席位数 ?? 0 }}</strong>
      </article>
      <article class="stat-card">
        <span class="stat-label">环境放行工位</span>
        <strong class="stat-value">{{ releasedCount }}</strong>
      </article>
      <article class="stat-card">
        <span class="stat-label">候位申请</span>
        <strong class="stat-value">{{ queue?.候位申请.length ?? 0 }}</strong>
      </article>
    </div>

    <h3>工位环境与席位实况</h3>
    <div class="table-scroll">
      <table class="data-table" data-testid="station-queue-table">
        <thead>
          <tr>
            <th>工位</th>
            <th>类型 / 保存空间</th>
            <th>环境复测</th>
            <th>空闲席位</th>
            <th>当前实际占位</th>
            <th>受理资格</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="station in queue?.工位队列 ?? []" :key="station.工位编号"
              :data-testid="`station-row-${station.工位编号}`">
            <td>
              <strong>{{ station.工位编号 }} {{ station.工位名称 }}</strong>
            </td>
            <td>{{ station.工位类型 }} / {{ station.保存空间 }}</td>
            <td>
              <span :class="station.环境放行 ? 'badge ok' : 'badge blocked'">
                {{ station.环境放行 ? '已放行' : '不予放行' }}
              </span>
              <div v-if="station.环境依据" class="cell-sub">
                记录 #{{ station.环境依据.环境记录 }}（{{ station.环境依据.记录日期 }}）：
                温度 {{ station.环境依据.温度读数 }}，湿度 {{ station.环境依据.湿度读数 }}，
                状态 {{ station.环境依据.环境状态 }}
              </div>
              <div v-if="station.阻断原因" class="cell-sub error-text">{{ station.阻断原因 }}</div>
            </td>
            <td>
              <span v-if="station.空闲席位.length">{{ station.空闲席位.join('、') }}</span>
              <span v-else class="error-text">无空席</span>
            </td>
            <td>
              <div v-for="seat in station.当前占用" :key="seat.席位编号" class="cell-sub">
                {{ seat.席位编号 }} → 修复档案 #{{ seat.修复档案 }}（{{ seat.修复对象 }}）
                <br />受理编号 {{ seat.受理编号 }}｜{{ seat.班次 }}
              </div>
              <span v-if="!station.当前占用.length" class="cell-sub">—</span>
            </td>
            <td>
              <span :class="station.环境放行 && station.空闲席位.length ? 'badge ok' : 'badge blocked'">
                {{ station.环境放行 && station.空闲席位.length ? '可受理匹配申请' : '暂不可受理' }}
              </span>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <h3>候位申请（临时登记，不占席、不算环境放行）</h3>
    <div class="table-scroll">
      <table class="data-table" data-testid="waitlist-table">
        <thead>
          <tr>
            <th>修复档案</th>
            <th>修复对象 / 病害</th>
            <th>期望班次</th>
            <th>要求工位类型</th>
            <th>原受理编号</th>
            <th>未受理原因与下一步安排</th>
            <th>操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in queue?.候位申请 ?? []" :key="item.修复档案"
              :data-testid="`waitlist-row-${item.修复档案}`">
            <td>#{{ item.修复档案 }}</td>
            <td>{{ item.修复对象 }} / {{ item.病害类型 }}</td>
            <td>{{ item.期望班次 }}</td>
            <td>{{ item.要求工位类型 }}</td>
            <td>{{ item.原受理编号 ?? '—' }}</td>
            <td class="cell-sub">
              <div>{{ item.原因 }}</div>
              <div class="next-step">下一步：{{ item.下一步安排 }}</div>
            </td>
            <td>
              <button class="link" type="button" @click="openEligibility(item.修复档案)">
                查询可受理工位
              </button>
            </td>
          </tr>
          <tr v-if="!(queue?.候位申请.length)">
            <td colspan="7" class="empty-state">当前没有候位申请</td>
          </tr>
        </tbody>
      </table>
    </div>

    <h3>按修复档案查询可受理工位并开工</h3>
    <form class="filter-bar" @submit.prevent="queryEligibility">
      <label class="filter-item">
        <span>修复档案 ID</span>
        <input v-model="queryId" data-testid="eligibility-id" placeholder="如 5" required />
      </label>
      <button class="btn primary" data-testid="query-eligibility" type="submit">查询可受理工位</button>
      <span v-if="errorMessage" class="error-text">{{ errorMessage }}</span>
    </form>

    <div v-if="eligibility" class="eligibility-panel" data-testid="eligibility-panel">
      <div class="eligibility-head">
        <strong>
          修复档案 #{{ eligibility.修复档案 }} {{ eligibility.修复对象 }}
          （{{ eligibility.病害类型 }} / {{ eligibility.修复方法 }}）
        </strong>
        <span class="cell-sub">要求工位类型：{{ eligibility.要求工位类型 }}｜{{ eligibility.结论 }}</span>
      </div>
      <table class="data-table">
        <thead>
          <tr>
            <th>工位</th>
            <th>病害匹配</th>
            <th>环境放行（最新复测读数）</th>
            <th>席位</th>
            <th>阻断原因</th>
            <th>开工</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="station in eligibility.全部工位评估" :key="station.工位编号"
              :data-testid="`eval-row-${station.工位编号}`">
            <td>{{ station.工位编号 }} {{ station.工位名称 }}</td>
            <td>
              <span :class="station.病害匹配 ? 'badge ok' : 'badge blocked'">
                {{ station.病害匹配 ? '匹配' : '不匹配' }}
              </span>
            </td>
            <td>
              <span :class="station.环境放行 ? 'badge ok' : 'badge blocked'">
                {{ station.环境放行 ? '放行' : '阻断' }}
              </span>
              <div v-if="station.环境依据" class="cell-sub">
                #{{ station.环境依据.环境记录 }}：{{ station.环境依据.温度读数 }} /
                {{ station.环境依据.湿度读数 }}（{{ station.环境依据.环境状态 }}）
              </div>
            </td>
            <td>{{ station.空闲席位.length ? station.空闲席位.join('、') : '满席' }}</td>
            <td class="cell-sub">
              <div v-for="(reason, index) in station.阻断原因" :key="index" class="error-text">{{ reason }}</div>
              <span v-if="!station.阻断原因.length">—</span>
            </td>
            <td>
              <button class="link" type="button" :disabled="!station.可受理"
                      :data-testid="`start-${station.工位编号}`"
                      @click="startAt(station.工位编号)">
                在此开工
              </button>
            </td>
          </tr>
        </tbody>
      </table>
      <div class="start-form">
        <label class="filter-item">
          <span>班次</span>
          <input v-model="shift" data-testid="start-shift" placeholder="留空取当日早班" />
        </label>
        <button class="btn primary" data-testid="start-auto" type="button" @click="startAuto()">
          自动派可受理工位开工
        </button>
        <button class="btn" type="button" @click="openHistory(eligibility.修复档案)">
          回查受理历史与开工读数
        </button>
      </div>
      <div v-if="lastResult" class="result-panel" :class="lastResult.ok ? 'result-ok' : 'result-blocked'">
        <strong>核验结论：{{ lastResult.decision }}</strong>
        <p>{{ lastResult.message }}</p>
        <div v-if="lastResult.assignment" class="cell-sub">
          受理编号 {{ lastResult.assignment.受理编号 }}｜{{ lastResult.assignment.工位名称 }}
          {{ lastResult.assignment.席位编号 }}｜签收读数：
          温度 {{ lastResult.assignment.环境依据.温度读数 }}，
          湿度 {{ lastResult.assignment.环境依据.湿度读数 }}
        </div>
        <div v-if="lastResult.booking" class="cell-sub">
          候位已登记（不占席、不算放行）。下一步：{{ lastResult.booking.下一步安排 }}
        </div>
      </div>
    </div>

    <div v-if="history" class="history-panel" data-testid="history-panel">
      <h3>受理历史回查 — 修复档案 #{{ history.修复档案 }} {{ history.修复对象 }}</h3>
      <table class="data-table">
        <thead>
          <tr>
            <th>受理编号</th>
            <th>工位 / 席位</th>
            <th>保存空间</th>
            <th>班次 / 受理时间</th>
            <th>开工时签收读数</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="history.当前受理" data-testid="current-assignment">
            <td>{{ history.当前受理.受理编号 }}（当前）</td>
            <td>{{ history.当前受理.工位名称 }} / {{ history.当前受理.席位编号 }}</td>
            <td>{{ history.当前受理.保存空间 }}</td>
            <td>{{ history.当前受理.班次 }}<br />{{ history.当前受理.受理时间 }}</td>
            <td class="cell-sub">
              环境记录 #{{ history.当前受理.环境依据.环境记录 }}：
              温度 {{ history.当前受理.环境依据.温度读数 }}，
              湿度 {{ history.当前受理.环境依据.湿度读数 }}
              （{{ history.当前受理.环境依据.环境状态 }}）
            </td>
          </tr>
          <tr v-for="item in history.受理历史" :key="item.受理编号 + item.受理时间">
            <td>{{ item.受理编号 }}（已归档）</td>
            <td>{{ item.工位名称 }} / {{ item.席位编号 }}</td>
            <td>{{ item.保存空间 }}</td>
            <td>{{ item.班次 }}<br />{{ item.受理时间 }}</td>
            <td class="cell-sub">
              环境记录 #{{ item.环境依据.环境记录 }}：
              温度 {{ item.环境依据.温度读数 }}，湿度 {{ item.环境依据.湿度读数 }}
              （{{ item.环境依据.环境状态 }}）
            </td>
          </tr>
          <tr v-if="!history.当前受理 && !history.受理历史.length">
            <td colspan="5" class="empty-state">尚无开工受理记录</td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'

import {
  fetchAssignmentHistory,
  fetchEligibility,
  fetchStationQueue,
  startRestoration,
  type AssignmentHistory,
  type EligibilityResult,
  type StartResult,
} from '@/api/restoration'

const queue = ref<Awaited<ReturnType<typeof fetchStationQueue>> | null>(null)
const queryId = ref('')
const shift = ref('')
const eligibility = ref<EligibilityResult | null>(null)
const history = ref<AssignmentHistory | null>(null)
const lastResult = ref<StartResult | null>(null)
const errorMessage = ref('')

const releasedCount = computed(
  () => (queue.value?.工位队列 ?? []).filter((station) => station.环境放行).length,
)

async function reloadQueue() {
  errorMessage.value = ''
  try {
    queue.value = await fetchStationQueue()
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '工位队列读取失败'
  }
}

async function queryEligibility() {
  errorMessage.value = ''
  history.value = null
  const id = Number(queryId.value)
  if (!Number.isInteger(id) || id <= 0) {
    errorMessage.value = '请输入有效的修复档案 ID'
    return
  }
  try {
    eligibility.value = await fetchEligibility(id)
    lastResult.value = null
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '可受理工位查询失败'
    eligibility.value = null
  }
}

function openEligibility(id: number) {
  queryId.value = String(id)
  void queryEligibility()
}

async function startAt(workstationId: string) {
  if (!eligibility.value) return
  try {
    lastResult.value = await startRestoration(eligibility.value.修复档案, {
      workstation_id: workstationId,
      shift: shift.value || undefined,
    })
    await reloadQueue()
    eligibility.value = await fetchEligibility(eligibility.value.修复档案)
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '开始修复请求失败'
  }
}

async function startAuto() {
  if (!eligibility.value) return
  try {
    lastResult.value = await startRestoration(eligibility.value.修复档案, {
      shift: shift.value || undefined,
    })
    await reloadQueue()
    eligibility.value = await fetchEligibility(eligibility.value.修复档案)
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '开始修复请求失败'
  }
}

async function openHistory(id: number) {
  errorMessage.value = ''
  try {
    history.value = await fetchAssignmentHistory(id)
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '受理历史读取失败'
  }
}

onMounted(reloadQueue)
</script>

<style scoped>
.badge {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 10px;
  font-size: 12px;
  white-space: nowrap;
}
.badge.ok {
  background: #dcfae6;
  color: #067647;
}
.badge.blocked {
  background: #fee4e2;
  color: #b42318;
}
.cell-sub {
  font-size: 12px;
  color: #475467;
  margin-top: 2px;
}
.next-step {
  color: #b54708;
}
.eligibility-panel,
.history-panel {
  background: #fff;
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 12px;
  margin: 12px 0;
}
.eligibility-head {
  display: flex;
  flex-direction: column;
  gap: 4px;
  margin-bottom: 8px;
}
.start-form {
  display: flex;
  gap: 10px;
  align-items: flex-end;
  margin-top: 12px;
}
.result-panel {
  margin-top: 12px;
  padding: 10px 12px;
  border-radius: 8px;
}
.result-ok {
  background: #f0fdf4;
  border: 1px solid #abefc6;
}
.result-blocked {
  background: #fff7ed;
  border: 1px solid #fdc8a4;
}
.result-panel p {
  margin: 4px 0;
}
h3 {
  margin: 18px 0 8px;
}
</style>
