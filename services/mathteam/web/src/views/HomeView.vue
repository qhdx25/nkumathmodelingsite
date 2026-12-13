<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import ElMessage from 'element-plus/es/components/message/index.mjs'
import {
  EditPen,
  FolderOpened,
  Notebook,
  Refresh,
  Search,
  UserFilled,
  Wallet,
} from '@element-plus/icons-vue'
import { applicationApi, recruitmentApi, workspaceApi } from '@/api'
import type { TeamCard, WorkspaceModule } from '@/types'
import { useUserStore } from '@/stores/user'
import { label } from '@/utils/format'

const router = useRouter()
const store = useUserStore()
const cards = ref<TeamCard[]>([])
const total = ref(0)
const loading = ref(false)
const track = ref('')
const skill = ref('')
const page = ref(1)   // 分页控件用 1 起始的页码
const skip = ref(0)   // 后端接口用 0 起始的偏移量
const limit = 12
const tracks = ['math_modeling', 'data_analysis', 'optimization', 'other']
const modules = ref<WorkspaceModule[]>([])

const fallbackModules: WorkspaceModule[] = [
  {
    key: 'teams',
    name: '组队平台',
    description: '能力画像、智能匹配、队伍招募、申请审批与团队交流。',
    path: '/teams',
    permissions: ['teams.view'],
    accessible: false,
    metric_label: '开放招募',
    metric_value: 0,
    secondary_label: '模块状态',
    secondary_value: 0,
  },
  {
    key: 'assessments',
    name: '线上测试',
    description: '发布试题、在线作答、提交版本、阅卷评分与成绩排名。',
    path: '/assessments',
    permissions: ['assessments.view'],
    accessible: false,
    metric_label: '已发布测试',
    metric_value: 0,
    secondary_label: '模块状态',
    secondary_value: 0,
  },
  {
    key: 'funding',
    name: '资金审批',
    description: '提交经费申请、查看审批轨迹、预算复核与审批统计。',
    path: '/funding/requests',
    permissions: ['funding.view'],
    accessible: false,
    metric_label: '待处理申请',
    metric_value: 0,
    secondary_label: '模块状态',
    secondary_value: 0,
  },
  {
    key: 'projects',
    name: '项目申报',
    description: '申报协会项目、维护成员与预算、跟踪实时进展和审批状态。',
    path: '/projects',
    permissions: ['projects.view'],
    accessible: false,
    metric_label: '进行中项目',
    metric_value: 0,
    secondary_label: '模块状态',
    secondary_value: 0,
  },
  {
    key: 'documents',
    name: '文档系统',
    description: '将会议、项目和业务文档统一转换为 Markdown 后检索与下载。',
    path: '/documents',
    permissions: ['documents.view'],
    accessible: false,
    metric_label: '在库文档',
    metric_value: 0,
    secondary_label: '模块状态',
    secondary_value: 0,
  },
]

const visibleModules = computed(() =>
  modules.value.length ? modules.value : fallbackModules,
)
const moduleIcons = {
  teams: UserFilled,
  assessments: EditPen,
  funding: Wallet,
  projects: FolderOpened,
  documents: Notebook,
}

async function loadModules() {
  if (!store.isLoggedIn) {
    modules.value = fallbackModules
    return
  }
  modules.value = await workspaceApi.modules()
}

async function openModule(module: WorkspaceModule) {
  if (!store.isLoggedIn) {
    ElMessage.warning('登录后可进入独立业务模块')
    await router.push('/login')
    return
  }
  if (!module.accessible) {
    ElMessage.warning('当前身份没有进入该模块的权限')
    return
  }
  await router.push(module.path)
}

async function loadCards() {
  loading.value = true
  try {
    // 首页卡片接口 /recruitments/cards 无需登录，公开可见
    const res = await recruitmentApi.cards(skip.value, limit, track.value || undefined, skill.value || undefined)
    cards.value = res.items
    total.value = res.total
  } finally {
    loading.value = false
  }
}

async function apply(card: TeamCard) {
  if (!store.isLoggedIn) {
    ElMessage.warning('请先登录再申请加入队伍')
    await router.push('/login')
    return
  }
  try {
    await applicationApi.apply(card.id, '我希望加入贵团队，共同完成竞赛任务。')
    ElMessage.success('申请已提交，可在「申请管理」查看进度')
  } catch {
    // 拦截器统一提示（例如重复申请 400）
  }
}

/** Element Plus 分页组件用 1 起始页码，后端接口用 0 起始偏移量 */
function onPageChange(p: number) {
  skip.value = (p - 1) * limit
  loadCards()
}

onMounted(() => {
  void loadCards()
  void loadModules()
})
</script>

<template>
  <div>
    <!-- 首屏横幅 -->
    <section class="hero">
      <div class="hero-inner">
        <h1>一个账号，连接协会的独立业务工作台</h1>
        <p>组队、测试、资金审批分模块运行，身份与权限由网站运维人员统一配置。</p>
        <div class="hero-actions">
          <el-button
            type="primary"
            size="large"
            @click="router.push(store.isLoggedIn ? '/recommendations' : '/register')"
          >
            {{ store.isLoggedIn ? '查看智能推荐' : '立即加入' }}
          </el-button>
          <el-button
            size="large"
            @click="router.push(store.isLoggedIn ? '/teams' : '/login')"
          >
            {{ store.isLoggedIn ? '进入我的团队' : '登录后组队' }}
          </el-button>
          <el-button
            v-if="store.isAdmin"
            size="large"
            @click="router.push('/admin')"
          >
            进入管理后台
          </el-button>
        </div>
      </div>
    </section>

    <div class="page">
      <h2 class="page-title">业务模块</h2>
      <p class="page-desc">三个模块共享账号体系，但数据、权限和工作台彼此独立</p>
      <div class="module-grid">
        <button
          v-for="module in visibleModules"
          :key="module.key"
          class="module-card"
          :class="{ locked: !module.accessible && store.isLoggedIn }"
          @click="openModule(module)"
        >
          <div class="module-icon">
            <el-icon><component :is="moduleIcons[module.key as keyof typeof moduleIcons]" /></el-icon>
          </div>
          <div class="module-copy">
            <div class="module-title">
              <strong>{{ module.name }}</strong>
              <el-tag
                v-if="store.isLoggedIn"
                size="small"
                :type="module.accessible ? 'success' : 'info'"
              >
                {{ module.accessible ? '可访问' : '无权限' }}
              </el-tag>
              <el-tag v-else size="small" type="info">登录后进入</el-tag>
            </div>
            <p>{{ module.description }}</p>
            <div class="module-metrics">
              <span>{{ module.metric_label }} <b>{{ module.metric_value }}</b></span>
              <span>{{ module.secondary_label }} <b>{{ module.secondary_value }}</b></span>
            </div>
          </div>
        </button>
      </div>

      <h2 class="page-title">正在招募的队伍</h2>
      <p class="page-desc">浏览队伍需求，筛选与你匹配的竞赛方向与技能</p>

      <div class="toolbar">
        <el-select v-model="track" placeholder="竞赛方向" clearable style="width: 180px" @change="loadCards">
          <el-option v-for="t in tracks" :key="t" :label="t" :value="t" />
        </el-select>
        <el-input
          v-model="skill"
          placeholder="所需技能，如 数据分析"
          clearable
          style="width: 240px"
          :prefix-icon="Search"
          @keyup.enter="loadCards"
          @clear="loadCards"
        />
        <el-button :icon="Search" @click="loadCards">搜索</el-button>
        <el-button :icon="Refresh" @click="track=''; skill=''; page=1; skip=0; loadCards()">重置</el-button>
        <span class="muted">共 {{ total }} 支队伍</span>
      </div>

      <div v-loading="loading" class="grid grid-cards">
        <el-card v-for="card in cards" :key="card.id" shadow="hover" class="team-card">
          <template #header>
            <div class="flex-between">
              <strong>{{ card.title }}</strong>
              <el-tag size="small" :type="card.team_status === 'recruiting' ? 'success' : 'info'">
                {{ label(card.team_status) }}
              </el-tag>
            </div>
          </template>
          <div class="card-body">
            <div class="row"><span class="muted">队伍</span><span>{{ card.team_name }}</span></div>
            <div class="row"><span class="muted">方向</span><span>{{ card.competition_track }}</span></div>
            <div class="row">
              <span class="muted">人数</span>
              <span>{{ card.current_members }} / {{ card.target_size }}</span>
            </div>
            <div class="skills">
              <el-tag v-for="s in card.required_skills" :key="s" size="small" type="warning" effect="plain">
                {{ s }}
              </el-tag>
              <span v-if="!card.required_skills.length" class="muted">不限技能</span>
            </div>
          </div>
          <template #footer>
            <div class="flex-between">
              <el-button
                link
                type="primary"
                @click="router.push(`/teams/${card.team_id}`)"
              >
                查看详情
              </el-button>
              <el-button
                type="primary"
                size="small"
                @click="apply(card)"
              >
                申请加入
              </el-button>
            </div>
          </template>
        </el-card>
      </div>

      <el-empty v-if="!loading && !cards.length" description="暂无符合条件的招募信息" />

      <div class="pagination">
        <el-pagination
          v-model:current-page="page"
          :page-size="limit"
          :total="total"
          layout="prev, pager, next"
          background
          @current-change="onPageChange"
        />
      </div>
    </div>
  </div>
</template>

<style scoped>
.hero {
  position: relative; overflow: hidden; color: #fff; padding: 72px 24px;
  background:
    radial-gradient(circle at 78% 22%, rgba(236, 170, 218, .32), transparent 24%),
    linear-gradient(118deg, #40062f 0%, #710a53 52%, #9b3f7f 100%);
  border-bottom: 1px solid rgba(255, 255, 255, .1);
}
.hero::before {
  content: ''; position: absolute; inset: 0; pointer-events: none;
  background-image:
    linear-gradient(rgba(255, 255, 255, .065) 1px, transparent 1px),
    linear-gradient(90deg, rgba(255, 255, 255, .065) 1px, transparent 1px);
  background-size: 44px 44px;
  mask-image: linear-gradient(90deg, transparent, #000 32%, #000 78%, transparent);
}
.hero::after {
  content: ''; position: absolute; width: 360px; height: 360px;
  right: -100px; top: -170px; border-radius: 50%;
  border: 1px solid rgba(255, 255, 255, .2);
  box-shadow: 0 0 0 48px rgba(255, 255, 255, .035), 0 0 0 96px rgba(255, 255, 255, .02);
}
.hero-inner { position: relative; z-index: 1; max-width: 1100px; margin: 0 auto; }
.hero h1 { font-size: 38px; margin: 0 0 12px; font-weight: 800; }
.hero p { font-size: 16px; opacity: .9; margin: 0 0 28px; }
.hero-actions { display: flex; gap: 12px; }
.hero-actions :deep(.el-button--primary) {
  color: #fff;
  background: linear-gradient(135deg, rgba(113, 10, 83, .96), rgba(141, 58, 116, .92));
  border-color: transparent;
  box-shadow: 0 10px 26px rgba(44, 4, 33, .28);
}
.hero-actions :deep(.el-button:not(.el-button--primary)) {
  color: #fff;
  background: rgba(255, 255, 255, .1);
  border-color: rgba(255, 255, 255, .36);
  backdrop-filter: blur(10px);
}
.module-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
  gap: 16px;
  margin-bottom: 42px;
}
.module-card {
  display: flex;
  gap: 16px;
  padding: 22px;
  text-align: left;
  color: inherit;
  border: 1px solid rgba(113, 10, 83, .14);
  border-radius: 16px;
  background: rgba(255, 255, 255, .9);
  box-shadow: 0 12px 34px rgba(64, 22, 52, .07);
  cursor: pointer;
  transition: transform .2s ease, box-shadow .2s ease;
}
.module-card:hover {
  transform: translateY(-3px);
  box-shadow: 0 18px 40px rgba(64, 22, 52, .12);
}
.module-card.locked { opacity: .58; filter: saturate(.5); }
.module-icon {
  flex: 0 0 46px;
  height: 46px;
  display: grid;
  place-items: center;
  color: #fff;
  font-size: 22px;
  border-radius: 13px;
  background: linear-gradient(145deg, #710a53, #b55d98);
}
.module-copy { min-width: 0; flex: 1; }
.module-title { display: flex; justify-content: space-between; gap: 10px; align-items: center; }
.module-title strong { font-size: 17px; }
.module-copy p { min-height: 44px; margin: 9px 0 14px; color: #74636f; font-size: 13px; line-height: 1.65; }
.module-metrics { display: flex; gap: 18px; color: #917e8b; font-size: 12px; }
.module-metrics b { margin-left: 4px; color: #710a53; font-size: 15px; }
.page-title { scroll-margin-top: 20px; }
@media (max-width: 980px) {
  .module-grid { grid-template-columns: 1fr; }
}
.team-card { min-height: 230px; }
.card-body .row { display: flex; justify-content: space-between; padding: 5px 0; font-size: 14px; }
.skills { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 12px; }
.pagination { display: flex; justify-content: center; margin-top: 24px; }
</style>
