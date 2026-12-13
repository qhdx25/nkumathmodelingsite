<script setup lang="ts">
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  DataAnalysis,
  House,
  SwitchButton,
  Tickets,
  User,
  Wallet,
} from '@element-plus/icons-vue'
import { useUserStore } from '@/stores/user'

const route = useRoute()
const router = useRouter()
const store = useUserStore()

const activeMenu = computed(() => route.path)
const pageTitle = computed(() => (route.meta.title as string) || '资金工作台')
const roleLabel = computed(() => {
  const role = store.user?.role === 'teacher'
    ? '指导教师'
    : store.user?.role === 'leader'
      ? '队长'
      : '学生'
  return store.isAdmin ? `${role} · 管理员` : role
})

async function logout() {
  store.logout()
  await router.push('/login')
}
</script>

<template>
  <div class="fund-shell">
    <aside class="fund-aside">
      <div class="fund-brand" @click="router.push('/funding/requests')">
        <div class="brand-mark"><el-icon><Wallet /></el-icon></div>
        <div>
          <strong>MathFund</strong>
          <span>资金审批工作台</span>
        </div>
      </div>

      <div class="aside-section">
        <span class="aside-caption">WORKSPACE</span>
        <el-menu
          :default-active="activeMenu"
          :router="true"
          background-color="transparent"
          text-color="#e8dce5"
          active-text-color="#ffffff"
          class="fund-menu"
        >
          <el-menu-item index="/funding/requests">
            <el-icon><Tickets /></el-icon>
            <template #title>我的资金申请</template>
          </el-menu-item>
          <el-menu-item v-if="store.can('funding.approve')" index="/funding/review">
            <el-icon><DataAnalysis /></el-icon>
            <template #title>审批中心</template>
          </el-menu-item>
        </el-menu>
      </div>

      <div class="aside-section aside-bottom">
        <span class="aside-caption">PORTAL</span>
        <el-menu
          :router="true"
          background-color="transparent"
          text-color="#e8dce5"
          active-text-color="#ffffff"
          class="fund-menu"
        >
          <el-menu-item index="/">
            <el-icon><House /></el-icon>
            <template #title>返回模块中心</template>
          </el-menu-item>
          <el-menu-item index="/profile">
            <el-icon><User /></el-icon>
            <template #title>个人中心</template>
          </el-menu-item>
        </el-menu>
      </div>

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

    <main class="fund-main">
      <header class="fund-header">
        <div>
          <span class="header-kicker">MATH TEAM · FINANCE</span>
          <h1>{{ pageTitle }}</h1>
        </div>
        <div class="header-status">
          <span class="status-dot" />
          审批流程运行中
        </div>
      </header>

      <div class="fund-content">
        <RouterView />
      </div>
    </main>
  </div>
</template>

<style scoped>
.fund-shell {
  min-height: 100vh;
  display: grid;
  grid-template-columns: 252px minmax(0, 1fr);
  color: var(--mt-text);
  background: transparent;
}
.fund-aside {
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
  backdrop-filter: blur(20px);
  overflow: hidden;
}
.fund-aside::before {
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
.fund-brand {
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
  background: linear-gradient(
    145deg,
    rgba(195, 106, 169, .2),
    rgba(113, 10, 83, .18)
  );
}
.fund-brand strong {
  display: block;
  font-size: 20px;
  letter-spacing: .025em;
}
.fund-brand span {
  display: block;
  margin-top: 2px;
  color: #c8b8c3;
  font-size: 11px;
  letter-spacing: .08em;
}
.aside-section {
  position: relative;
  z-index: 1;
  margin-top: 16px;
}
.aside-bottom { margin-top: 26px; }
.aside-caption {
  display: block;
  padding: 0 14px 8px;
  color: #a58b9d;
  font-size: 10px;
  font-weight: 700;
  letter-spacing: .16em;
}
.fund-menu {
  border-right: none;
}
.fund-menu :deep(.el-menu-item) {
  height: 46px;
  margin: 4px 0;
  border-radius: 12px;
}
.fund-menu :deep(.el-menu-item:hover) {
  background: rgba(255,255,255,.07) !important;
}
.fund-menu :deep(.el-menu-item.is-active) {
  color: #fff !important;
  background:
    linear-gradient(
      90deg,
      rgba(141, 58, 116, .86),
      rgba(195, 106, 169, .28)
    ) !important;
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
  box-shadow: 0 8px 20px rgba(113, 10, 83, .2);
}
.account-copy {
  min-width: 0;
  flex: 1;
}
.account-copy strong,
.account-copy span {
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.account-copy strong { font-size: 13px; }
.account-copy span { margin-top: 3px; color: #c8b8c3; font-size: 11px; }
.logout-button {
  width: 30px;
  height: 30px;
  display: grid;
  place-items: center;
  padding: 0;
  color: #c8b8c3;
  border: 0;
  border-radius: 9px;
  background: transparent;
  cursor: pointer;
}
.logout-button:hover { color: #fff; background: rgba(255,255,255,.08); }
.fund-main { min-width: 0; }
.fund-header {
  min-height: 104px;
  padding: 24px 38px 20px;
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 20px;
  border-bottom: 1px solid rgba(113, 10, 83, .12);
  background: rgba(255, 255, 255, .64);
  backdrop-filter: blur(18px) saturate(130%);
  box-shadow: 0 8px 30px rgba(66, 17, 53, .06);
}
.header-kicker {
  display: block;
  margin-bottom: 7px;
  color: var(--mt-primary-light);
  font-size: 10px;
  font-weight: 800;
  letter-spacing: .17em;
}
.fund-header h1 {
  margin: 0;
  color: var(--mt-primary);
  font-size: 25px;
  letter-spacing: .015em;
}
.header-status {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  color: var(--mt-muted);
  font-size: 12px;
  border: 1px solid var(--mt-line);
  border-radius: 999px;
  background: rgba(255, 255, 255, .65);
}
.status-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--mt-accent);
  box-shadow: 0 0 0 4px rgba(195, 106, 169, .14);
}
.fund-content {
  width: min(1280px, 100%);
  margin: 0 auto;
  padding: 30px 38px 48px;
}

@media (max-width: 820px) {
  .fund-shell { display: block; }
  .fund-aside {
    position: relative;
    width: 100%;
    height: auto;
    padding: 16px;
  }
  .fund-brand { padding-bottom: 12px; }
  .aside-caption, .aside-bottom, .account-card { display: none; }
  .aside-section { margin-top: 0; }
  .fund-menu { display: flex; }
  .fund-menu :deep(.el-menu-item) { flex: 1; margin: 0; }
  .fund-header { padding: 20px; }
  .header-status { display: none; }
  .fund-content { padding: 22px 16px 38px; }
}
</style>
