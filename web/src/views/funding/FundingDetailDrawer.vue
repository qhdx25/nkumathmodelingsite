<script setup lang="ts">
import { computed } from 'vue'
import type { FundingRequestDetail } from '@/types'
import { formatCurrency, formatDate, label } from '@/utils/format'

const props = defineProps<{
  modelValue: boolean
  request: FundingRequestDetail | null
}>()

const emit = defineEmits<{
  'update:modelValue': [value: boolean]
}>()

const timelineLabels: Record<string, string> = {
  submitted: '提交申请',
  approved: '审批通过',
  rejected: '审批拒绝',
}

const statusType = computed(() => {
  if (props.request?.status === 'approved') return 'success'
  if (props.request?.status === 'rejected') return 'danger'
  return 'warning'
})

function eventType(action: string): 'primary' | 'success' | 'danger' {
  if (action === 'approved') return 'success'
  if (action === 'rejected') return 'danger'
  return 'primary'
}
</script>

<template>
  <el-drawer
    :model-value="modelValue"
    size="min(560px, 94vw)"
    title="资金申请详情"
    @update:model-value="emit('update:modelValue', $event)"
  >
    <div v-if="request" class="detail">
      <div class="detail-hero">
        <div>
          <span class="request-number">REQ-{{ String(request.id).padStart(6, '0') }}</span>
          <h2>{{ request.title }}</h2>
        </div>
        <el-tag :type="statusType" effect="dark">
          {{ label(request.status) }}
        </el-tag>
      </div>

      <div class="amount-panel">
        <span>申请金额</span>
        <strong>{{ formatCurrency(request.amount) }}</strong>
        <small>{{ label(request.category) }}</small>
      </div>

      <div class="meta-grid">
        <div>
          <span>申请人</span>
          <strong>{{ request.applicant.real_name || request.applicant.username }}</strong>
        </div>
        <div>
          <span>所属单位</span>
          <strong>{{ request.applicant.college || request.applicant.school || '未填写' }}</strong>
        </div>
        <div>
          <span>提交时间</span>
          <strong>{{ formatDate(request.created_at) }}</strong>
        </div>
        <div>
          <span>预计使用日期</span>
          <strong>{{ request.expected_date || '未填写' }}</strong>
        </div>
      </div>

      <section class="text-section">
        <h3>申请用途</h3>
        <p>{{ request.purpose }}</p>
      </section>
      <section v-if="request.budget_details" class="text-section">
        <h3>预算明细</h3>
        <p class="preserve-lines">{{ request.budget_details }}</p>
      </section>
      <section v-if="request.review_note" class="review-note">
        <h3>审批意见</h3>
        <p>{{ request.review_note }}</p>
      </section>

      <section class="timeline-section">
        <h3>审批进度</h3>
        <el-timeline>
          <el-timeline-item
            v-for="event in request.timeline"
            :key="event.id"
            :timestamp="formatDate(event.created_at)"
            :type="eventType(event.action)"
            placement="top"
          >
            <div class="timeline-card">
              <strong>{{ timelineLabels[event.action] || event.action }}</strong>
              <span>{{ event.operator.real_name || event.operator.username }}</span>
              <p v-if="event.note">{{ event.note }}</p>
            </div>
          </el-timeline-item>
        </el-timeline>
      </section>
    </div>
    <el-empty v-else description="未选择申请" />
  </el-drawer>
</template>

<style scoped>
.detail { padding: 2px 4px 20px; }
.detail-hero {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
}
.request-number {
  color: var(--mt-primary-light);
  font-size: 11px;
  font-weight: 800;
  letter-spacing: .12em;
}
.detail-hero h2 {
  margin: 7px 0 0;
  color: var(--mt-primary);
  font-size: 22px;
}
.amount-panel {
  margin-top: 22px;
  padding: 20px;
  border: 1px solid var(--mt-line);
  border-radius: 16px;
  background:
    radial-gradient(circle at 92% 10%, rgba(195, 106, 169, .18), transparent 35%),
    rgba(255, 255, 255, .58);
}
.amount-panel span,
.amount-panel small {
  display: block;
  color: var(--mt-muted);
  font-size: 12px;
}
.amount-panel strong {
  display: block;
  margin: 5px 0;
  color: var(--mt-primary);
  font-size: 30px;
}
.meta-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 1px;
  margin-top: 16px;
  overflow: hidden;
  border: 1px solid var(--mt-line);
  border-radius: 14px;
  background: rgba(113, 10, 83, .09);
}
.meta-grid div {
  padding: 13px 15px;
  background: rgba(255,255,255,.82);
}
.meta-grid span,
.meta-grid strong {
  display: block;
}
.meta-grid span {
  color: var(--mt-muted);
  font-size: 11px;
}
.meta-grid strong {
  margin-top: 4px;
  color: #5f4d5b;
  font-size: 13px;
}
.text-section,
.review-note,
.timeline-section {
  margin-top: 24px;
}
.text-section h3,
.review-note h3,
.timeline-section h3 {
  margin: 0 0 9px;
  color: var(--mt-primary);
  font-size: 14px;
}
.text-section p,
.review-note p {
  margin: 0;
  color: #5f4d5b;
  font-size: 14px;
  line-height: 1.8;
}
.preserve-lines { white-space: pre-wrap; }
.review-note {
  padding: 15px;
  border-left: 3px solid var(--mt-accent);
  border-radius: 0 12px 12px 0;
  background: rgba(241, 232, 238, .75);
}
.timeline-card {
  padding: 12px 14px;
  border: 1px solid var(--mt-line);
  border-radius: 12px;
  background: rgba(255, 255, 255, .7);
}
.timeline-card strong,
.timeline-card span {
  display: block;
}
.timeline-card strong { color: var(--mt-primary); font-size: 14px; }
.timeline-card span { margin-top: 3px; color: var(--mt-muted); font-size: 11px; }
.timeline-card p {
  margin: 8px 0 0;
  color: #5f4d5b;
  font-size: 13px;
  line-height: 1.6;
}
@media (max-width: 560px) {
  .meta-grid { grid-template-columns: 1fr; }
}
</style>
