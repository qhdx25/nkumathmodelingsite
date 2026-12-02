<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { assessmentApi } from '@/api'
import type { AssessmentResult } from '@/types'
import { formatDate } from '@/utils/format'

const results = ref<AssessmentResult[]>([])
const loading = ref(false)

const averageRate = computed(() => {
  if (!results.value.length) return 0
  const total = results.value.reduce(
    (sum, item) => sum + item.score / item.max_score,
    0,
  )
  return Math.round((total / results.value.length) * 100)
})

async function load() {
  loading.value = true
  try {
    results.value = await assessmentApi.results()
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>

<template>
  <div class="page results-page" v-loading="loading">
    <h1 class="page-title">成绩查询</h1>
    <p class="page-desc">
      仅展示已批阅且仍为最新版本的测试成绩，同分同名次
    </p>

    <div v-if="results.length" class="summary-grid">
      <div class="summary-card">
        <span>已批阅测试</span>
        <strong>{{ results.length }}</strong>
      </div>
      <div class="summary-card">
        <span>平均得分率</span>
        <strong>{{ averageRate }}%</strong>
      </div>
      <div class="summary-card accent">
        <span>最佳名次</span>
        <strong>#{{ Math.min(...results.map((item) => item.rank)) }}</strong>
      </div>
    </div>

    <div v-if="results.length" class="result-list">
      <el-card v-for="item in results" :key="item.assessment_id" class="result-card">
        <div class="result-head">
          <div>
            <span class="result-kicker">ASSESSMENT RESULT</span>
            <h2>{{ item.title }}</h2>
          </div>
          <div class="rank-badge">
            <strong>#{{ item.rank }}</strong>
            <span>共 {{ item.participant_count }} 人</span>
          </div>
        </div>

        <div class="score-line">
          <div>
            <span>最终成绩</span>
            <strong>{{ item.score }}<small>/ {{ item.max_score }}</small></strong>
          </div>
          <el-progress
            :percentage="Math.round((item.score / item.max_score) * 100)"
            :stroke-width="10"
            :show-text="false"
            class="score-progress"
          />
        </div>

        <div class="result-meta">
          <span>有效版本：第 {{ item.submission_version }} 版</span>
          <span>批阅时间：{{ formatDate(item.graded_at) }}</span>
        </div>
        <blockquote>{{ item.comment || '教师未填写评语' }}</blockquote>
      </el-card>
    </div>
    <el-empty v-else description="暂无已批阅完成的测试成绩" />
  </div>
</template>

<style scoped>
.results-page { max-width: 1120px; }
.summary-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 14px;
  margin-bottom: 18px;
}
.summary-card {
  padding: 20px;
  border: 1px solid var(--mt-line);
  border-radius: 18px;
  background: rgba(255, 255, 255, .52);
  box-shadow: var(--mt-shadow);
}
.summary-card span, .summary-card strong { display: block; }
.summary-card span { color: var(--mt-muted); font-size: 12px; }
.summary-card strong { margin-top: 7px; color: var(--mt-primary); font-size: 30px; }
.summary-card.accent {
  color: #fff;
  background: linear-gradient(135deg, var(--mt-primary), var(--mt-primary-light));
}
.summary-card.accent span, .summary-card.accent strong { color: #fff; }
.result-list { display: grid; gap: 14px; }
.result-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 16px; }
.result-kicker { color: var(--mt-primary-light); font-size: 9px; font-weight: 800; letter-spacing: .15em; }
.result-head h2 { margin: 5px 0 0; color: var(--mt-primary); font-size: 20px; }
.rank-badge { text-align: right; }
.rank-badge strong { display: block; color: var(--mt-primary); font-size: 26px; line-height: 1; }
.rank-badge span { display: block; margin-top: 5px; color: var(--mt-muted); font-size: 10px; }
.score-line {
  display: grid;
  grid-template-columns: 160px minmax(0, 1fr);
  align-items: end;
  gap: 24px;
  margin-top: 22px;
}
.score-line span, .score-line > div > strong { display: block; }
.score-line span { color: var(--mt-muted); font-size: 11px; }
.score-line > div > strong { margin-top: 5px; color: var(--mt-primary); font-size: 34px; }
.score-line small { margin-left: 3px; color: var(--mt-muted); font-size: 12px; font-weight: 500; }
.score-progress { padding-bottom: 8px; }
.score-progress :deep(.el-progress-bar__inner) {
  background: linear-gradient(90deg, var(--mt-primary), var(--mt-accent));
}
.result-meta { display: flex; flex-wrap: wrap; gap: 18px; margin-top: 16px; color: var(--mt-muted); font-size: 11px; }
blockquote {
  margin: 14px 0 0;
  padding: 12px 14px;
  color: #55434f;
  font-size: 13px;
  line-height: 1.7;
  border-left: 3px solid var(--mt-accent);
  border-radius: 0 10px 10px 0;
  background: rgba(195, 106, 169, .07);
}
@media (max-width: 680px) {
  .summary-grid { grid-template-columns: 1fr; }
  .score-line { grid-template-columns: 1fr; }
}
</style>
