/** 通用格式化工具 */

export function formatDate(value?: string | null): string {
  if (!value) return '—'
  // 后端返回 UTC ISO 字符串，toLocaleString 会按浏览器本地时区展示
  return new Date(value).toLocaleString('zh-CN', {
    year: 'numeric', month: '2-digit', day: '2-digit',
    hour: '2-digit', minute: '2-digit',
  })
}

export function formatCurrency(value: number): string {
  return new Intl.NumberFormat('zh-CN', {
    style: 'currency',
    currency: 'CNY',
    minimumFractionDigits: 2,
  }).format(value)
}

export function formatFileSize(value: number): string {
  if (value < 1024) return `${value} B`
  if (value < 1024 * 1024) return `${(value / 1024).toFixed(1)} KB`
  return `${(value / (1024 * 1024)).toFixed(1)} MB`
}

export const categoryLabels: Record<string, string> = {
  foundation: '数学理论',
  implementation: '编程实现',
  analysis: '数据分析',
  modeling: '建模分析',
  writing: '论文写作',
  collaboration: '竞赛协作',
}

export const statusLabels: Record<string, string> = {
  forming: '组建中',
  recruiting: '招募中',
  active: '组队完成',
  archived: '已归档',
  open: '开放招募',
  closed: '已关闭',
  pending: '待处理',
  accepted: '已通过',
  rejected: '已拒绝',
  approved: '已通过',
}

export const fundingCategoryLabels: Record<string, string> = {
  activity: '活动经费',
  travel: '差旅交通',
  material: '物资采购',
  contest: '竞赛报名',
  other: '其他支出',
}

export const awardLevelLabels: Record<string, string> = {
  international: '国际级奖项',
  national: '国家级奖项',
  provincial: '省级/赛区奖项',
  school: '校级奖项',
  participation: '参赛经历',
  other: '其他奖项',
}

export const assessmentPhaseLabels: Record<string, string> = {
  draft: '草稿',
  upcoming: '未开始',
  open: '进行中',
  ended: '已结束',
  closed: '已关闭',
}

export const projectStatusLabels: Record<string, string> = {
  draft: '草稿',
  pending: '待审批',
  approved: '已批准',
  rejected: '已否决',
  archived: '已归档',
}

export const projectTypeLabels: Record<string, string> = {
  academic: '学术建设',
  competition: '竞赛项目',
  training: '培训活动',
  activity: '协会活动',
  publication: '出版成果',
  other: '其他项目',
}

export const documentCategoryLabels: Record<string, string> = {
  meeting_minutes: '会议纪要',
  project_application: '项目申报',
  project_progress: '项目进展',
  report: '工作报告',
  policy: '制度文件',
  other: '其他文档',
}

export function label(key: string): string {
  return statusLabels[key] || categoryLabels[key] || awardLevelLabels[key] ||
    fundingCategoryLabels[key] || projectStatusLabels[key] ||
    projectTypeLabels[key] || documentCategoryLabels[key] || key
}
