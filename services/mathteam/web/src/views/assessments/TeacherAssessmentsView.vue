<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import type { UploadUserFile } from 'element-plus'
import ElMessage from 'element-plus/es/components/message/index.mjs'
import ElMessageBox from 'element-plus/es/components/message-box/index.mjs'
import { assessmentApi } from '@/api'
import type { Assessment, AssessmentFileKind } from '@/types'
import {
  assessmentPhaseLabels,
  formatDate,
  formatFileSize,
} from '@/utils/format'

const assessments = ref<Assessment[]>([])
const loading = ref(false)
const saving = ref(false)
const uploading = ref<AssessmentFileKind | null>(null)
const formDialog = ref(false)
const materialDialog = ref(false)
const editingId = ref<number | null>(null)
const selected = ref<Assessment | null>(null)
const keyword = ref('')
const statusFilter = ref('')
const paperUpload = ref<UploadUserFile[]>([])
const bundleUpload = ref<UploadUserFile[]>([])

const form = reactive({
  title: '',
  description: '',
  instructions: '',
  startAt: null as Date | null,
  endAt: null as Date | null,
  maxScore: 100,
})

function phaseType(phase: string): 'success' | 'warning' | 'info' | 'danger' {
  if (phase === 'open') return 'success'
  if (phase === 'upcoming') return 'warning'
  if (phase === 'ended' || phase === 'closed') return 'info'
  return 'danger'
}

async function load() {
  loading.value = true
  try {
    assessments.value = await assessmentApi.teacherList({
      keyword: keyword.value || undefined,
      status: statusFilter.value || undefined,
    })
    if (selected.value) syncSelected()
  } finally {
    loading.value = false
  }
}

function syncSelected() {
  if (!selected.value) return
  selected.value =
    assessments.value.find((item) => item.id === selected.value?.id) ?? null
}

function openCreate() {
  editingId.value = null
  Object.assign(form, {
    title: '',
    description: '',
    instructions: '',
    startAt: new Date(Date.now() + 60 * 60 * 1000),
    endAt: new Date(Date.now() + 3 * 60 * 60 * 1000),
    maxScore: 100,
  })
  formDialog.value = true
}

function openEdit(item: Assessment) {
  editingId.value = item.id
  Object.assign(form, {
    title: item.title,
    description: item.description || '',
    instructions: item.instructions || '',
    startAt: new Date(item.start_at),
    endAt: new Date(item.end_at),
    maxScore: item.max_score,
  })
  formDialog.value = true
}

async function saveForm() {
  if (!form.title.trim()) {
    ElMessage.warning('请填写测试标题')
    return
  }
  if (!form.startAt || !form.endAt || form.endAt <= form.startAt) {
    ElMessage.warning('请选择正确的测试起止时间')
    return
  }
  saving.value = true
  try {
    const payload = {
      title: form.title.trim(),
      description: form.description || null,
      instructions: form.instructions || null,
      start_at: form.startAt.toISOString(),
      end_at: form.endAt.toISOString(),
      max_score: form.maxScore,
    }
    let item: Assessment
    if (editingId.value === null) {
      item = await assessmentApi.create(payload)
      ElMessage.success('测试草稿已创建，请上传试题和 ZIP 附件')
    } else {
      item = await assessmentApi.update(editingId.value, payload)
      ElMessage.success('测试信息已保存')
    }
    formDialog.value = false
    await load()
    selected.value =
      assessments.value.find((row) => row.id === item.id) ?? item
    if (item.status === 'draft') {
      paperUpload.value = []
      bundleUpload.value = []
      materialDialog.value = true
    }
  } finally {
    saving.value = false
  }
}

function openMaterials(item: Assessment) {
  selected.value = item
  paperUpload.value = []
  bundleUpload.value = []
  materialDialog.value = true
}

function firstRaw(files: UploadUserFile[]): File | null {
  const raw = files[0]?.raw
  return raw instanceof File ? raw : null
}

async function uploadMaterial(kind: AssessmentFileKind) {
  if (!selected.value) return
  const file = firstRaw(kind === 'paper' ? paperUpload.value : bundleUpload.value)
  if (!file) {
    ElMessage.warning('请先选择文件')
    return
  }
  uploading.value = kind
  try {
    await assessmentApi.uploadMaterial(selected.value.id, kind, file)
    ElMessage.success(kind === 'paper' ? '试题上传成功' : 'ZIP 附件上传成功')
    paperUpload.value = []
    bundleUpload.value = []
    await load()
  } finally {
    uploading.value = null
  }
}

async function removeMaterial(fileId: number) {
  if (!selected.value) return
  await ElMessageBox.confirm('确认删除这个测试文件？', '删除材料', {
    type: 'warning',
  })
  await assessmentApi.deleteMaterial(selected.value.id, fileId)
  ElMessage.success('文件已删除')
  await load()
}

async function publish(item: Assessment) {
  await ElMessageBox.confirm(
    '发布后测试材料将锁定，学生只能在设定时间内下载和提交，确认发布？',
    '发布测试',
    { type: 'warning' },
  )
  await assessmentApi.publish(item.id)
  ElMessage.success('测试已发布')
  materialDialog.value = false
  await load()
}

async function close(item: Assessment) {
  await ElMessageBox.confirm('关闭后学生将不能继续提交，确认关闭？', '关闭测试', {
    type: 'warning',
  })
  await assessmentApi.close(item.id)
  ElMessage.success('测试已关闭')
  await load()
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

onMounted(load)
</script>

<template>
  <div class="page teacher-assessments" v-loading="loading">
    <div class="flex-between">
      <div>
        <h1 class="page-title">发布测试</h1>
        <p class="page-desc">
          创建测试草稿，上传试题与 ZIP 补充附件，发布后学生可按时间进入
        </p>
      </div>
      <el-button type="primary" @click="openCreate">新建测试</el-button>
    </div>

    <el-card>
      <div class="teacher-toolbar">
        <el-input
          v-model="keyword"
          clearable
          placeholder="搜索测试名称或说明"
          style="width: 260px"
          @keyup.enter="load"
          @clear="load"
        />
        <el-select
          v-model="statusFilter"
          clearable
          placeholder="发布状态"
          style="width: 150px"
          @change="load"
        >
          <el-option label="草稿" value="draft" />
          <el-option label="已发布" value="published" />
          <el-option label="已关闭" value="closed" />
        </el-select>
        <el-button @click="load">查询</el-button>
      </div>
      <el-table :data="assessments" row-key="id">
        <el-table-column prop="id" label="ID" width="64" />
        <el-table-column label="测试" min-width="230">
          <template #default="{ row }">
            <strong class="test-title">{{ row.title }}</strong>
            <div class="muted">{{ row.description || '暂无说明' }}</div>
          </template>
        </el-table-column>
        <el-table-column label="开放时间" min-width="220">
          <template #default="{ row }">
            <div>{{ formatDate(row.start_at) }}</div>
            <div class="muted">至 {{ formatDate(row.end_at) }}</div>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="phaseType(row.phase)" size="small">
              {{ assessmentPhaseLabels[row.phase] }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="材料" width="90">
          <template #default="{ row }">
            <span :class="{ danger: row.files.length < 2 }">
              {{ row.files.length }}/2
            </span>
          </template>
        </el-table-column>
        <el-table-column label="提交 / 待阅 / 已阅" width="150">
          <template #default="{ row }">
            {{ row.submission_count }} / {{ row.pending_count }} / {{ row.graded_count }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="260" fixed="right">
          <template #default="{ row }">
            <div class="row-actions">
              <el-button
                v-if="row.status === 'draft'"
                link
                type="primary"
                @click="openEdit(row)"
              >
                编辑
              </el-button>
              <el-button
                v-if="row.status === 'draft'"
                link
                type="primary"
                @click="openMaterials(row)"
              >
                管理材料
              </el-button>
              <el-button
                v-if="row.status === 'draft'"
                link
                type="success"
                @click="publish(row)"
              >
                发布
              </el-button>
              <el-button
                v-if="row.status === 'published'"
                link
                type="danger"
                @click="close(row)"
              >
                关闭
              </el-button>
              <el-button
                v-if="row.status !== 'draft'"
                link
                type="primary"
                @click="openMaterials(row)"
              >
                查看材料
              </el-button>
            </div>
          </template>
        </el-table-column>
      </el-table>
      <el-empty v-if="!assessments.length" description="还没有创建线上测试" />
    </el-card>

    <el-dialog
      v-model="formDialog"
      :title="editingId === null ? '新建测试' : '编辑测试'"
      width="680px"
    >
      <el-form label-position="top">
        <el-form-item label="测试标题" required>
          <el-input v-model="form.title" maxlength="160" show-word-limit />
        </el-form-item>
        <el-form-item label="简要说明">
          <el-input
            v-model="form.description"
            type="textarea"
            :rows="2"
            maxlength="3000"
          />
        </el-form-item>
        <el-form-item label="作答说明">
          <el-input
            v-model="form.instructions"
            type="textarea"
            :rows="4"
            maxlength="8000"
          />
        </el-form-item>
        <div class="form-grid">
          <el-form-item label="开始时间" required>
            <el-date-picker
              v-model="form.startAt"
              type="datetime"
              placeholder="选择开始时间"
              style="width: 100%"
            />
          </el-form-item>
          <el-form-item label="结束时间" required>
            <el-date-picker
              v-model="form.endAt"
              type="datetime"
              placeholder="选择结束时间"
              style="width: 100%"
            />
          </el-form-item>
          <el-form-item label="满分">
            <el-input-number v-model="form.maxScore" :min="1" :max="1000" />
          </el-form-item>
        </div>
      </el-form>
      <template #footer>
        <el-button @click="formDialog = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="saveForm">
          保存
        </el-button>
      </template>
    </el-dialog>

    <el-dialog
      v-model="materialDialog"
      :title="selected ? `测试材料 · ${selected.title}` : '测试材料'"
      width="760px"
    >
      <template v-if="selected">
        <div class="material-summary">
          <el-tag :type="phaseType(selected.phase)" effect="dark">
            {{ assessmentPhaseLabels[selected.phase] }}
          </el-tag>
          <span>满分 {{ selected.max_score }}</span>
          <span>{{ formatDate(selected.start_at) }} 至 {{ formatDate(selected.end_at) }}</span>
        </div>

        <div class="material-file-list">
          <div v-for="file in selected.files" :key="file.id" class="material-file">
            <div>
              <el-tag size="small" :type="file.kind === 'paper' ? 'primary' : 'warning'">
                {{ file.kind === 'paper' ? '试题' : 'ZIP 附件' }}
              </el-tag>
              <strong>{{ file.name }}</strong>
              <span>{{ formatFileSize(file.size) }}</span>
            </div>
            <div>
              <el-button link type="primary" @click="downloadMaterial(file.id, file.name)">
                下载
              </el-button>
              <el-button
                v-if="selected.status === 'draft'"
                link
                type="danger"
                @click="removeMaterial(file.id)"
              >
                删除
              </el-button>
            </div>
          </div>
          <el-empty v-if="!selected.files.length" description="尚未上传测试材料" :image-size="64" />
        </div>

        <template v-if="selected.status === 'draft'">
          <div class="upload-grid">
            <section>
              <h4>试题文件</h4>
              <p>支持 PDF、DOC、DOCX 或 PNG/JPG/WEBP</p>
              <el-upload
                v-model:file-list="paperUpload"
                :auto-upload="false"
                :limit="1"
                accept=".pdf,.doc,.docx,.png,.jpg,.jpeg,.webp"
              >
                <el-button>选择试题</el-button>
              </el-upload>
              <el-button
                class="upload-action-button"
                type="primary"
                plain
                :loading="uploading === 'paper'"
                @click="uploadMaterial('paper')"
              >
                上传试题
              </el-button>
            </section>
            <section>
              <h4>补充附件</h4>
              <p>必须为 ZIP 压缩包</p>
              <el-upload
                v-model:file-list="bundleUpload"
                :auto-upload="false"
                :limit="1"
                accept=".zip"
              >
                <el-button>选择 ZIP</el-button>
              </el-upload>
              <el-button
                class="upload-action-button"
                type="primary"
                plain
                :loading="uploading === 'bundle'"
                @click="uploadMaterial('bundle')"
              >
                上传附件
              </el-button>
            </section>
          </div>
        </template>
      </template>
      <template #footer>
        <el-button @click="materialDialog = false">关闭</el-button>
        <el-button
          v-if="selected?.status === 'draft'"
          type="primary"
          @click="publish(selected)"
        >
          发布测试
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.teacher-assessments { max-width: 1420px; }
.teacher-toolbar {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-bottom: 16px;
  padding: 12px;
  border: 1px solid var(--mt-line);
  border-radius: 14px;
  background: rgba(255, 255, 255, .42);
}
.test-title { display: block; color: var(--mt-primary); }
.danger { color: #b42318; font-weight: 700; }
.row-actions { display: flex; flex-wrap: wrap; gap: 2px; }
.form-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0 14px;
}
.material-summary {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 12px;
  padding: 12px 14px;
  color: var(--mt-muted);
  font-size: 12px;
  border-radius: 14px;
  background: rgba(113, 10, 83, .05);
}
.material-file-list { display: grid; gap: 8px; margin-top: 16px; }
.material-file {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 11px 13px;
  border: 1px solid var(--mt-line);
  border-radius: 12px;
  background: rgba(255, 255, 255, .45);
}
.material-file > div { display: flex; align-items: center; gap: 9px; min-width: 0; }
.material-file strong { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: 12px; }
.material-file span { color: var(--mt-muted); font-size: 10px; }
.upload-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
  margin-top: 20px;
}
.upload-grid section {
  padding: 16px;
  border: 1px solid var(--mt-line);
  border-radius: 15px;
  background: rgba(255, 255, 255, .44);
}
.upload-grid h4 { margin: 0; color: var(--mt-primary); }
.upload-grid p { margin: 5px 0 12px; color: var(--mt-muted); font-size: 11px; }
.upload-grid .el-button { margin-top: 8px; }
.upload-grid .upload-action-button,
.upload-grid .upload-action-button:hover,
.upload-grid .upload-action-button:focus,
.upload-grid .upload-action-button:active {
  color: #fff !important;
}
@media (max-width: 720px) {
  .form-grid, .upload-grid { grid-template-columns: 1fr; }
}
</style>
