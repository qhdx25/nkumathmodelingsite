<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, type UploadFile } from 'element-plus'
import { Download, Search, UploadFilled, View } from '@element-plus/icons-vue'
import { documentApi } from '@/api'
import { useUserStore } from '@/stores/user'
import type { DocumentCategory, DocumentOut } from '@/types'
import {
  documentCategoryLabels,
  formatDate,
  formatFileSize,
} from '@/utils/format'

const store = useUserStore()
const loading = ref(false)
const saving = ref(false)
const items = ref<DocumentOut[]>([])
const total = ref(0)
const keyword = ref('')
const category = ref<DocumentCategory | ''>('')
const projectId = ref<number | null>(null)
const tag = ref('')
const previewVisible = ref(false)
const uploadVisible = ref(false)
const preview = ref<DocumentOut | null>(null)
const selectedFile = ref<File | null>(null)
const uploadForm = reactive({
  title: '',
  category: 'meeting_minutes' as DocumentCategory,
  source_type: 'meeting' as 'meeting' | 'project' | 'general',
  project_id: null as number | null,
  tags: '',
})

async function load() {
  loading.value = true
  try {
    const page = await documentApi.search({
      keyword: keyword.value || undefined,
      category: category.value,
      project_id: projectId.value,
      tag: tag.value || undefined,
    })
    items.value = page.items
    total.value = page.total
  } finally {
    loading.value = false
  }
}

async function openPreview(row: DocumentOut) {
  preview.value = await documentApi.detail(row.id)
  previewVisible.value = true
}

function chooseFile(file: UploadFile) {
  selectedFile.value = file.raw || null
}

async function upload() {
  if (!selectedFile.value) {
    ElMessage.warning('请选择文档')
    return
  }
  saving.value = true
  try {
    await documentApi.upload(selectedFile.value, uploadForm)
    uploadVisible.value = false
    selectedFile.value = null
    Object.assign(uploadForm, {
      title: '',
      category: 'meeting_minutes',
      source_type: 'meeting',
      project_id: null,
      tags: '',
    })
    ElMessage.success('文档已转换为 Markdown 并入库')
    await load()
  } finally {
    saving.value = false
  }
}

async function download(row: DocumentOut) {
  const blob = await documentApi.download(row.id)
  const url = URL.createObjectURL(blob)
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = `${row.title}.md`
  anchor.click()
  URL.revokeObjectURL(url)
}

onMounted(load)
</script>

<template>
  <div class="page">
    <div class="doc-head">
      <div>
        <span class="eyebrow">MARKDOWN KNOWLEDGE BASE</span>
        <h1>结构化文档库</h1>
        <p>会议纪要、项目申报和过程材料统一转换为 Markdown，可按关键词、类别、项目与标签检索。</p>
      </div>
      <el-button
        v-if="store.can('documents.create')"
        type="primary"
        :icon="UploadFilled"
        @click="uploadVisible = true"
      >
        上传文档
      </el-button>
    </div>

    <div class="toolbar">
      <el-input
        v-model="keyword"
        clearable
        placeholder="全文检索标题与正文"
        :prefix-icon="Search"
        style="width: 260px"
        @keyup.enter="load"
        @clear="load"
      />
      <el-select v-model="category" clearable placeholder="文档类别" style="width: 160px" @change="load">
        <el-option
          v-for="(name, key) in documentCategoryLabels"
          :key="key"
          :label="name"
          :value="key"
        />
      </el-select>
      <el-input-number v-model="projectId" :min="1" placeholder="项目 ID" />
      <el-input v-model="tag" clearable placeholder="标签" style="width: 130px" @keyup.enter="load" />
      <el-button @click="load">查询</el-button>
      <span class="muted">共 {{ total }} 份</span>
    </div>

    <el-table v-loading="loading" :data="items" stripe>
      <el-table-column prop="title" label="文档标题" min-width="220">
        <template #default="{ row }">
          <strong class="doc-title" @click="openPreview(row)">{{ row.title }}</strong>
          <div class="muted">{{ row.excerpt }}</div>
        </template>
      </el-table-column>
      <el-table-column label="类别" width="120">
        <template #default="{ row }">
          <el-tag size="small">{{ documentCategoryLabels[row.category] || row.category }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="关联项目" min-width="150">
        <template #default="{ row }">{{ row.project_title || '—' }}</template>
      </el-table-column>
      <el-table-column label="标签" min-width="150">
        <template #default="{ row }">
          <el-tag v-for="item in row.tags" :key="item" size="small" effect="plain" class="tag-item">
            {{ item }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="大小" width="90">
        <template #default="{ row }">{{ formatFileSize(row.size) }}</template>
      </el-table-column>
      <el-table-column label="更新时间" width="170">
        <template #default="{ row }">{{ formatDate(row.updated_at) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="150" fixed="right">
        <template #default="{ row }">
          <el-button link type="primary" :icon="View" @click="openPreview(row)">预览</el-button>
          <el-button link type="primary" :icon="Download" @click="download(row)">下载</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="previewVisible" :title="preview?.title" width="860px">
      <div v-if="preview" class="preview-head">
        <el-tag>{{ documentCategoryLabels[preview.category] || preview.category }}</el-tag>
        <span>{{ preview.owner.real_name || preview.owner.username }}</span>
        <span>{{ formatDate(preview.updated_at) }}</span>
        <el-button link type="primary" @click="download(preview)">下载 Markdown</el-button>
      </div>
      <pre class="markdown-preview">{{ preview?.markdown }}</pre>
    </el-dialog>

    <el-dialog v-model="uploadVisible" title="上传并转换文档" width="620px">
      <el-form label-position="top">
        <el-form-item label="选择文件">
          <el-upload :auto-upload="false" :limit="1" :on-change="chooseFile" drag>
            <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
            <div>支持 Markdown、TXT、PDF、DOCX</div>
          </el-upload>
        </el-form-item>
        <div class="form-grid">
          <el-form-item label="标题（可选）">
            <el-input v-model="uploadForm.title" />
          </el-form-item>
          <el-form-item label="类别">
            <el-select v-model="uploadForm.category" style="width: 100%">
              <el-option
                v-for="(name, key) in documentCategoryLabels"
                :key="key"
                :label="name"
                :value="key"
              />
            </el-select>
          </el-form-item>
          <el-form-item label="来源">
            <el-select v-model="uploadForm.source_type" style="width: 100%">
              <el-option label="会议" value="meeting" />
              <el-option label="项目" value="project" />
              <el-option label="通用" value="general" />
            </el-select>
          </el-form-item>
          <el-form-item label="关联项目 ID（项目来源可选）">
            <el-input-number v-model="uploadForm.project_id" :min="1" style="width: 100%" />
          </el-form-item>
        </div>
        <el-form-item label="标签">
          <el-input v-model="uploadForm.tags" placeholder="多个标签用逗号分隔" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="uploadVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="upload">上传并转换</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.doc-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; }
.doc-head h1 { margin: 6px 0 7px; color: var(--mt-primary); font-size: 28px; }
.doc-head p { margin: 0; color: var(--mt-muted); }
.eyebrow { color: var(--mt-primary-light); font-size: 10px; font-weight: 800; letter-spacing: .17em; }
.doc-title { color: var(--mt-primary); cursor: pointer; }
.tag-item { margin: 2px 4px 2px 0; }
.preview-head { display: flex; align-items: center; gap: 13px; margin-bottom: 14px; color: var(--mt-muted); font-size: 12px; }
.markdown-preview {
  max-height: 65vh;
  overflow: auto;
  margin: 0;
  padding: 20px;
  white-space: pre-wrap;
  border-radius: 14px;
  color: #3b2a36;
  background: #faf6f9;
  font: 13px/1.85 ui-monospace, SFMono-Regular, Menlo, monospace;
}
.form-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
@media (max-width: 760px) {
  .doc-head { align-items: flex-start; gap: 12px; }
  .form-grid { grid-template-columns: 1fr; }
}
</style>
