<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { Search } from '@element-plus/icons-vue'
import { assessmentApi } from '@/api'
import type { Assessment } from '@/types'
import {
  assessmentPhaseLabels,
  formatDate,
  formatFileSize,
} from '@/utils/format'

const router = useRouter()
const assessments = ref<Assessment[]>([])
const loading = ref(false)
const keyword = ref('')
const phase = ref('')
const now = ref(Date.now())
const clock = window.setInterval(() => { now.value = Date.now() }, 60_000)

const openCount = computed(
  () => assessments.value.filter((item) => item.can_enter).length,
)

function phaseType(phase: string): 'success' | 'warning' | 'info' | 'danger' {
  if (phase === 'open') return 'success'
  if (phase === 'upcoming') return 'warning'
  if (phase === 'ended' || phase === 'closed') return 'info'
  return 'danger'
}

async function load() {
  loading.value = true
  try {
    assessments.value = await assessmentApi.list({
      keyword: keyword.value || undefined,
      phase: phase.value || undefined,
    })
  } finally {
    loading.value = false
  }
}

function enter(item: Assessment) {
  if (item.can_enter) router.push(`/assessments/${item.id}`)
}

function deadlineText(item: Assessment): string {
  if (item.phase === 'open') {
    const minutes = Math.max(
      0,
      Math.floor((new Date(item.end_at).getTime() - now.value) / 60_000),
    )
    if (minutes < 60) return `剩余 ${minutes} 分钟`
    if (minutes < 24 * 60) return `剩余 ${Math.floor(minutes / 60)} 小时`
    return `剩余 ${Math.floor(minutes / (24 * 60))} 天`
  }
  if (item.phase === 'upcoming') return '尚未开始'
  if (item.phase === 'ended') return '已到截止时间'
  return '已关闭'
}

onMounted(load)
onUnmounted(() => window.clearInterval(clock))
</script>

<template>
  <div class="page assessment-page" v-loading="loading">
    <div class="flex-between page-intro">
      <div>
        <h1 class="page-title">测试列表</h1>
        <p class="page-desc">
          在开放时间内下载试题并提交作答，重新提交会生成新版本
        </p>
      </div>
      <div class="intro-mark">
        <strong>{{ openCount }}</strong>
        <span>场正在进行</span>
      </div>
    </div>

    <div class="toolbar">
      <el-input
        v-model="keyword"
        clearable
        :prefix-icon="Search"
        placeholder="搜索测试名称或说明"
        style="width: 260px"
        @keyup.enter="load"
        @clear="load"
      />
      <el-radio-group v-model="phase" @change="load">
        <el-radio-button value="">全部</el-radio-button>
        <el-radio-button value="open">进行中</el-radio-button>
        <el-radio-button value="upcoming">未开始</el-radio-button>
        <el-radio-button value="ended">已结束</el-radio-button>
      </el-radio-group>
      <el-button @click="load">查询</el-button>
    </div>

    <div v-if="assessments.length" class="assessment-grid">
      <el-card
        v-for="item in assessments"
        :key="item.id"
        class="assessment-card"
        shadow="never"
      >
        <div class="card-top">
          <el-tag :type="phaseType(item.phase)" effect="dark" size="small">
            {{ assessmentPhaseLabels[item.phase] }}
          </el-tag>
          <span class="max-score">满分 {{ item.max_score }}</span>
        </div>

        <h2>{{ item.title }}</h2>
        <p class="description">{{ item.description || '暂无测试说明' }}</p>

        <div class="time-window">
          <div>
            <span>开始时间</span>
            <strong>{{ formatDate(item.start_at) }}</strong>
          </div>
          <div>
            <span>截止时间</span>
            <strong>{{ formatDate(item.end_at) }}</strong>
          </div>
        </div>

        <div class="file-row">
          <div v-for="file in item.files" :key="file.id" class="file-chip">
            <span>{{ file.kind === 'paper' ? '试题' : '附件' }}</span>
            <div>
              <strong>{{ file.name }}</strong>
              <small>{{ formatFileSize(file.size) }}</small>
            </div>
          </div>
        </div>

        <div class="submission-line">
          <template v-if="item.my_submission">
            <span>已提交第 {{ item.my_submission.latest_version }} 版</span>
            <el-tag
              :type="item.my_submission.is_graded ? 'success' : 'info'"
              size="small"
            >
              {{ item.my_submission.is_graded ? '已批阅' : '待批阅' }}
            </el-tag>
          </template>
          <span v-else class="muted">尚未提交</span>
        </div>

        <div class="card-actions">
          <span class="muted">
            {{ deadlineText(item) }}
          </span>
          <el-button
            type="primary"
            :disabled="!item.can_enter"
            @click="enter(item)"
          >
            进入测试
          </el-button>
        </div>
      </el-card>
    </div>
    <el-empty v-else description="暂无已发布的线上测试" />
  </div>
</template>

<style scoped>
.assessment-page { max-width: 1320px; }
.page-intro { margin-bottom: 22px; }
.intro-mark {
  min-width: 142px;
  padding: 14px 18px;
  text-align: right;
  border: 1px solid var(--mt-line);
  border-radius: 16px;
  background: rgba(255, 255, 255, .48);
}
.intro-mark strong { display: block; color: var(--mt-primary); font-size: 28px; line-height: 1; }
.intro-mark span { display: block; margin-top: 6px; color: var(--mt-muted); font-size: 12px; }
.assessment-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(360px, 1fr));
  gap: 18px;
}
.assessment-card { height: 100%; }
.card-top, .submission-line, .card-actions { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
.max-score { color: var(--mt-primary-light); font-size: 12px; font-weight: 700; }
h2 { margin: 20px 0 8px; color: var(--mt-primary); font-size: 20px; }
.description {
  min-height: 42px;
  margin: 0;
  color: var(--mt-muted);
  font-size: 13px;
  line-height: 1.65;
}
.time-window {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
  margin: 18px 0;
  padding: 12px;
  border: 1px solid rgba(113, 10, 83, .08);
  border-radius: 14px;
  background: rgba(255, 255, 255, .45);
}
.time-window span, .time-window strong { display: block; }
.time-window span { color: var(--mt-muted); font-size: 10px; }
.time-window strong { margin-top: 4px; font-size: 12px; }
.file-row { display: flex; flex-direction: column; gap: 7px; min-height: 44px; }
.file-chip { display: flex; align-items: center; gap: 10px; min-width: 0; }
.file-chip > span {
  flex: 0 0 auto;
  padding: 3px 7px;
  color: var(--mt-primary);
  font-size: 10px;
  border-radius: 7px;
  background: rgba(113, 10, 83, .08);
}
.file-chip div { display: flex; min-width: 0; flex: 1; justify-content: space-between; gap: 8px; }
.file-chip strong { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: 12px; }
.file-chip small { flex: 0 0 auto; color: var(--mt-muted); }
.submission-line { margin-top: 18px; padding-top: 14px; border-top: 1px dashed var(--mt-line); font-size: 12px; }
.card-actions { margin-top: 18px; }
.card-actions > span { font-size: 11px; }
@media (max-width: 620px) {
  .assessment-grid { grid-template-columns: 1fr; }
  .page-intro { align-items: flex-start; gap: 12px; }
}
</style>
