<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import ElMessage from 'element-plus/es/components/message/index.mjs'
import { assessmentApi } from '@/api'
import type {
  Assessment,
  AssessmentStats,
  SubmissionDetail,
  SubmissionFileOut,
  TeacherSubmission,
} from '@/types'
import {
  assessmentPhaseLabels,
  formatDate,
  formatFileSize,
} from '@/utils/format'

const route = useRoute()
const router = useRouter()
const assessments = ref<Assessment[]>([])
const selectedId = ref<number | null>(null)
const submissions = ref<TeacherSubmission[]>([])
const stats = ref<AssessmentStats | null>(null)
const loading = ref(false)
const detailLoading = ref(false)
const grading = ref(false)
const pendingOnly = ref(true)
const drawerVisible = ref(false)
const detail = ref<SubmissionDetail | null>(null)
const score = ref<number | null>(null)
const comment = ref('')

const activeTab = computed(() =>
  route.meta.reviewTab === 'overview' ? 'overview' : 'grading',
)
const selectedAssessment = computed(
  () => assessments.value.find((item) => item.id === selectedId.value) ?? null,
)
const visibleSubmissions = computed(() =>
  activeTab.value === 'grading' && pendingOnly.value
    ? submissions.value.filter((item) => !item.is_graded)
    : submissions.value,
)

async function loadAssessments() {
  loading.value = true
  try {
    const all = await assessmentApi.teacherList()
    assessments.value = all.filter((item) => item.status !== 'draft')
    if (
      selectedId.value === null ||
      !assessments.value.some((item) => item.id === selectedId.value)
    ) {
      selectedId.value = assessments.value[0]?.id ?? null
    }
    await loadSubmissions()
  } finally {
    loading.value = false
  }
}

async function loadSubmissions() {
  if (selectedId.value === null) {
    submissions.value = []
    stats.value = null
    return
  }
  const [rows, summary] = await Promise.all([
    assessmentApi.teacherSubmissions(selectedId.value),
    assessmentApi.teacherStats(selectedId.value),
  ])
  submissions.value = rows
  stats.value = summary
}

function switchTab(tab: string | number | boolean | undefined) {
  router.push(
    tab === 'overview'
      ? '/assessments/overview'
      : '/assessments/grading',
  )
}

async function openSubmission(row: TeacherSubmission) {
  drawerVisible.value = true
  detailLoading.value = true
  try {
    detail.value = await assessmentApi.submissionDetail(row.submission_id)
    score.value = row.score ?? detail.value.grade?.score ?? null
    comment.value = detail.value.grade?.comment ?? ''
  } finally {
    detailLoading.value = false
  }
}

async function saveGrade() {
  if (!detail.value || score.value === null) {
    ElMessage.warning('请输入分数')
    return
  }
  grading.value = true
  try {
    await assessmentApi.grade(
      detail.value.id,
      score.value,
      comment.value,
    )
    ElMessage.success('批阅结果已保存，最新版本成绩已更新')
    drawerVisible.value = false
    await loadSubmissions()
    await loadAssessments()
  } finally {
    grading.value = false
  }
}

function saveBlob(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob)
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = filename
  anchor.click()
  window.setTimeout(() => URL.revokeObjectURL(url), 1000)
}

async function downloadFile(file: SubmissionFileOut) {
  const blob = await assessmentApi.downloadSubmissionFile(file.id)
  saveBlob(blob, file.name)
}

onMounted(loadAssessments)
</script>

<template>
  <div class="page review-page" v-loading="loading">
    <div class="flex-between">
      <div>
        <h1 class="page-title">
          {{ activeTab === 'grading' ? '批阅试卷' : '查看作答情况' }}
        </h1>
        <p class="page-desc">
          {{ activeTab === 'grading'
            ? '每位学生的最新提交版本为有效答卷，重新提交后需要重新批阅'
            : '查看提交、待批阅、已批阅和成绩分布情况' }}
        </p>
      </div>
      <el-radio-group :model-value="activeTab" @change="switchTab">
        <el-radio-button value="grading">批阅试卷</el-radio-button>
        <el-radio-button value="overview">作答情况</el-radio-button>
      </el-radio-group>
    </div>

    <div class="toolbar">
      <span class="muted">选择测试</span>
      <el-select
        v-model="selectedId"
        placeholder="选择已发布或已关闭的测试"
        style="width: 340px"
        @change="loadSubmissions"
      >
        <el-option
          v-for="item in assessments"
          :key="item.id"
          :label="item.title"
          :value="item.id"
        />
      </el-select>
      <el-tag v-if="selectedAssessment" size="small" effect="plain">
        {{ assessmentPhaseLabels[selectedAssessment.phase] }}
      </el-tag>
      <span v-if="selectedAssessment" class="muted">
        满分 {{ selectedAssessment.max_score }}
      </span>
    </div>

    <template v-if="selectedAssessment">
      <div class="stats-grid">
        <div><span>提交人数</span><strong>{{ stats?.submitted_count ?? 0 }}</strong></div>
        <div><span>待批阅</span><strong class="warn">{{ stats?.pending_count ?? 0 }}</strong></div>
        <div><span>已批阅</span><strong class="success">{{ stats?.graded_count ?? 0 }}</strong></div>
        <div><span>提交版本</span><strong>{{ stats?.submission_version_count ?? 0 }}</strong></div>
        <div><span>平均分</span><strong>{{ stats?.average_score ?? '—' }}</strong></div>
        <div><span>最高 / 最低</span><strong>{{ stats?.highest_score ?? '—' }} / {{ stats?.lowest_score ?? '—' }}</strong></div>
      </div>

      <el-card>
        <template #header>
          <div class="table-heading">
            <div>
              <strong>{{ activeTab === 'grading' ? '待批阅名单' : '全部作答记录' }}</strong>
              <span class="muted">按最新提交时间排序</span>
            </div>
            <label v-if="activeTab === 'grading'" class="pending-toggle">
              <input v-model="pendingOnly" type="checkbox" />
              仅显示待批阅
            </label>
          </div>
        </template>

        <el-table :data="visibleSubmissions" row-key="submission_id">
          <el-table-column label="学生" min-width="220">
            <template #default="{ row }">
              <div class="student-cell">
                <el-avatar :size="34">
                  {{ (row.student.real_name || row.student.username).slice(0, 1) }}
                </el-avatar>
                <div>
                  <strong>{{ row.student.real_name || row.student.username }}</strong>
                  <span>{{ row.student.student_number || row.student.username }} · {{ row.student.college || '未填写学院' }}</span>
                </div>
              </div>
            </template>
          </el-table-column>
          <el-table-column label="有效版本" width="100">
            <template #default="{ row }">
              第 {{ row.latest_version }} 版
            </template>
          </el-table-column>
          <el-table-column label="历史版本" width="100">
            <template #default="{ row }">{{ row.version_count }} 次</template>
          </el-table-column>
          <el-table-column label="文件" width="80">
            <template #default="{ row }">{{ row.file_count }} 个</template>
          </el-table-column>
          <el-table-column label="提交时间" min-width="160">
            <template #default="{ row }">{{ formatDate(row.submitted_at) }}</template>
          </el-table-column>
          <el-table-column label="状态 / 成绩" width="130">
            <template #default="{ row }">
              <el-tag :type="row.is_graded ? 'success' : 'warning'" size="small">
                {{ row.is_graded ? `${row.score} 分` : '待批阅' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="操作" width="100" fixed="right">
            <template #default="{ row }">
              <el-button link type="primary" @click="openSubmission(row)">
                {{ row.is_graded ? '复核' : '批阅' }}
              </el-button>
            </template>
          </el-table-column>
        </el-table>
        <el-empty v-if="!visibleSubmissions.length" description="暂无待处理作答" />
      </el-card>
    </template>
    <el-empty v-else description="请先发布至少一场线上测试" />

    <el-drawer v-model="drawerVisible" title="批阅答卷" size="620px">
      <div v-loading="detailLoading" class="drawer-body">
        <template v-if="detail && selectedAssessment">
          <div class="submission-heading">
            <div>
              <span class="result-kicker">SUBMISSION #{{ detail.id }}</span>
              <h2>第 {{ detail.latest_version }} 版为有效答卷</h2>
            </div>
            <el-tag :type="detail.is_graded ? 'success' : 'warning'" effect="dark">
              {{ detail.is_graded ? '已批阅' : '待批阅' }}
            </el-tag>
          </div>

          <section class="drawer-section">
            <h3>当前有效版本文件</h3>
            <button
              v-for="file in detail.files"
              :key="file.id"
              class="answer-file"
              @click="downloadFile(file)"
            >
              <div>
                <strong>{{ file.name }}</strong>
                <span>{{ formatFileSize(file.size) }}</span>
              </div>
              <span>下载</span>
            </button>
          </section>

          <section class="drawer-section">
            <h3>版本记录</h3>
            <el-timeline>
              <el-timeline-item
                v-for="version in detail.versions"
                :key="version.id"
                :timestamp="formatDate(version.submitted_at)"
                placement="top"
                :type="version.version_no === detail.latest_version ? 'primary' : 'info'"
              >
                <div class="version-row">
                  <strong>第 {{ version.version_no }} 版</strong>
                  <el-tag
                    v-if="version.version_no === detail.latest_version"
                    size="small"
                    type="success"
                  >
                    有效
                  </el-tag>
                  <span v-if="version.grade" class="muted">
                    曾评 {{ version.grade.score }} 分
                  </span>
                </div>
              </el-timeline-item>
            </el-timeline>
          </section>

          <section class="drawer-section grade-form">
            <h3>录入成绩</h3>
            <el-form label-position="top">
              <el-form-item :label="`得分（满分 ${selectedAssessment.max_score}）`" required>
                <el-input-number
                  v-model="score"
                  :min="0"
                  :max="selectedAssessment.max_score"
                  :precision="1"
                  :step="1"
                />
              </el-form-item>
              <el-form-item label="评语">
                <el-input
                  v-model="comment"
                  type="textarea"
                  :rows="5"
                  maxlength="5000"
                  placeholder="填写给学生的反馈"
                />
              </el-form-item>
            </el-form>
          </section>
        </template>
      </div>
      <template #footer>
        <el-button @click="drawerVisible = false">取消</el-button>
        <el-button type="primary" :loading="grading" @click="saveGrade">
          保存批阅
        </el-button>
      </template>
    </el-drawer>
  </div>
</template>

<style scoped>
.review-page { max-width: 1400px; }
.stats-grid {
  display: grid;
  grid-template-columns: repeat(6, minmax(0, 1fr));
  gap: 10px;
  margin-bottom: 16px;
}
.stats-grid div {
  padding: 15px;
  border: 1px solid var(--mt-line);
  border-radius: 15px;
  background: rgba(255, 255, 255, .5);
}
.stats-grid span, .stats-grid strong { display: block; }
.stats-grid span { color: var(--mt-muted); font-size: 10px; }
.stats-grid strong { margin-top: 7px; color: var(--mt-primary); font-size: 22px; }
.stats-grid .warn { color: #9a6700; }
.stats-grid .success { color: #27834b; }
.table-heading { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
.table-heading strong, .table-heading span { display: block; }
.table-heading span { margin-top: 3px; font-weight: 400; }
.pending-toggle { display: flex; align-items: center; gap: 7px; color: var(--mt-muted); font-size: 12px; }
.student-cell { display: flex; align-items: center; gap: 10px; }
.student-cell strong, .student-cell span { display: block; }
.student-cell strong { font-size: 13px; }
.student-cell span { margin-top: 3px; color: var(--mt-muted); font-size: 10px; }
.drawer-body { min-height: 300px; }
.submission-heading { display: flex; align-items: flex-start; justify-content: space-between; gap: 14px; }
.result-kicker { color: var(--mt-primary-light); font-size: 9px; font-weight: 800; letter-spacing: .14em; }
.submission-heading h2 { margin: 5px 0 0; color: var(--mt-primary); font-size: 20px; }
.drawer-section { margin-top: 24px; padding-top: 20px; border-top: 1px solid var(--mt-line); }
.drawer-section h3 { margin: 0 0 12px; color: var(--mt-primary); font-size: 14px; }
.answer-file {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-top: 8px;
  padding: 11px 13px;
  text-align: left;
  color: inherit;
  border: 1px solid var(--mt-line);
  border-radius: 12px;
  background: rgba(255, 255, 255, .48);
  cursor: pointer;
}
.answer-file strong, .answer-file div span { display: block; }
.answer-file strong { font-size: 12px; }
.answer-file div span { margin-top: 3px; color: var(--mt-muted); font-size: 10px; }
.answer-file > span { color: var(--mt-primary); font-size: 11px; font-weight: 700; }
.version-row { display: flex; align-items: center; gap: 9px; }
.grade-form { padding-bottom: 20px; }
@media (max-width: 1080px) {
  .stats-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }
}
@media (max-width: 600px) {
  .stats-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .table-heading { align-items: flex-start; flex-direction: column; }
}
</style>
