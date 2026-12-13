import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router'
import { getToken } from '@/api'
import { useUserStore } from '@/stores/user'

/**
 * 路由表与导航守卫。
 * meta.requiresAuth：需要登录
 * meta.requiresAdmin：需要管理员角色
 */
const routes: RouteRecordRaw[] = [
  {
    path: '/login',
    name: 'login',
    component: () => import('@/views/LoginView.vue'),
    meta: { public: true, title: '登录' },
  },
  {
    path: '/register',
    name: 'register',
    component: () => import('@/views/RegisterView.vue'),
    meta: { public: true, title: '注册' },
  },
  {
    path: '/',
    component: () => import('@/layouts/MainLayout.vue'),
    children: [
      {
        path: '',
        name: 'home',
        component: () => import('@/views/HomeView.vue'),
        meta: { title: '首页' },
      },
      {
        path: 'profile',
        name: 'profile',
        component: () => import('@/views/ProfileView.vue'),
        meta: { requiresAuth: true, title: '个人中心' },
      },
      {
        path: 'teams',
        name: 'teams',
        component: () => import('@/views/TeamsView.vue'),
        meta: {
          requiresAuth: true,
          permission: 'teams.view',
          title: '我的团队',
        },
      },
      {
        path: 'teams/:id',
        name: 'team-detail',
        component: () => import('@/views/TeamDetailView.vue'),
        meta: {
          requiresAuth: true,
          permission: 'teams.view',
          title: '团队详情',
        },
      },
      {
        path: 'recruitments',
        name: 'recruitments',
        component: () => import('@/views/RecruitmentsView.vue'),
        meta: { title: '招募广场' },
      },
      {
        path: 'applications',
        name: 'applications',
        component: () => import('@/views/ApplicationsView.vue'),
        meta: {
          requiresAuth: true,
          permission: 'teams.view',
          title: '申请管理',
        },
      },
      {
        path: 'recommendations',
        name: 'recommendations',
        component: () => import('@/views/RecommendationsView.vue'),
        meta: {
          requiresAuth: true,
          permission: 'teams.view',
          title: '智能推荐',
        },
      },
      {
        path: 'chat',
        name: 'chat',
        component: () => import('@/views/ChatView.vue'),
        meta: {
          requiresAuth: true,
          permission: 'teams.view',
          title: '团队交流',
        },
      },
      {
        path: 'projects',
        name: 'projects',
        component: () => import('@/views/projects/ProjectListView.vue'),
        meta: {
          requiresAuth: true,
          permission: 'projects.view',
          title: '项目申报',
        },
      },
      {
        path: 'projects/:id(\\d+)',
        name: 'project-detail',
        component: () => import('@/views/projects/ProjectDetailView.vue'),
        meta: {
          requiresAuth: true,
          permission: 'projects.view',
          title: '项目详情',
        },
      },
      {
        path: 'documents',
        name: 'documents',
        component: () => import('@/views/documents/DocumentLibraryView.vue'),
        meta: {
          requiresAuth: true,
          permission: 'documents.view',
          title: '文档系统',
        },
      },
      {
        path: 'admin',
        name: 'admin',
        component: () => import('@/views/AdminView.vue'),
        meta: { requiresAuth: true, requiresAdmin: true, title: '后台管理' },
      },
      {
        path: 'admin/access',
        name: 'access-control',
        component: () => import('@/views/access/AccessControlView.vue'),
        meta: {
          requiresAuth: true,
          permission: 'permissions.manage',
          title: '身份与权限',
        },
      },
    ],
  },
  {
    path: '/assessments',
    component: () => import('@/layouts/AssessmentLayout.vue'),
    meta: { requiresAuth: true },
    children: [
      {
        path: '',
        name: 'assessment-list',
        component: () => import('@/views/assessments/AssessmentListView.vue'),
        meta: {
          requiresAuth: true,
          permission: 'assessments.take',
          title: '测试列表',
        },
      },
      {
        path: 'results',
        name: 'assessment-results',
        component: () => import('@/views/assessments/AssessmentResultsView.vue'),
        meta: {
          requiresAuth: true,
          permission: 'assessments.take',
          title: '成绩查询',
        },
      },
      {
        path: 'manage',
        name: 'assessment-manage',
        component: () =>
          import('@/views/assessments/TeacherAssessmentsView.vue'),
        meta: {
          requiresAuth: true,
          permission: 'assessments.create',
          title: '发布测试',
        },
      },
      {
        path: 'grading',
        name: 'assessment-grading',
        component: () => import('@/views/assessments/TeacherReviewView.vue'),
        meta: {
          requiresAuth: true,
          permission: 'assessments.grade',
          reviewTab: 'grading',
          title: '批阅试卷',
        },
      },
      {
        path: 'overview',
        name: 'assessment-overview',
        component: () => import('@/views/assessments/TeacherReviewView.vue'),
        meta: {
          requiresAuth: true,
          permission: 'assessments.grade',
          reviewTab: 'overview',
          title: '查看作答情况',
        },
      },
      {
        path: ':id(\\d+)',
        name: 'assessment-detail',
        component: () => import('@/views/assessments/AssessmentDetailView.vue'),
        meta: {
          requiresAuth: true,
          permission: 'assessments.take',
          title: '在线作答',
        },
      },
    ],
  },
  {
    path: '/funding',
    component: () => import('@/layouts/FundingLayout.vue'),
    meta: { requiresAuth: true },
    children: [
      {
        path: '',
        redirect: '/funding/requests',
      },
      {
        path: 'requests',
        name: 'funding-requests',
        component: () => import('@/views/funding/FundingRequestsView.vue'),
        meta: {
          requiresAuth: true,
          permission: 'funding.view',
          title: '我的资金申请',
        },
      },
      {
        path: 'review',
        name: 'funding-review',
        component: () => import('@/views/funding/FundingReviewView.vue'),
        meta: {
          requiresAuth: true,
          permission: 'funding.approve',
          title: '审批中心',
        },
      },
    ],
  },
  { path: '/:pathMatch(.*)*', redirect: '/' },
]

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes,
})

// 全局前置守卫：每次跳转前检查登录与角色
router.beforeEach(async (to) => {
  const store = useUserStore()
  const needsAuth = to.meta.requiresAuth === true

  if (needsAuth && !getToken()) {
    return { name: 'login', query: { redirect: to.fullPath } }
  }
  // 有 token 但还没拉过用户资料（例如刚刷新页面）
  if (getToken() && !store.user) {
    try {
      await store.fetchMe()
    } catch {
      store.logout()
      if (needsAuth) return { name: 'login' }
    }
  }
  if (to.meta.requiresAdmin && !store.isAdmin) {
    return { name: 'home' }
  }
  if (
    typeof to.meta.permission === 'string' &&
    !store.can(to.meta.permission)
  ) {
    return { name: 'home' }
  }
  return true
})

router.afterEach((to) => {
  document.title = `${(to.meta.title as string) || 'MathTeam'} · MathTeam`
})

export default router
