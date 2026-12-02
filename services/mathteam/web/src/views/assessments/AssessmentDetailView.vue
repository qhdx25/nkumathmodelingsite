<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import type { UploadRawFile, UploadUserFile } from 'element-plus'
import ElMessage from 'element-plus/es/components/message/index.mjs'
import { assessmentApi } from '@/api'
import type { Assessment, SubmissionFileOut } from '@/types'
import {
  assessmentPhaseLabels,
  formatDate,
  formatFileSize,
} from '@/utils/format'

const route = useRoute()
const router = useRouter()
const id = Number(route.params.id)
const assessment = ref<Assessment | null>(null)
const fileList = ref<UploadUserFile[]>([])
const loading = ref(false)
const submitting = ref(false)

const canSubmit = computed(() => assessment.value?.can_enter === true)
const paperFiles = computed(
  () => assessment.value?.files.filter((file) => file.kind === 'paper') ?? [],
)
const bundleFiles = computed(
  () => assessment.value?.files.filter((file) => file.kind === 'bundle') ?? [],
)

async function load() {
  loading.value = true
  try {
    assessment.value = await assessmentApi.detail(id)
  } finally {
    loading.value = false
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

async function downloadMaterial(fileId: number, filename: string) {
  const blob = await assessmentApi.downloadMaterial(fileId)
  saveBlob(blob, filename)
}

async function downloadAnswer(file: SubmissionFileOut) {
  const blob = await assessmentApi.downloadSubmissionFile(file.id)
  saveBlob(blob, file.name)
}

async function submit() {
  const files = fileList.value
    .map((item) => item.raw)
    .filter((file): file is UploadRawFile => file instanceof File)
  if (!files.length) {
    ElMessage.warning('请选择需要提交的作答文件')
    return
  }
  submitting.value = true
  try {
    const result = await assessmentApi.submit(id, files)
    ElMessage.success(`第 ${result.latest_version} 版提交成功，已作为最新答卷`)
    fileList.value = []
    await load()
  } finally {
    submitting.value = false
  }
}

onMounted(load)
</script>

<template>
  <div class="page detail-page" v-loading="loading">
    <el-button link type="primary" class="back-button" @click="router.push('/assessments')">
      返回测试列表
    </el-button>

    <template v-if="assessment">
      <div class="test-heading">
        <div>
          <div class="heading-tags">
            <el-tag :type="assessment.can_enter ? 'success' : 'info'" effect="dark">
              {{ assessmentPhaseLabels[assessment.phase] }}
            </el-tag>
            <span>满分 {{ assessment.max_score }}</span>
          </div>
          <h1>{{ assessment.title }}</h1>
          <p>{{ assessment.description || '暂无测试说明' }}</p>
        </div>
        <div class="deadline-card">
          <span>开放时间</span>
          <strong>{{ formatDate(assessment.start_at) }}</strong>
          <i>至</i>
          <strong>{{ formatDate(assessment.end_at) }}</strong>
        </div>
      </div>

      <div class="detail-grid">
        <div class="main-column">
          <el-card>
            <template #header>测试材料</template>
            <div v-if="canSubmit" class="material-groups">
              <section>
                <h3>试题文件</h3>
                <button
                  v-for="file in paperFiles"
                  :key="file.id"
                  class="material-item"
                  @click="downloadMaterial(file.id, file.name)"
                >
                  <span class="material-type">试题</span>
                  <span class="material-copy">
                    <strong>{{ file.name }}</strong>
                    <small>{{ formatFileSize(file.size) }} · 点击下载</small>
                  </span>
                </button>
              </section>
              <section>
                <h3>补充附件</h3>
                <button
                  v-for="file in bundleFiles"
                  :key="file.id"
                  class="material-item"
                  @click="downloadMaterial(file.id, file.name)"
                >
                  <span class="material-type">ZIP</span>
                  <span class="material-copy">
                    <strong>{{ file.name }}</strong>
                    <small>{{ formatFileSize(file.size) }} · 点击下载</small>
                  </span>
                </button>
              </section>
            </div>
            <el-empty v-else description="当前不在开放时间内，测试材料暂不可下载" />
          </el-card>

          <el-card class="mt-16">
            <template #header>作答说明</template>
            <div class="instructions">
              {{ assessment.instructions || '请按要求整理作答文件，并在截止时间前提交。' }}
            </div>
            <div class="policy-grid">
              <div><span>提交方式</span><strong>多文件上传</strong></div>
              <div><span>提交次数</span><strong>开放时间内可多次提交</strong></div>
              <div><span>有效版本</span><strong>最新一次提交</strong></div>
              <div><span>单文件上限</span><strong>50 MB</strong></div>
            </div>
          </el-card>

          <el-card class="mt-16">
            <template #header>提交作答</template>
            <template v-if="canSubmit">
              <el-upload
                v-model:file-list="fileList"
                drag
                multiple
                :auto-upload="false"
                :limit="10"
                class="submission-upload"
              >
                <div class="upload-copy">
                  <strong>将作答文件拖到此处，或点击选择</strong>
                  <span>支持各类文件，单次最多 10 个，每个不超过 50 MB</span>
                </div>
              </el-upload>
              <div class="submit-actions">
                <span class="muted">
                  重新提交会保留历史版本，但仅最新版本参与批阅与排名
                </span>
                <el-button
                  type="primary"
                  :loading="submitting"
                  :disabled="!fileList.length"
                  @click="submit"
                >
                  提交第 {{ (assessment.my_submission?.latest_version || 0) + 1 }} 版
                </el-button>
              </div>
            </template>
            <el-empty v-else description="当前不在测试开放时间内，不能提交答卷" />
          </el-card>
        </div>

        <aside class="side-column">
          <el-card>
            <template #header>我的提交</template>
            <template v-if="assessment.my_submission">
              <div class="version-badge">{{ assessment.my_submission.latest_version }}</div>
              <h3 class="version-title">当前有效版本</h3>
              <p class="muted">
                提交于 {{ formatDate(assessment.my_submission.submitted_at) }}
              </p>
              <div class="answer-files">
                <button
                  v-for="file in assessment.my_submission.files"
                  :key="file.id"
                  @click="downloadAnswer(file)"
                >
                  <strong>{{ file.name }}</strong>
                  <span>{{ formatFileSize(file.size) }}</span>
                </button>
              </div>
              <div
                v-if="assessment.my_submission.grade"
                class="grade-card"
              >
                <span>已批阅</span>
                <strong>
                  {{ assessment.my_submission.grade.score }}
                  <small>/ {{ assessment.max_score }}</small>
                </strong>
                <p>{{ assessment.my_submission.grade.comment || '教师未填写评语' }}</p>
              </div>
              <div v-else class="pending-card">最新版本等待教师批阅</div>
            </template>
            <el-empty v-else description="尚未提交作答" :image-size="72" />
          </el-card>
        </aside>
      </div>
    </template>
  </div>
</template>

<style scoped>
.detail-page { max-width: 1280px; }
.back-button { margin-bottom: 16px; }
.test-heading {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 310px;
  gap: 24px;
  padding: 26px;
  border: 1px solid var(--mt-line);
  border-radius: 22px;
  background:
    radial-gradient(circle at 100% 0%, rgba(195, 106, 169, .18), transparent 36%),
    rgba(255, 255, 255, .55);
  box-shadow: var(--mt-shadow);
}
.heading-tags { display: flex; align-items: center; gap: 12px; color: var(--mt-muted); font-size: 12px; }
.test-heading h1 { margin: 14px 0 8px; color: var(--mt-primary); font-size: 30px; }
.test-heading p { margin: 0; color: var(--mt-muted); line-height: 1.7; }
.deadline-card {
  padding: 18px;
  border: 1px solid rgba(113, 10, 83, .1);
  border-radius: 16px;
  background: rgba(255, 255, 255, .52);
}
.deadline-card span, .deadline-card strong { display: block; }
.deadline-card span { color: var(--mt-muted); font-size: 11px; letter-spacing: .08em; }
.deadline-card strong { margin-top: 7px; font-size: 13px; }
.deadline-card i { display: block; margin: 5px 0; color: var(--mt-muted); font-size: 11px; font-style: normal; }
.detail-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 330px;
  align-items: start;
  gap: 18px;
  margin-top: 18px;
}
.side-column { position: sticky; top: 18px; }
.material-groups { display: grid; gap: 20px; }
.material-groups h3 { margin: 0 0 10px; color: var(--mt-primary-light); font-size: 13px; }
.material-item {
  width: 100%;
  display: flex;
  align-items: center;
  gap: 12px;
  margin-top: 8px;
  padding: 13px;
  text-align: left;
  color: inherit;
  border: 1px solid var(--mt-line);
  border-radius: 14px;
  background: rgba(255, 255, 255, .48);
  cursor: pointer;
  transition: transform .18s ease, border-color .18s ease;
}
.material-item:hover { transform: translateY(-1px); border-color: rgba(113, 10, 83, .3); }
.material-type {
  flex: 0 0 auto;
  padding: 5px 8px;
  color: #fff;
  font-size: 10px;
  font-weight: 700;
  border-radius: 8px;
  background: linear-gradient(135deg, var(--mt-primary), var(--mt-accent));
}
.material-copy { min-width: 0; }
.material-copy strong, .material-copy small { display: block; }
.material-copy strong { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.material-copy small { margin-top: 3px; color: var(--mt-muted); }
.instructions { white-space: pre-wrap; color: #52424e; font-size: 14px; line-height: 1.8; }
.policy-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-top: 18px; }
.policy-grid div { padding: 10px; border-radius: 12px; background: rgba(113, 10, 83, .045); }
.policy-grid span, .policy-grid strong { display: block; }
.policy-grid span { color: var(--mt-muted); font-size: 10px; }
.policy-grid strong { margin-top: 4px; font-size: 12px; }
.submission-upload :deep(.el-upload-dragger) {
  padding: 34px 20px;
  border: 1px dashed rgba(113, 10, 83, .26);
  background: rgba(255, 255, 255, .42);
}
.upload-copy strong, .upload-copy span { display: block; }
.upload-copy strong { color: var(--mt-primary); }
.upload-copy span { margin-top: 7px; color: var(--mt-muted); font-size: 12px; }
.submit-actions { display: flex; align-items: center; justify-content: space-between; gap: 14px; margin-top: 16px; }
.version-badge {
  width: 54px;
  height: 54px;
  display: grid;
  place-items: center;
  color: #fff;
  font-size: 24px;
  font-weight: 800;
  border-radius: 17px;
  background: linear-gradient(135deg, var(--mt-primary), var(--mt-accent));
  box-shadow: 0 10px 24px rgba(113, 10, 83, .24);
}
.version-title { margin: 12px 0 2px; color: var(--mt-primary); }
.answer-files { display: grid; gap: 8px; margin-top: 14px; }
.answer-files button {
  padding: 10px;
  text-align: left;
  color: inherit;
  border: 1px solid var(--mt-line);
  border-radius: 11px;
  background: rgba(255, 255, 255, .46);
  cursor: pointer;
}
.answer-files strong, .answer-files span { display: block; overflow: hidden; text-overflow: ellipsis; }
.answer-files strong { font-size: 12px; }
.answer-files span { margin-top: 3px; color: var(--mt-muted); font-size: 10px; }
.grade-card { margin-top: 16px; padding: 14px; border-radius: 14px; background: rgba(75, 165, 107, .1); }
.grade-card > span { color: #327b4b; font-size: 11px; }
.grade-card > strong { display: block; margin-top: 5px; color: #27663c; font-size: 27px; }
.grade-card small { font-size: 12px; font-weight: 500; }
.grade-card p { margin: 8px 0 0; color: #4d6655; font-size: 12px; line-height: 1.6; }
.pending-card { margin-top: 16px; padding: 13px; color: var(--mt-muted); font-size: 12px; text-align: center; border-radius: 12px; background: rgba(113, 10, 83, .06); }
@media (max-width: 900px) {
  .test-heading, .detail-grid { grid-template-columns: 1fr; }
  .side-column { position: static; }
}
</style>
