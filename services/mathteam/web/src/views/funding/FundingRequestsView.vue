<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import ElMessage from 'element-plus/es/components/message/index.mjs'
import { fundingApi } from '@/api'
import type {
  FundingCategory,
  FundingRequestDetail,
  FundingStatus,
} from '@/types'
import {
  formatCurrency,
  formatDate,
  fundingCategoryLabels,
  label,
} from '@/utils/format'
import FundingDetailDrawer from './FundingDetailDrawer.vue'

const requests = ref<FundingRequestDetail[]>([])
const loading = ref(false)
const submitting = ref(false)
const dialogVisible = ref(false)
const detailVisible = ref(false)
const selected = ref<FundingRequestDetail | null>(null)
const statusFilter = ref<'all' | FundingStatus>('all')
const form = reactive({
  title: '',
  category: 'activity' as FundingCategory,
  amount: 0,
  purpose: '',
  budget_details: '',
  expected_date: '',
})

const filtered = computed(() =>
  statusFilter.value === 'all'
    ? requests.value
    : requests.value.filter((item) => item.status === statusFilter.value),
)
const totals = computed(() => ({
  total: requests.value.length,
  pending: requests.value.filter((item) => item.status === 'pending').length,
  approved: requests.value.filter((item) => item.status === 'approved').length,
  rejected: requests.value.filter((item) => item.status === 'rejected').length,
}))

const categories = Object.entries(fundingCategoryLabels).map(([value, text]) => ({
  value: value as FundingCategory,
  text,
}))

function statusType(status: FundingStatus): 'success' | 'danger' | 'warning' {
  if (status === 'approved') return 'success'
  if (status === 'rejected') return 'danger'
  return 'warning'
}

async function load() {
  loading.value = true
  try {
    requests.value = await fundingApi.mine()
  } finally {
    loading.value = false
  }
}

function openCreate() {
  Object.assign(form, {
    title: '',
    category: 'activity',
    amount: 0,
    purpose: '',
    budget_details: '',
    expected_date: '',
  })
  dialogVisible.value = true
}

async function submit() {
  if (!form.title.trim() || form.title.trim().length < 2) {
    ElMessage.warning('请填写清晰的申请名称')
    return
  }
  if (!Number.isFinite(form.amount) || form.amount <= 0) {
    ElMessage.warning('申请金额必须大于 0')
    return
  }
  if (form.purpose.trim().length < 5) {
    ElMessage.warning('请至少用 5 个字说明资金用途')
    return
  }
  submitting.value = true
  try {
    const created = await fundingApi.submit({
      title: form.title.trim(),
      category: form.category,
      amount: Number(form.amount.toFixed(2)),
      purpose: form.purpose.trim(),
      budget_details: form.budget_details.trim() || undefined,
      expected_date: form.expected_date || undefined,
    })
    ElMessage.success('资金申请已提交')
    dialogVisible.value = false
    await load()
    openDetail(created)
  } finally {
    submitting.value = false
  }
}

function openDetail(request: FundingRequestDetail) {
  selected.value = request
  detailVisible.value = true
}

onMounted(load)
</script>

<template>
  <div v-loading="loading" class="funding-page">
    <section class="page-intro">
      <div>
        <span class="eyebrow">MY APPLICATIONS</span>
        <h2>让每一笔支出都有迹可循</h2>
        <p>提交活动、差旅、物资或竞赛费用申请，并实时查看管理员的审批进度。</p>
      </div>
      <el-button type="primary" size="large" @click="openCreate">
        + 新建资金申请
      </el-button>
    </section>

    <section class="metric-grid">
      <article class="metric-card total">
        <span>全部申请</span>
        <strong>{{ totals.total }}</strong>
        <small>当前账号累计提交</small>
      </article>
      <article class="metric-card pending">
        <span>审批中</span>
        <strong>{{ totals.pending }}</strong>
        <small>等待管理员处理</small>
      </article>
      <article class="metric-card approved">
        <span>已通过</span>
        <strong>{{ totals.approved }}</strong>
        <small>审批流程已完成</small>
      </article>
      <article class="metric-card rejected">
        <span>已拒绝</span>
        <strong>{{ totals.rejected }}</strong>
        <small>请在详情中查看原因</small>
      </article>
    </section>

    <section class="list-panel">
      <div class="panel-head">
        <div>
          <h3>申请记录</h3>
          <p>点击任意一条记录查看完整审批轨迹</p>
        </div>
        <el-radio-group v-model="statusFilter" size="small">
          <el-radio-button value="all">全部</el-radio-button>
          <el-radio-button value="pending">审批中</el-radio-button>
          <el-radio-button value="approved">已通过</el-radio-button>
          <el-radio-button value="rejected">已拒绝</el-radio-button>
        </el-radio-group>
      </div>

      <div v-if="filtered.length" class="request-list">
        <button
          v-for="request in filtered"
          :key="request.id"
          class="request-row"
          @click="openDetail(request)"
        >
          <span class="request-icon" :class="request.status">
            ¥
          </span>
          <span class="request-main">
            <strong>{{ request.title }}</strong>
            <small>
              {{ label(request.category) }} · REQ-{{ String(request.id).padStart(6, '0') }}
            </small>
          </span>
          <span class="request-amount">
            <strong>{{ formatCurrency(request.amount) }}</strong>
            <small>{{ formatDate(request.created_at) }}</small>
          </span>
          <el-tag :type="statusType(request.status)" effect="light">
            {{ label(request.status) }}
          </el-tag>
          <span class="row-arrow">›</span>
        </button>
      </div>
      <el-empty
        v-else
        :description="statusFilter === 'all' ? '还没有资金申请，创建第一笔申请吧' : '当前筛选条件下没有记录'"
      >
        <el-button v-if="statusFilter === 'all'" type="primary" @click="openCreate">
          新建申请
        </el-button>
      </el-empty>
    </section>

    <el-dialog v-model="dialogVisible" title="新建资金申请" width="min(620px, 94vw)">
      <el-form :model="form" label-position="top">
        <el-form-item label="申请名称" required>
          <el-input v-model="form.title" maxlength="120" show-word-limit placeholder="例如：数学建模校内培训活动经费" />
        </el-form-item>
        <div class="form-grid">
          <el-form-item label="费用类型" required>
            <el-select v-model="form.category" style="width: 100%">
              <el-option
                v-for="item in categories"
                :key="item.value"
                :label="item.text"
                :value="item.value"
              />
            </el-select>
          </el-form-item>
          <el-form-item label="申请金额（元）" required>
            <el-input-number
              v-model="form.amount"
              :min="0"
              :max="1000000"
              :precision="2"
              :step="100"
              controls-position="right"
              style="width: 100%"
            />
          </el-form-item>
        </div>
        <el-form-item label="申请用途" required>
          <el-input
            v-model="form.purpose"
            type="textarea"
            :rows="4"
            maxlength="3000"
            show-word-limit
            placeholder="说明资金使用背景、目标与必要性"
          />
        </el-form-item>
        <el-form-item label="预算明细">
          <el-input
            v-model="form.budget_details"
            type="textarea"
            :rows="3"
            maxlength="5000"
            show-word-limit
            placeholder="例如：场地 800 元；资料印刷 288.50 元；交通 200 元"
          />
        </el-form-item>
        <el-form-item label="预计使用日期">
          <el-input v-model="form.expected_date" type="date" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="submit">提交审批</el-button>
      </template>
    </el-dialog>

    <FundingDetailDrawer
      v-model="detailVisible"
      :request="selected"
    />
  </div>
</template>

<style scoped>
.funding-page { min-height: 520px; }
.page-intro {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24px;
  padding: 24px 26px;
  color: #fff;
  border-radius: 20px;
  background:
    radial-gradient(circle at 78% 22%, rgba(236, 170, 218, .32), transparent 24%),
    linear-gradient(118deg, #40062f 0%, #710a53 52%, #9b3f7f 100%);
  box-shadow: 0 18px 40px rgba(66, 17, 53, .16);
}
.eyebrow {
  color: #f2c5e5;
  font-size: 10px;
  font-weight: 800;
  letter-spacing: .17em;
}
.page-intro h2 {
  margin: 8px 0 7px;
  font-size: 23px;
  letter-spacing: .015em;
}
.page-intro p {
  margin: 0;
  color: rgba(255, 255, 255, .9);
  font-size: 13px;
  line-height: 1.7;
}
.page-intro :deep(.el-button--primary) {
  flex: 0 0 auto;
  color: #fff;
  background: linear-gradient(
    135deg,
    rgba(113, 10, 83, .96),
    rgba(141, 58, 116, .92)
  );
  border-color: transparent;
  box-shadow: 0 10px 26px rgba(44, 4, 33, .28);
}
.metric-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 14px;
  margin-top: 18px;
}
.metric-card {
  position: relative;
  padding: 17px 18px;
  overflow: hidden;
  border: 1px solid var(--mt-line);
  border-radius: 16px;
  background: var(--mt-glass);
  backdrop-filter: blur(18px) saturate(130%);
  box-shadow: var(--mt-shadow), inset 0 1px rgba(255, 255, 255, .9);
}
.metric-card::after {
  content: '';
  position: absolute;
  width: 56px;
  height: 56px;
  right: -16px;
  bottom: -20px;
  border-radius: 50%;
  background: rgba(195, 106, 169, .12);
}
.metric-card span,
.metric-card small {
  display: block;
  color: var(--mt-muted);
  font-size: 11px;
}
.metric-card strong {
  display: block;
  margin: 6px 0 4px;
  color: var(--mt-primary);
  font-size: 27px;
}
.metric-card.pending strong { color: #8a5a00; }
.metric-card.approved strong { color: #15803d; }
.metric-card.rejected strong { color: #b42318; }
.list-panel {
  margin-top: 18px;
  padding: 22px;
  border: 1px solid var(--mt-line);
  border-radius: 18px;
  background: var(--mt-glass);
  backdrop-filter: blur(18px) saturate(130%);
  box-shadow: var(--mt-shadow), inset 0 1px rgba(255, 255, 255, .9);
}
.panel-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding-bottom: 17px;
}
.panel-head h3 {
  margin: 0;
  color: var(--mt-primary);
  font-size: 16px;
}
.panel-head p {
  margin: 5px 0 0;
  color: var(--mt-muted);
  font-size: 12px;
}
.request-list {
  display: grid;
  gap: 8px;
}
.request-row {
  width: 100%;
  display: grid;
  grid-template-columns: 40px minmax(180px, 1fr) 150px 86px 18px;
  align-items: center;
  gap: 14px;
  padding: 13px 14px;
  color: inherit;
  text-align: left;
  border: 1px solid rgba(113, 10, 83, .08);
  border-radius: 13px;
  background: rgba(255, 255, 255, .48);
  cursor: pointer;
  transition: transform .18s ease, border-color .18s ease, background .18s ease;
}
.request-row:hover {
  transform: translateY(-1px);
  border-color: rgba(113, 10, 83, .24);
  background: #fff;
}
.request-icon {
  width: 36px;
  height: 36px;
  display: grid;
  place-items: center;
  color: var(--mt-primary);
  font-family: Georgia, serif;
  font-weight: 800;
  border-radius: 11px;
  background: rgba(195, 106, 169, .12);
}
.request-icon.approved { color: #15803d; background: #e8f5ec; }
.request-icon.rejected { color: #b42318; background: #f9e9e7; }
.request-main,
.request-amount {
  min-width: 0;
}
.request-main strong,
.request-main small,
.request-amount strong,
.request-amount small {
  display: block;
}
.request-main strong {
  overflow: hidden;
  color: var(--mt-primary);
  font-size: 14px;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.request-main small,
.request-amount small {
  margin-top: 4px;
  color: var(--mt-muted);
  font-size: 11px;
}
.request-amount { text-align: right; }
.request-amount strong { color: var(--mt-primary); font-size: 14px; }
.row-arrow { color: var(--mt-accent); font-size: 22px; }
.form-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
}
@media (max-width: 980px) {
  .metric-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@media (max-width: 680px) {
  .page-intro { align-items: flex-start; flex-direction: column; padding: 20px; }
  .metric-grid { gap: 10px; }
  .metric-card { padding: 14px; }
  .list-panel { padding: 16px; }
  .panel-head { align-items: flex-start; flex-direction: column; }
  .request-row {
    grid-template-columns: 36px minmax(0, 1fr) 74px;
    gap: 10px;
  }
  .request-amount { display: none; }
  .row-arrow { display: none; }
  .form-grid { grid-template-columns: 1fr; gap: 0; }
}
</style>
