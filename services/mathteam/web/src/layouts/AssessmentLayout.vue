<script setup lang="ts">
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  DataAnalysis,
  DocumentChecked,
  EditPen,
  House,
  List,
  Reading,
  SwitchButton,
  User,
} from '@element-plus/icons-vue'
import { useUserStore } from '@/stores/user'

const route = useRoute()
const router = useRouter()
const store = useUserStore()

const activeMenu = computed(() => route.path)
const pageTitle = computed(() => (route.meta.title as string) || '线上测试')
const isManager = computed(() => store.can('assessments.create'))
const canGrade = computed(() => store.can('assessments.grade'))
const canTake = computed(() => store.can('assessments.take'))
const roleLabel = computed(() => {
  if (store.isTeacher) {
    return store.isAdmin ? '指导教师 · 管理员' : '指导教师'
  }
  return store.user?.role === 'leader'
    ? `队长${store.isAdmin ? ' · 管理员' : ''}`
    : `学生${store.isAdmin ? ' · 管理员' : ''}`
})

async function logout() {
  store.logout()
  await router.push('/login')
}
</script>

<template>
  <div class="assessment-shell">
    <aside class="assessment-aside">
      <div
        class="assessment-brand"
        @click="router.push(
          isManager ? '/assessments/manage'
            : canGrade ? '/assessments/grading'
              : '/assessments'
        )"
      >
        <div class="brand-mark">
          <el-icon><Reading /></el-icon>
        </div>
        <div>
          <strong>MathExam</strong>
          <span>线上测试与阅卷</span>
        </div>
      </div>

      <div class="aside-caption">{{ isManager || canGrade ? 'TEACHING' : 'ASSESSMENT' }}</div>
      <el-menu
        :default-active="activeMenu"
        :router="true"
        background-color="transparent"
        text-color="#e8dce5"
        active-text-color="#ffffff"
        class="assessment-menu"
      >
        <template v-if="isManager">
          <el-menu-item index="/assessments/manage">
            <el-icon><EditPen /></el-icon>
            <template #title>发布测试</template>
          </el-menu-item>
        </template>
        <template v-if="canGrade">
          <el-menu-item index="/assessments/grading">
            <el-icon><DocumentChecked /></el-icon>
            <template #title>批阅试卷</template>
          </el-menu-item>
          <el-menu-item index="/assessments/overview">
            <el-icon><DataAnalysis /></el-icon>
            <template #title>查看作答情况</template>
          </el-menu-item>
        </template>
        <template v-if="canTake">
          <el-menu-item index="/assessments">
            <el-icon><List /></el-icon>
            <template #title>测试列表</template>
          </el-menu-item>
          <el-menu-item index="/assessments/results">
            <el-icon><DocumentChecked /></el-icon>
            <template #title>成绩查询</template>
          </el-menu-item>
        </template>
      </el-menu>

      <div class="aside-caption portal-caption">PORTAL</div>
      <el-menu
        :router="true"
        background-color="transparent"
        text-color="#e8dce5"
        active-text-color="#ffffff"
        class="assessment-menu"
      >
        <el-menu-item index="/">
          <el-icon><House /></el-icon>
          <template #title>返回组队平台</template>
        </el-menu-item>
        <el-menu-item index="/profile">
          <el-icon><User /></el-icon>
          <template #title>个人中心</template>
        </el-menu-item>
      </el-menu>

      <div class="account-card">
        <el-avatar :size="38" class="account-avatar">
          {{ (store.user?.real_name || store.user?.username || 'M').slice(0, 1) }}
        </el-avatar>
        <div class="account-copy">
          <strong>{{ store.user?.real_name || store.user?.username }}</strong>
          <span>{{ roleLabel }}</span>
        </div>
        <button class="logout-button" title="退出登录" @click="logout">
          <el-icon><SwitchButton /></el-icon>
        </button>
      </div>
    </aside>

    <main class="assessment-main">
      <header class="assessment-header">
        <div>
          <span class="header-kicker">
            MATH TEAM · {{ isManager || canGrade ? 'TEACHING CENTER' : 'ONLINE ASSESSMENT' }}
          </span>
          <h1>{{ pageTitle }}</h1>
        </div>
        <div class="header-status">
          <span class="status-dot" />
          {{ isManager || canGrade ? '测试管理工作台' : '最新提交版本生效' }}
        </div>
      </header>
      <div class="assessment-content">
        <RouterView />
      </div>
    </main>
  </div>
</template>

<style scoped>
.assessment-shell {
  min-height: 100vh;
  display: grid;
  grid-template-columns: 248px minmax(0, 1fr);
  color: var(--mt-text);
  background: transparent;
}
.assessment-aside {
  position: sticky;
  top: 0;
  height: 100vh;
  padding: 24px 18px 18px;
  display: flex;
  flex-direction: column;
  color: #fff;
  background:
    radial-gradient(circle at 20% 0%, rgba(195, 106, 169, .25), transparent 34%),
    linear-gradient(180deg, rgba(66, 8, 49, .97), rgba(35, 7, 28, .98));
  border-right: 1px solid rgba(255, 255, 255, .08);
  overflow: hidden;
}
.assessment-aside::before {
  content: '';
  position: absolute;
  inset: 0;
  pointer-events: none;
  opacity: .72;
  background-image:
    linear-gradient(rgba(255, 255, 255, .035) 1px, transparent 1px),
    linear-gradient(90deg, rgba(255, 255, 255, .035) 1px, transparent 1px);
  background-size: 34px 34px;
  mask-image: linear-gradient(to bottom, #000, transparent 80%);
}
.assessment-brand {
  position: relative;
  z-index: 1;
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 4px 8px 24px;
  cursor: pointer;
}
.brand-mark {
  width: 42px;
  height: 42px;
  display: grid;
  place-items: center;
  color: #e6a7d4;
  font-size: 22px;
  border: 1px solid rgba(230, 167, 212, .4);
  border-radius: 13px;
  background: linear-gradient(145deg, rgba(195, 106, 169, .2), rgba(113, 10, 83, .18));
}
.assessment-brand strong { display: block; font-size: 20px; letter-spacing: .025em; }
.assessment-brand span { display: block; margin-top: 2px; color: #c8b8c3; font-size: 11px; letter-spacing: .08em; }
.aside-caption {
  position: relative;
  z-index: 1;
  display: block;
  padding: 0 14px 8px;
  color: #a58b9d;
  font-size: 10px;
  font-weight: 700;
  letter-spacing: .16em;
}
.portal-caption { margin-top: 26px; }
.assessment-menu { position: relative; z-index: 1; border-right: none; }
.assessment-menu :deep(.el-menu-item) { height: 46px; margin: 4px 0; border-radius: 12px; }
.assessment-menu :deep(.el-menu-item:hover) { background: rgba(255,255,255,.07) !important; }
.assessment-menu :deep(.el-menu-item.is-active) {
  color: #fff !important;
  background: linear-gradient(90deg, rgba(141, 58, 116, .86), rgba(195, 106, 169, .28)) !important;
  box-shadow: inset 3px 0 #f0b9e1, 0 8px 20px rgba(0, 0, 0, .16);
}
.account-card {
  position: relative;
  z-index: 1;
  margin-top: auto;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px;
  border: 1px solid rgba(255,255,255,.09);
  border-radius: 15px;
  background: rgba(255, 255, 255, .045);
}
.account-avatar {
  flex: 0 0 auto;
  color: #fff;
  font-weight: 800;
  background: linear-gradient(135deg, var(--mt-primary), var(--mt-accent));
}
.account-copy { min-width: 0; flex: 1; }
.account-copy strong, .account-copy span { display: block; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.account-copy strong { font-size: 13px; }
.account-copy span { margin-top: 3px; color: #c8b8c3; font-size: 11px; }
.logout-button {
  border: 0;
  padding: 6px;
  color: #d8c8d2;
  background: transparent;
  cursor: pointer;
}
.assessment-main { min-width: 0; }
.assessment-header {
  min-height: 88px;
  padding: 18px 32px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  border-bottom: 1px solid var(--mt-line);
  background: rgba(255, 255, 255, .56);
  backdrop-filter: blur(18px);
}
.header-kicker { color: var(--mt-primary-light); font-size: 10px; font-weight: 700; letter-spacing: .16em; }
.assessment-header h1 { margin: 4px 0 0; color: var(--mt-primary); font-size: 24px; }
.header-status { display: flex; align-items: center; gap: 8px; color: var(--mt-muted); font-size: 12px; }
.status-dot { width: 8px; height: 8px; border-radius: 50%; background: #4ba56b; box-shadow: 0 0 0 5px rgba(75, 165, 107, .12); }
.assessment-content { padding: 0 0 40px; }
@media (max-width: 860px) {
  .assessment-shell { grid-template-columns: 1fr; }
  .assessment-aside { position: relative; height: auto; }
  .account-card { margin-top: 20px; }
  .assessment-header { padding: 16px 20px; }
}
</style>
