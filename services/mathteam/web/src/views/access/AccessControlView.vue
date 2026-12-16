<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { Key, User } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { accessApi } from '@/api'
import type {
  AccessUser,
  PermissionDefinition,
  PermissionMatrix,
  PermissionMatrixRow,
} from '@/types'

const loading = ref(false)
const saving = ref(false)
const matrix = ref<PermissionMatrix | null>(null)
const activeIdentity = ref('student')
const users = ref<AccessUser[]>([])
const keyword = ref('')
const userDialogVisible = ref(false)
const editingUser = ref<AccessUser | null>(null)
const editingIdentities = ref<string[]>([])

const selectedRow = computed<PermissionMatrixRow | null>(() =>
  matrix.value?.identities.find((item) => item.key === activeIdentity.value) || null,
)

const groupedPermissions = computed(() => {
  const groups = new Map<string, PermissionDefinition[]>()
  for (const permission of matrix.value?.permissions || []) {
    const items = groups.get(permission.module) || []
    items.push(permission)
    groups.set(permission.module, items)
  }
  return [...groups.entries()]
})

const moduleNames: Record<string, string> = {
  teams: '组队平台',
  assessments: '线上测试',
  funding: '资金审批',
  projects: '项目申报',
  documents: '文档系统',
  users: '用户管理',
  permissions: '权限管理',
}

const actionNames: Record<string, string> = {
  view: '查看',
  create: '创建 / 修改',
  approve: '审批',
  manage: '管理',
}

function hasPermission(key: string): boolean {
  return selectedRow.value?.permission_keys.includes(key) === true
}

function togglePermission(key: string, checked: boolean): void {
  const row = selectedRow.value
  if (!row) return
  row.permission_keys = checked
    ? [...new Set([...row.permission_keys, key])]
    : row.permission_keys.filter((item) => item !== key)
}

async function loadMatrix(): Promise<void> {
  matrix.value = await accessApi.matrix()
  if (!matrix.value.identities.some((item) => item.key === activeIdentity.value)) {
    activeIdentity.value = matrix.value.identities[0]?.key || ''
  }
}

async function loadUsers(): Promise<void> {
  const page = await accessApi.users(keyword.value)
  users.value = page.items
}

async function load(): Promise<void> {
  loading.value = true
  try {
    await Promise.all([loadMatrix(), loadUsers()])
  } finally {
    loading.value = false
  }
}

async function saveMatrix(): Promise<void> {
  if (!selectedRow.value) return
  saving.value = true
  try {
    matrix.value = await accessApi.updatePermissions(
      selectedRow.value.key,
      selectedRow.value.permission_keys,
    )
    ElMessage.success('权限矩阵已更新，业务接口即时生效')
  } finally {
    saving.value = false
  }
}

function openUserEditor(user: AccessUser): void {
  editingUser.value = user
  editingIdentities.value = [...user.identities]
  userDialogVisible.value = true
}

async function saveUserIdentities(): Promise<void> {
  if (!editingUser.value) return
  saving.value = true
  try {
    const updated = await accessApi.updateUserIdentities(
      editingUser.value.id,
      editingIdentities.value,
    )
    users.value = users.value.map((item) => item.id === updated.id ? updated : item)
    userDialogVisible.value = false
    ElMessage.success('用户身份已更新')
  } finally {
    saving.value = false
  }
}

onMounted(load)
</script>

<template>
  <div v-loading="loading" class="access-page">
    <header class="page-head">
      <div>
        <div class="eyebrow">ACCESS CONTROL</div>
        <h1>身份与权限</h1>
        <p>身份决定权限，权限在数据库中实时生效。切换预设只改变分配结果，不改动业务代码。</p>
      </div>
      <el-tag type="success" effect="plain">动态权限矩阵</el-tag>
    </header>

    <section class="panel">
      <div class="section-title">
        <el-icon><Key /></el-icon>
        <div>
          <h2>身份权限矩阵</h2>
          <span>右侧勾选后保存，对应身份的用户下一次请求即按新权限校验。</span>
        </div>
      </div>

      <el-radio-group v-model="activeIdentity" class="identity-tabs">
        <el-radio-button
          v-for="identity in matrix?.identities"
          :key="identity.key"
          :value="identity.key"
        >
          {{ identity.name }}
        </el-radio-button>
      </el-radio-group>

      <div v-if="selectedRow" class="matrix-layout">
        <aside class="identity-card">
          <span class="identity-code">{{ selectedRow.key }}</span>
          <h3>{{ selectedRow.name }}</h3>
          <p>{{ selectedRow.description }}</p>
          <el-tag size="small">{{ selectedRow.permission_keys.length }} 项权限</el-tag>
        </aside>

        <div class="permission-groups">
          <div
            v-for="[module, permissions] in groupedPermissions"
            :key="module"
            class="permission-group"
          >
            <div class="group-head">
              <strong>{{ moduleNames[module] || module }}</strong>
              <span>{{ permissions.length }} 项</span>
            </div>
            <div
              v-for="permission in permissions"
              :key="permission.key"
              class="permission-row"
            >
              <el-checkbox
                :model-value="hasPermission(permission.key)"
                :disabled="saving"
                :aria-label="`${selectedRow.name}：${permission.name}`"
                @update:model-value="togglePermission(permission.key, $event)"
              />
              <span class="permission-name">{{ permission.name }}</span>
              <el-tag size="small" effect="plain">
                {{ actionNames[permission.action] || permission.action }}
              </el-tag>
              <small>{{ permission.description }}</small>
            </div>
          </div>
        </div>
      </div>

      <div class="save-bar">
        <span>修改仅影响所选身份；网站运维管理员必须保留用户与权限管理能力。</span>
        <el-button type="primary" :loading="saving" @click="saveMatrix">
          保存当前身份
        </el-button>
      </div>
    </section>

    <section class="panel">
      <div class="section-title">
        <el-icon><User /></el-icon>
        <div>
          <h2>用户身份分配</h2>
          <span>学生 / 教师基础身份来自账号角色，可在其基础上追加协会治理身份。</span>
        </div>
      </div>
      <div class="user-tools">
        <el-input
          v-model="keyword"
          clearable
          placeholder="搜索用户名、姓名或邮箱"
          @keyup.enter="loadUsers"
          @clear="loadUsers"
        />
        <el-button @click="loadUsers">查询</el-button>
      </div>
      <el-table :data="users" stripe>
        <el-table-column prop="username" label="用户名" min-width="120" />
        <el-table-column prop="real_name" label="姓名" min-width="110" />
        <el-table-column prop="email" label="邮箱" min-width="210" />
        <el-table-column label="当前身份" min-width="260">
          <template #default="{ row }">
            <el-tag
              v-for="key in row.identities"
              :key="key"
              size="small"
              class="identity-tag"
            >
              {{ matrix?.identities.find((item) => item.key === key)?.name || key }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="有效权限" width="105">
          <template #default="{ row }">{{ row.effective_permissions.length }}</template>
        </el-table-column>
        <el-table-column label="操作" width="100" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="openUserEditor(row)">调整身份</el-button>
          </template>
        </el-table-column>
      </el-table>
    </section>

    <el-dialog v-model="userDialogVisible" title="调整用户身份" width="520px">
      <p class="dialog-user">
        {{ editingUser?.real_name || editingUser?.username }}
        <span>{{ editingUser?.email }}</span>
      </p>
      <el-checkbox-group v-model="editingIdentities" class="identity-picker">
        <el-checkbox
          v-for="identity in matrix?.identities"
          :key="identity.key"
          :value="identity.key"
          :disabled="identity.key === 'website_operator' && !editingUser?.is_admin"
        >
          {{ identity.name }}
        </el-checkbox>
      </el-checkbox-group>
      <template #footer>
        <el-button @click="userDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="saveUserIdentities">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.access-page { padding: 28px; color: #2d2230; }
.page-head, .panel { background: rgba(255, 255, 255, .88); border: 1px solid #eaddea; border-radius: 18px; box-shadow: 0 14px 46px rgba(64, 22, 52, .08); }
.page-head { display: flex; align-items: flex-start; justify-content: space-between; padding: 26px 30px; margin-bottom: 18px; }
.eyebrow { color: #9b4b80; letter-spacing: .18em; font-size: 11px; font-weight: 800; }
h1 { margin: 7px 0 6px; font-size: 28px; }
.page-head p, .section-title span, .identity-card p, .save-bar span { color: #766672; margin: 0; }
.panel { padding: 24px; margin-bottom: 18px; }
.section-title { display: flex; gap: 12px; align-items: center; margin-bottom: 20px; }
.section-title .el-icon { width: 38px; height: 38px; border-radius: 12px; color: #fff; background: #8d3a74; }
.section-title h2 { margin: 0 0 4px; font-size: 18px; }
.identity-tabs { margin-bottom: 18px; }
.matrix-layout { display: grid; grid-template-columns: 230px minmax(0, 1fr); gap: 18px; }
.identity-card { min-height: 220px; border-radius: 16px; padding: 22px; color: #fff; background: linear-gradient(155deg, #5d123f, #9b4b80); }
.identity-code { font: 700 11px/1.4 ui-monospace, monospace; opacity: .72; }
.identity-card h3 { margin: 18px 0 8px; font-size: 22px; }
.identity-card p { color: rgba(255,255,255,.72); line-height: 1.7; min-height: 64px; }
.permission-groups { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; }
.permission-group { border: 1px solid #eee2ec; border-radius: 13px; padding: 14px; background: #fffafd; }
.group-head { display: flex; justify-content: space-between; padding-bottom: 9px; border-bottom: 1px solid #f0e5ee; }
.group-head span, .permission-row small { color: #95818f; font-size: 11px; }
.permission-row { display: grid; grid-template-columns: auto 1fr auto; gap: 7px; align-items: center; padding: 9px 0; }
.permission-row small { grid-column: 2 / 4; padding-left: 24px; }
.permission-name { font-size: 13px; font-weight: 650; }
.save-bar { display: flex; justify-content: space-between; align-items: center; gap: 18px; margin-top: 18px; padding-top: 18px; border-top: 1px solid #eee3ec; }
.user-tools { display: flex; gap: 10px; max-width: 480px; margin-bottom: 14px; }
.identity-tag { margin: 2px 6px 2px 0; }
.dialog-user { display: flex; flex-direction: column; gap: 3px; padding: 12px 14px; background: #faf4f8; border-radius: 10px; }
.dialog-user span { color: #8d7a88; font-size: 12px; }
.identity-picker { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-top: 16px; }
@media (max-width: 900px) {
  .matrix-layout { grid-template-columns: 1fr; }
  .permission-groups { grid-template-columns: 1fr; }
}
</style>
