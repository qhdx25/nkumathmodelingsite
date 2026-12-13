<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, type UploadFile } from 'element-plus'
import { CirclePlus, UploadFilled } from '@element-plus/icons-vue'
import { projectApi } from '@/api'
import { useUserStore } from '@/stores/user'
import type { ProjectDetail } from '@/types'
import {
  formatCurrency,
  formatDate,
  projectStatusLabels,
  projectTypeLabels,
} from '@/utils/format'

const route = useRoute()
const router = useRouter()
const store = useUserStore()
const loading = ref(false)
const project = ref<ProjectDetail | null>(null)
const progressVisible = ref(false)
const reviewVisible = ref(false)
const saving = ref(false)
const uploadFile = ref<File | null>(null)
const uploadTitle = ref('')

const progressForm = reactive({
  title: '',
  content: '',
  progress_percent: 0,
})
const reviewForm = reactive({
  decision: 'approve' as 'approve' | 'reject',
  review_note: '',
})

const isOwner = computed(
  () => project.value?.owner.id === store.user?.id,
)
const canSubmit = computed(
  () => isOwner.value && ['draft', 'rejected'].includes(project.value?.status || ''),
)
const canReview = computed(
  () => store.can('projects.approve') && project.value?.status === 'pending',
)
const canAddProgress = computed(
  () =>
    project.value?.status === 'approved' &&
    (isOwner.value ||
      project.value.members.some((member) => member.user.id === store.user?.id)),
)

async function load() {
  loading.value = true
  try {
    project.value = await projectApi.detail(Number(route.params.id))
  } finally {
    loading.value = false
  }
}

async function submitProject() {
  saving.value = true
  try {
    project.value = await projectApi.submit(Number(route.params.id))
    ElMessage.success('项目已提交审批')
  } finally {
    saving.value = false
  }
}

async function uploadDocument() {
  if (!uploadFile.value) {
    ElMessage.warning('请选择要上传的文档')
    return
  }
  saving.value = true
  try {
    await projectApi.uploadDocument(Number(route.params.id), uploadFile.value, {
      title: uploadTitle.value || undefined,
      category: 'project_application',
      tags: '项目申报',
    })
    uploadFile.value = null
    uploadTitle.value = ''
    ElMessage.success('文档已转换为 Markdown 并保存')
    await load()
  } finally {
    saving.value = false
  }
}

function onFileChange(file: UploadFile) {
  uploadFile.value = file.raw || null
}

async function saveProgress() {
  saving.value = true
  try {
    await projectApi.addProgress(Number(route.params.id), progressForm)
    progressVisible.value = false
    Object.assign(progressForm, { title: '', content: '', progress_percent: 0 })
    ElMessage.success('项目进展已发布')
    await load()
  } finally {
    saving.value = false
  }
}

async function review() {
  saving.value = true
  try {
    project.value = await projectApi.review(
      Number(route.params.id),
      reviewForm.decision,
      reviewForm.review_note || undefined,
    )
    reviewVisible.value = false
    ElMessage.success(reviewForm.decision === 'approve' ? '项目已批准' : '项目已否决')
  } finally {
    saving.value = false
  }
}

onMounted(load)
</script>

<template>
  <div v-loading="loading" class="page">
    <el-button link @click="router.push('/projects')">← 返回项目列表</el-button>
    <template v-if="project">
      <section class="project-hero">
        <div>
          <div class="tags">
            <el-tag>{{ projectTypeLabels[project.project_type] || project.project_type }}</el-tag>
            <el-tag
              :type="project.status === 'approved' ? 'success' : project.status === 'pending' ? 'warning' : 'info'"
              effect="dark"
            >
              {{ projectStatusLabels[project.status] }}
            </el-tag>
          </div>
          <h1>{{ project.title }}</h1>
          <p>{{ project.summary }}</p>
          <div class="hero-meta">
            <span>负责人 {{ project.owner.real_name || project.owner.username }}</span>
            <span>{{ project.start_date }} 至 {{ project.end_date }}</span>
            <span>预估 {{ formatCurrency(project.estimated_budget) }}</span>
          </div>
        </div>
        <div class="hero-actions">
          <el-button v-if="canSubmit" type="primary" :loading="saving" @click="submitProject">
            申请提交审批
          </el-button>
          <el-button v-if="canReview" type="warning" @click="reviewVisible = true">
            审批项目
          </el-button>
          <el-button v-if="canAddProgress" :icon="CirclePlus" @click="progressVisible = true">
            发布进展
          </el-button>
        </div>
      </section>

      <div class="detail-grid">
        <main>
          <el-card>
            <template #header>项目说明</template>
            <pre class="markdown">{{ project.description || project.summary }}</pre>
          </el-card>
          <el-card class="mt-16">
            <template #header>项目进展</template>
            <el-timeline v-if="project.progress.length">
              <el-timeline-item
                v-for="item in project.progress"
                :key="item.id"
                :timestamp="formatDate(item.created_at)"
                placement="top"
              >
                <div class="progress-entry">
                  <div class="flex-between">
                    <strong>{{ item.title }}</strong>
                    <el-progress
                      type="circle"
                      :percentage="item.progress_percent"
                      :width="54"
                      :stroke-width="5"
                    />
                  </div>
                  <p>{{ item.content }}</p>
                  <small>{{ item.author.real_name || item.author.username }}</small>
                </div>
              </el-timeline-item>
            </el-timeline>
            <el-empty v-else description="尚未发布进展" />
          </el-card>
        </main>

        <aside>
          <el-card>
            <template #header>项目成员</template>
            <div v-for="member in project.members" :key="member.user.id" class="member-row">
              <el-avatar :size="34">
                {{ (member.user.real_name || member.user.username).slice(0, 1) }}
              </el-avatar>
              <div>
                <strong>{{ member.user.real_name || member.user.username }}</strong>
                <span>{{ member.role }}</span>
              </div>
            </div>
          </el-card>
          <el-card v-if="isOwner" class="mt-16">
            <template #header>申报文档</template>
            <p class="muted">支持 Markdown、TXT、PDF、DOCX；上传后自动转为 Markdown。</p>
            <el-input v-model="uploadTitle" placeholder="文档标题（可选）" />
            <el-upload
              :auto-upload="false"
              :limit="1"
              :on-change="onFileChange"
              class="uploader"
            >
              <el-button :icon="UploadFilled">选择文件</el-button>
            </el-upload>
            <el-button
              type="primary"
              :loading="saving"
              :disabled="!uploadFile"
              style="width: 100%"
              @click="uploadDocument"
            >
              上传并转换
            </el-button>
            <p class="doc-count">已关联 {{ project.document_count }} 份文档</p>
          </el-card>
          <el-card class="mt-16">
            <template #header>审批轨迹</template>
            <div v-for="event in project.timeline" :key="event.id" class="timeline-row">
              <strong>{{ event.action }}</strong>
              <p>{{ event.note || '—' }}</p>
              <small>{{ event.operator.real_name || event.operator.username }} · {{ formatDate(event.created_at) }}</small>
            </div>
          </el-card>
        </aside>
      </div>
    </template>

    <el-dialog v-model="progressVisible" title="发布项目进展" width="560px">
      <el-form label-position="top">
        <el-form-item label="进展标题"><el-input v-model="progressForm.title" /></el-form-item>
        <el-form-item label="进展内容">
          <el-input v-model="progressForm.content" type="textarea" :rows="5" />
        </el-form-item>
        <el-form-item label="整体进度">
          <el-slider v-model="progressForm.progress_percent" show-input />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="progressVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="saveProgress">发布</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="reviewVisible" title="审批项目" width="520px">
      <el-radio-group v-model="reviewForm.decision">
        <el-radio-button value="approve">批准</el-radio-button>
        <el-radio-button value="reject">否决</el-radio-button>
      </el-radio-group>
      <el-input
        v-model="reviewForm.review_note"
        type="textarea"
        :rows="4"
        placeholder="审批意见；否决时必填"
        class="mt-16"
      />
      <template #footer>
        <el-button @click="reviewVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="review">确认</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.project-hero {
  display: flex;
  justify-content: space-between;
  gap: 24px;
  margin: 18px 0;
  padding: 28px;
  color: #fff;
  border-radius: 22px;
  background:
    radial-gradient(circle at 85% 10%, rgba(236,170,218,.28), transparent 30%),
    linear-gradient(125deg, #3e062e, #7d1b5d 65%, #a6548a);
}
.project-hero h1 { margin: 14px 0 10px; font-size: 30px; }
.project-hero p { max-width: 760px; color: rgba(255,255,255,.82); line-height: 1.75; }
.tags, .hero-actions { display: flex; gap: 9px; flex-wrap: wrap; }
.hero-meta { display: flex; flex-wrap: wrap; gap: 18px; color: rgba(255,255,255,.75); font-size: 13px; }
.detail-grid { display: grid; grid-template-columns: minmax(0, 1fr) 320px; gap: 18px; }
.markdown {
  margin: 0;
  white-space: pre-wrap;
  font: 14px/1.8 ui-monospace, SFMono-Regular, Menlo, monospace;
  color: #3e2c39;
}
.progress-entry { padding: 12px 14px; border-radius: 13px; background: #faf2f7; }
.progress-entry p { color: #675461; line-height: 1.7; white-space: pre-wrap; }
.progress-entry small, .timeline-row small { color: #8d7b88; }
.member-row { display: flex; align-items: center; gap: 10px; padding: 8px 0; }
.member-row strong, .member-row span { display: block; }
.member-row span { color: #8d7987; font-size: 12px; }
.uploader { margin: 12px 0; }
.doc-count { color: #8d7987; font-size: 12px; }
.timeline-row { padding: 9px 0; border-bottom: 1px solid #eee2ea; }
.timeline-row p { margin: 5px 0; color: #6d5b68; }
@media (max-width: 900px) {
  .detail-grid { grid-template-columns: 1fr; }
  .project-hero { flex-direction: column; }
}
</style>
