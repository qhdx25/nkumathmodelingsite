<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { FolderAdd, Search } from '@element-plus/icons-vue'
import { projectApi } from '@/api'
import { useUserStore } from '@/stores/user'
import type { ProjectCreate, ProjectStatus, ProjectSummary } from '@/types'
import {
  formatCurrency,
  projectStatusLabels,
  projectTypeLabels,
} from '@/utils/format'

const route = useRoute()
const router = useRouter()
const store = useUserStore()
const loading = ref(false)
const items = ref<ProjectSummary[]>([])
const total = ref(0)
const keyword = ref('')
const projectType = ref('')
const scope = ref<'home' | 'my' | 'review'>('home')
const createVisible = ref(false)
const saving = ref(false)

const tabs = computed(() => [
  { key: 'home', label: '已批准项目' },
  ...(store.can('projects.create') ? [{ key: 'my', label: '我的项目' }] : []),
  ...(store.can('projects.approve') ? [{ key: 'review', label: '审批管理' }] : []),
])

const initialDate = () => new Date().toISOString().slice(0, 10)
const endDate = () => {
  const value = new Date()
  value.setMonth(value.getMonth() + 3)
  return value.toISOString().slice(0, 10)
}
const form = reactive<ProjectCreate>({
  title: '',
  project_type: 'academic',
  summary: '',
  description: '',
  start_date: initialDate(),
  end_date: endDate(),
  estimated_budget: 0,
  members: [],
})
const memberIds = ref('')

function statusType(status: ProjectStatus): 'info' | 'warning' | 'success' | 'danger' {
  return ({
    draft: 'info',
    pending: 'warning',
    approved: 'success',
    rejected: 'danger',
    archived: 'info',
  } as const)[status]
}

async function load() {
  loading.value = true
  try {
    const page = await projectApi.list({
      scope: scope.value,
      keyword: keyword.value || undefined,
      project_type: projectType.value || undefined,
    })
    items.value = page.items
    total.value = page.total
  } finally {
    loading.value = false
  }
}

function openCreate() {
  Object.assign(form, {
    title: '',
    project_type: 'academic',
    summary: '',
    description: '',
    start_date: initialDate(),
    end_date: endDate(),
    estimated_budget: 0,
    members: [],
  })
  memberIds.value = ''
  createVisible.value = true
}

async function createProject() {
  const ids = memberIds.value
    .split(/[,，\s]+/)
    .map((value) => Number(value))
    .filter((value) => Number.isInteger(value) && value > 0)
  form.members = ids.map((userId) => ({ user_id: userId, role: '项目成员' }))
  saving.value = true
  try {
    const project = await projectApi.create(form)
    createVisible.value = false
    ElMessage.success('项目草稿已创建，请上传申报文档后提交审批')
    await router.push(`/projects/${project.id}`)
  } finally {
    saving.value = false
  }
}

watch(scope, load)
onMounted(() => {
  if (route.query.scope === 'review' && store.can('projects.approve')) {
    scope.value = 'review'
  }
  void load()
})
</script>

<template>
  <div class="page project-page">
    <div class="page-heading">
      <div>
        <span class="eyebrow">PROJECT PORTFOLIO</span>
        <h1>项目申报与进展</h1>
        <p>批准后的项目在概览页公开展示，成员可实时更新实施进度。</p>
      </div>
      <el-button
        v-if="store.can('projects.create')"
        type="primary"
        :icon="FolderAdd"
        @click="openCreate"
      >
        新建项目
      </el-button>
    </div>

    <div class="toolbar">
      <el-radio-group v-model="scope" size="large">
        <el-radio-button v-for="tab in tabs" :key="tab.key" :value="tab.key">
          {{ tab.label }}
        </el-radio-button>
      </el-radio-group>
      <el-input
        v-model="keyword"
        clearable
        placeholder="搜索项目名称或概况"
        :prefix-icon="Search"
        style="width: 260px"
        @keyup.enter="load"
        @clear="load"
      />
      <el-select v-model="projectType" clearable placeholder="项目类型" style="width: 160px" @change="load">
        <el-option
          v-for="(name, key) in projectTypeLabels"
          :key="key"
          :label="name"
          :value="key"
        />
      </el-select>
      <el-button @click="load">查询</el-button>
      <span class="muted">共 {{ total }} 个项目</span>
    </div>

    <div v-loading="loading" class="project-grid">
      <article
        v-for="project in items"
        :key="project.id"
        class="project-card"
        @click="router.push(`/projects/${project.id}`)"
      >
        <div class="card-top">
          <el-tag effect="plain">{{ projectTypeLabels[project.project_type] || project.project_type }}</el-tag>
          <el-tag :type="statusType(project.status)" effect="dark">
            {{ projectStatusLabels[project.status] }}
          </el-tag>
        </div>
        <h2>{{ project.title }}</h2>
        <p>{{ project.summary }}</p>
        <div class="project-meta">
          <span>负责人 {{ project.owner.real_name || project.owner.username }}</span>
          <span>{{ project.start_date }} — {{ project.end_date }}</span>
          <span>预算 {{ formatCurrency(project.estimated_budget) }}</span>
          <span>{{ project.members.length }} 名成员 · {{ project.document_count }} 份文档</span>
        </div>
        <div v-if="project.latest_progress" class="progress-block">
          <div class="progress-title">
            <span>最新进展：{{ project.latest_progress.title }}</span>
            <b>{{ project.latest_progress.progress_percent }}%</b>
          </div>
          <el-progress
            :percentage="project.latest_progress.progress_percent"
            :show-text="false"
            :stroke-width="7"
          />
          <small>{{ project.latest_progress.content }}</small>
        </div>
        <div v-else class="progress-empty">尚未发布项目进展</div>
      </article>
    </div>
    <el-empty v-if="!loading && !items.length" description="当前列表暂无项目" />

    <el-dialog v-model="createVisible" title="新建项目申报" width="760px">
      <el-form label-position="top">
        <div class="form-grid">
          <el-form-item label="项目名称">
            <el-input v-model="form.title" maxlength="160" show-word-limit />
          </el-form-item>
          <el-form-item label="项目类型">
            <el-select v-model="form.project_type" style="width: 100%">
              <el-option
                v-for="(name, key) in projectTypeLabels"
                :key="key"
                :label="name"
                :value="key"
              />
            </el-select>
          </el-form-item>
        </div>
        <el-form-item label="项目概况">
          <el-input
            v-model="form.summary"
            type="textarea"
            :rows="3"
            maxlength="500"
            show-word-limit
          />
        </el-form-item>
        <el-form-item label="详细说明（Markdown）">
          <el-input v-model="form.description" type="textarea" :rows="5" />
        </el-form-item>
        <div class="form-grid three">
          <el-form-item label="开始日期">
            <el-date-picker
              v-model="form.start_date"
              type="date"
              value-format="YYYY-MM-DD"
              style="width: 100%"
            />
          </el-form-item>
          <el-form-item label="结束日期">
            <el-date-picker
              v-model="form.end_date"
              type="date"
              value-format="YYYY-MM-DD"
              style="width: 100%"
            />
          </el-form-item>
          <el-form-item label="预估经费（元）">
            <el-input-number
              v-model="form.estimated_budget"
              :min="0"
              :precision="2"
              style="width: 100%"
            />
          </el-form-item>
        </div>
        <el-form-item label="成员用户 ID">
          <el-input
            v-model="memberIds"
            placeholder="可选，多个 ID 用逗号分隔；负责人会自动加入"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="createProject">
          创建草稿
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.project-page { padding-top: 28px; }
.page-heading {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}
.page-heading h1 { margin: 5px 0 7px; color: var(--mt-primary); font-size: 28px; }
.page-heading p { margin: 0; color: var(--mt-muted); }
.eyebrow { color: var(--mt-primary-light); font-size: 10px; font-weight: 800; letter-spacing: .17em; }
.project-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(340px, 1fr)); gap: 18px; }
.project-card {
  padding: 22px;
  border: 1px solid var(--mt-line);
  border-radius: 18px;
  background: rgba(255, 255, 255, .72);
  box-shadow: var(--mt-shadow);
  cursor: pointer;
  transition: transform .2s ease, box-shadow .2s ease;
}
.project-card:hover { transform: translateY(-3px); box-shadow: 0 24px 54px rgba(66,17,53,.14); }
.card-top { display: flex; justify-content: space-between; align-items: center; }
.project-card h2 { margin: 16px 0 9px; color: #3d1933; font-size: 20px; }
.project-card > p { min-height: 46px; margin: 0; color: #766573; line-height: 1.7; }
.project-meta { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-top: 16px; font-size: 12px; color: #8c7987; }
.progress-block { margin-top: 18px; padding: 14px; border-radius: 13px; background: #faf1f7; }
.progress-title { display: flex; justify-content: space-between; gap: 12px; margin-bottom: 8px; font-size: 13px; }
.progress-block small { display: block; margin-top: 8px; color: #7b6977; line-height: 1.6; }
.progress-empty { margin-top: 18px; padding: 14px; border: 1px dashed #dec8d7; border-radius: 12px; color: #9a8593; font-size: 13px; }
.form-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }
.form-grid.three { grid-template-columns: repeat(3, 1fr); }
@media (max-width: 850px) {
  .page-heading { align-items: flex-start; gap: 14px; }
  .form-grid, .form-grid.three { grid-template-columns: 1fr; }
}
</style>
