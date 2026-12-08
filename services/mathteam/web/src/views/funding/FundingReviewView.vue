<script setup lang="ts">
import { onMounted, ref } from 'vue'
import ElMessage from 'element-plus/es/components/message/index.mjs'
import { fundingApi } from '@/api'
import type {
  FundingCategory,
  FundingRequestDetail,
  FundingStats,
  FundingStatus,
} from '@/types'
import {
  formatCurrency,
  formatDate,
  fundingCategoryLabels,
  label,
} from '@/utils/format'
import FundingDetailDrawer from './FundingDetailDrawer.vue'

const items = ref<FundingRequestDetail[]>([])
const stats = ref<FundingStats>({
  total: 0,
  pending: 0,
  approved: 0,
  rejected: 0,
  approved_amount: 0,
})
const loading = ref(false)
const reviewing = ref(false)
const currentPage = ref(1)
const total = ref(0)
const pageSize = 20
const statusFilter = ref<FundingStatus | ''>('pending')
const categoryFilter = ref<FundingCategory | ''>('')
const keyword = ref('')
const detailVisible = ref(false)
const selected = ref<FundingRequestDetail | null>(null)
const reviewVisible = ref(false)
const reviewTarget = ref<FundingRequestDetail | null>(null)
const reviewDecision = ref<'approve' | 'reject'>('approve')
const reviewNote = ref('')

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
    const [page, statistic] = await Promise.all([
      fundingApi.adminRequests({
        status: statusFilter.value,
        category: categoryFilter.value,
        keyword: keyword.value.trim(),
        skip: (currentPage.value - 1) * pageSize,
        limit: pageSize,
      }),
      fundingApi.stats(),
    ])
    items.value = page.items
    total.value = page.total
    stats.value = statistic
  } finally {
    loading.value = false
  }
}

function search() {
  currentPage.value = 1
  load()
}

function changePage(page: number) {
  currentPage.value = page
  load()
}

function openDetail(request: FundingRequestDetail) {
  selected.value = request
  detailVisible.value = true
}

function openReview(request: FundingRequestDetail, decision: 'approve' | 'reject') {
  reviewTarget.value = request
  reviewDecision.value = decision
  reviewNote.value = ''
  reviewVisible.value = true
}

async function submitReview() {
  if (!reviewTarget.value) return
  if (reviewDecision.value === 'reject' && !reviewNote.value.trim()) {
    ElMessage.warning('拒绝申请时必须填写审批意见')
    return
  }
  reviewing.value = true
  try {
    await fundingApi.review(
      reviewTarget.value.id,
      reviewDecision.value,
      reviewNote.value.trim() || undefined,
    )
    ElMessage.success(reviewDecision.value === 'approve' ? '申请已通过' : '申请已拒绝')
    reviewVisible.value = false
    await load()
  } finally {
    reviewing.value = false
  }
}

onMounted(load)
</script>

<template>
  <div v-loading="loading" class="review-page">
    <section class="review-intro">
      <div>
        <span class="eyebrow">APPROVAL CENTER</span>
        <h2>审批队列</h2>
        <p>审核成员提交的资金申请，审批结果会实时写入申请进度并通知申请人。</p>
      </div>
      <div class="pending-orbit">
        <span>待处理</span>
        <strong>{{ stats.pending }}</strong>
        <small>笔申请等待审批</small>
      </div>
    </section>

    <section class="stats-strip">
      <div>
        <span>全部申请</span>
        <strong>{{ stats.total }}</strong>
      </div>
      <div>
        <span>审批中</span>
        <strong class="amber">{{ stats.pending }}</strong>
      </div>
      <div>
        <span>已通过</span>
        <strong class="green">{{ stats.approved }}</strong>
      </div>
      <div>
        <span>已拒绝</span>
        <strong class="red">{{ stats.rejected }}</strong>
      </div>
      <div>
        <span>批准金额</span>
        <strong class="amount">{{ formatCurrency(stats.approved_amount) }}</strong>
      </div>
    </section>

    <section class="queue-panel">
      <div class="queue-toolbar">
        <div class="filter-group">
          <el-select
            v-model="statusFilter"
            placeholder="全部状态"
            clearable
            style="width: 132px"
            @change="search"
          >
            <el-option label="待审批" value="pending" />
            <el-option label="已通过" value="approved" />
            <el-option label="已拒绝" value="rejected" />
          </el-select>
          <el-select
            v-model="categoryFilter"
            placeholder="全部类型"
            clearable
            style="width: 132px"
            @change="search"
          >
            <el-option
              v-for="item in categories"
              :key="item.value"
              :label="item.text"
              :value="item.value"
            />
          </el-select>
          <el-input
            v-model="keyword"
            clearable
            placeholder="搜索申请名称、用途或申请人"
            style="width: min(310px, 100%)"
            @keyup.enter="search"
            @clear="search"
          />
          <el-button type="primary" @click="search">查询</el-button>
        </div>
        <span class="result-count">共 {{ total }} 条记录</span>
      </div>

      <el-table :data="items" row-key="id" class="approval-table">
        <el-table-column label="申请" min-width="230">
          <template #default="{ row }">
            <button class="title-button" @click="openDetail(row)">
              <strong>{{ row.title }}</strong>
              <span>REQ-{{ String(row.id).padStart(6, '0') }} · {{ label(row.category) }}</span>
            </button>
          </template>
        </el-table-column>
        <el-table-column label="申请人" min-width="145">
          <template #default="{ row }">
            <div class="person-cell">
              <strong>{{ row.applicant.real_name || row.applicant.username }}</strong>
              <span>{{ row.applicant.college || row.applicant.school || '未填写单位' }}</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="金额" width="130" align="right">
          <template #default="{ row }">
            <strong class="money">{{ formatCurrency(row.amount) }}</strong>
          </template>
        </el-table-column>
        <el-table-column label="预计使用" width="112">
          <template #default="{ row }">{{ row.expected_date || '未填写' }}</template>
        </el-table-column>
        <el-table-column label="状态" width="92">
          <template #default="{ row }">
            <el-tag :type="statusType(row.status)" effect="light">
              {{ label(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="提交时间" width="152">
          <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="178" fixed="right">
          <template #default="{ row }">
            <div v-if="row.status === 'pending'" class="actions">
              <el-button link type="success" @click="openReview(row, 'approve')">通过</el-button>
              <el-button link type="danger" @click="openReview(row, 'reject')">拒绝</el-button>
            </div>
            <el-button v-else link type="primary" @click="openDetail(row)">查看详情</el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-empty v-if="!items.length" description="当前筛选条件下没有资金申请" />
      <div v-if="total > pageSize" class="pagination">
        <el-pagination
          background
          layout="prev, pager, next"
          :current-page="currentPage"
          :page-size="pageSize"
          :total="total"
          @current-change="changePage"
        />
      </div>
    </section>

    <FundingDetailDrawer v-model="detailVisible" :request="selected" />

    <el-dialog
      v-model="reviewVisible"
      :title="reviewDecision === 'approve' ? '通过资金申请' : '拒绝资金申请'"
      width="min(520px, 94vw)"
    >
      <div v-if="reviewTarget" class="review-summary">
        <div>
          <strong>{{ reviewTarget.title }}</strong>
          <span>{{ reviewTarget.applicant.real_name || reviewTarget.applicant.username }}</span>
        </div>
        <strong class="money">{{ formatCurrency(reviewTarget.amount) }}</strong>
      </div>
      <el-form label-position="top" class="review-form">
        <el-form-item :label="reviewDecision === 'reject' ? '审批意见（必填）' : '审批意见'">
          <el-input
            v-model="reviewNote"
            type="textarea"
            :rows="4"
            maxlength="500"
            show-word-limit
            :placeholder="reviewDecision === 'reject' ? '请说明拒绝原因' : '可填写审批备注'"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="reviewVisible = false">取消</el-button>
        <el-button
          :type="reviewDecision === 'approve' ? 'success' : 'danger'"
          :loading="reviewing"
          @click="submitReview"
        >
          {{ reviewDecision === 'approve' ? '确认通过' : '确认拒绝' }}
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.review-page { min-height: 520px; }
.review-intro {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 30px;
  padding: 27px 30px;
  overflow: hidden;
  color: #fff;
  border-radius: 20px;
  background:
    radial-gradient(circle at 78% 22%, rgba(236, 170, 218, .32), transparent 24%),
    linear-gradient(118deg, #40062f 0%, #710a53 52%, #9b3f7f 100%);
  box-shadow: 0 18px 40px rgba(66, 17, 53, .17);
}
.review-intro::after {
  content: '';
  position: absolute;
  width: 220px;
  height: 220px;
  right: -40px;
  top: -125px;
  border: 1px solid rgba(255, 255, 255, .2);
  border-radius: 50%;
  box-shadow: 0 0 0 48px rgba(255,255,255,.025);
}
.eyebrow {
  color: #f2c5e5;
  font-size: 10px;
  font-weight: 800;
  letter-spacing: .17em;
}
.review-intro h2 {
  margin: 8px 0 7px;
  font-size: 24px;
}
.review-intro p {
  margin: 0;
  max-width: 620px;
  color: rgba(255, 255, 255, .9);
  font-size: 13px;
  line-height: 1.7;
}
.pending-orbit {
  position: relative;
  z-index: 1;
  flex: 0 0 150px;
  padding: 15px 17px;
  border: 1px solid rgba(255, 255, 255, .24);
  border-radius: 15px;
  background: rgba(44, 4, 33, .2);
  backdrop-filter: blur(8px);
}
.pending-orbit span,
.pending-orbit small {
  display: block;
  color: rgba(255, 255, 255, .72);
  font-size: 10px;
}
.pending-orbit strong {
  display: block;
  margin: 4px 0;
  color: #fff;
  font-size: 31px;
}
.stats-strip {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  margin-top: 16px;
  overflow: hidden;
  border: 1px solid var(--mt-line);
  border-radius: 16px;
  background: var(--mt-glass);
  backdrop-filter: blur(18px) saturate(130%);
  box-shadow: var(--mt-shadow), inset 0 1px rgba(255, 255, 255, .9);
}
.stats-strip > div {
  padding: 15px 18px;
  border-right: 1px solid rgba(113, 10, 83, .09);
}
.stats-strip > div:last-child { border-right: 0; }
.stats-strip span,
.stats-strip strong { display: block; }
.stats-strip span { color: var(--mt-muted); font-size: 10px; }
.stats-strip strong {
  margin-top: 4px;
  color: var(--mt-primary);
  font-size: 21px;
}
.stats-strip strong.amber { color: #8a5a00; }
.stats-strip strong.green { color: #15803d; }
.stats-strip strong.red { color: #b42318; }
.stats-strip strong.amount { font-size: 17px; }
.queue-panel {
  margin-top: 16px;
  padding: 20px;
  border: 1px solid var(--mt-line);
  border-radius: 18px;
  background: var(--mt-glass);
  backdrop-filter: blur(18px) saturate(130%);
  box-shadow: var(--mt-shadow), inset 0 1px rgba(255, 255, 255, .9);
}
.queue-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 16px;
}
.filter-group {
  display: flex;
  flex-wrap: wrap;
  gap: 9px;
}
.result-count { flex: 0 0 auto; color: var(--mt-muted); font-size: 11px; }
.title-button {
  display: block;
  width: 100%;
  padding: 0;
  color: inherit;
  text-align: left;
  border: 0;
  background: transparent;
  cursor: pointer;
}
.title-button strong,
.title-button span,
.person-cell strong,
.person-cell span {
  display: block;
}
.title-button strong { color: var(--mt-primary); font-size: 13px; }
.title-button:hover strong { color: var(--mt-primary-light); }
.title-button span,
.person-cell span {
  margin-top: 3px;
  color: var(--mt-muted);
  font-size: 10px;
}
.person-cell strong { color: #5f4d5b; font-size: 12px; }
.money { color: var(--mt-primary); font-size: 13px; }
.actions { display: flex; align-items: center; }
.pagination { display: flex; justify-content: flex-end; margin-top: 16px; }
.review-summary {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 18px;
  padding: 15px;
  margin-bottom: 18px;
  border: 1px solid var(--mt-line);
  border-radius: 13px;
  background: rgba(241, 232, 238, .75);
}
.review-summary strong,
.review-summary span { display: block; }
.review-summary span {
  margin-top: 4px;
  color: var(--mt-muted);
  font-size: 11px;
}
.review-form :deep(.el-form-item) { margin-bottom: 0; }
@media (max-width: 1050px) {
  .stats-strip { grid-template-columns: repeat(3, 1fr); }
  .stats-strip > div:nth-child(3) { border-right: 0; }
}
@media (max-width: 760px) {
  .review-intro { align-items: flex-start; flex-direction: column; padding: 21px; }
  .pending-orbit { width: 100%; }
  .stats-strip { grid-template-columns: repeat(2, 1fr); }
  .stats-strip > div { border-right: 0; }
  .queue-panel { padding: 14px; overflow-x: auto; }
  .queue-toolbar { align-items: flex-start; flex-direction: column; }
  .result-count { display: none; }
  .filter-group { width: 100%; }
}
</style>
