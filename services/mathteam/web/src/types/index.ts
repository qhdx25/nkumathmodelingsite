/**
 * 与后端 Pydantic Schema 一一对应的 TypeScript 类型。
 * 前后端共享同一份“数据形状”的约定：
 *   - 后端用 Pydantic 校验入参、过滤出参
 *   - 前端用这些类型获得 IDE 自动补全与编译期检查
 */

// ---------- 用户与认证 ----------
export type UserRole =
  | 'student'
  | 'leader'
  | 'teacher'
export type UserStatus = 'active' | 'disabled'

export interface UserOut {
  id: number
  username: string
  email: string
  real_name: string | null
  school: string | null
  student_number: string | null
  college: string | null
  phone: string | null
  qq: string | null
  wechat: string | null
  github: string | null
  role: UserRole
  is_admin: boolean
  status: UserStatus
  created_at: string
  identities: string[]
  permissions: string[]
}

export interface IdentityDefinition {
  key: string
  name: string
  description: string | null
  sort_order: number
  is_builtin: boolean
}

export interface PermissionDefinition {
  key: string
  module: string
  action: string
  name: string
  description: string | null
  sort_order: number
}

export interface PermissionMatrixRow extends IdentityDefinition {
  permission_keys: string[]
}

export interface PermissionMatrix {
  identities: PermissionMatrixRow[]
  permissions: PermissionDefinition[]
}

export interface AccessUser {
  id: number
  username: string
  real_name: string | null
  email: string
  role: UserRole
  is_admin: boolean
  identities: string[]
  effective_permissions: string[]
}

export interface WorkspaceModule {
  key: 'teams' | 'assessments' | 'funding' | string
  name: string
  description: string
  path: string
  permissions: string[]
  accessible: boolean
  metric_label: string
  metric_value: number
  secondary_label: string
  secondary_value: number
}

export interface Token {
  access_token: string
  token_type: string
}

// ---------- 能力维度 ----------
export type CapabilityCategory =
  | 'foundation'
  | 'implementation'
  | 'analysis'
  | 'modeling'
  | 'writing'
  | 'collaboration'

export interface Capability {
  id: number
  name: string
  category: CapabilityCategory
  weight: number
  description: string | null
}

// ---------- 个人画像 ----------
export interface SkillView {
  capability_id: number
  name: string
  category: string
  level: number
  weight: number
}

export interface ProjectExperience {
  title: string
  role: string
  description?: string | null
  start_date?: string | null
  end_date?: string | null
  award_level?:
    | 'international'
    | 'national'
    | 'provincial'
    | 'school'
    | 'participation'
    | 'other'
    | null
}

export interface Preference {
  preferred_roles: string[]
  avoid_roles: string[]
  preferred_track: string | null
  weekly_hours: number
}

export interface ProfileOut {
  user_id: number
  username: string
  role: UserRole
  is_admin: boolean
  real_name: string | null
  school: string | null
  student_number: string | null
  college: string | null
  phone: string | null
  email: string
  qq: string | null
  wechat: string | null
  github: string | null
  skills: SkillView[]
  projects: ProjectExperience[]
  competitions: ProjectExperience[]
  preference: Preference
  resume: ResumeOut | null
}

export interface ProfileUpdate {
  real_name?: string | null
  school?: string | null
  student_number?: string | null
  college?: string | null
  phone?: string | null
  email?: string | null
  qq?: string | null
  wechat?: string | null
  github?: string | null
  skills?: { capability_id: number; level: number }[]
  projects?: ProjectExperience[]
  competitions?: ProjectExperience[]
  preference?: Preference
}

export interface ResumeOut {
  name: string
  mime_type: string
  size: number
  uploaded_at: string | null
  download_url: string
}

// ---------- 团队 ----------
export type TeamStatus = 'forming' | 'recruiting' | 'active' | 'archived'

export interface TeamOut {
  id: number
  name: string
  description: string | null
  competition_track: string
  max_size: number
  status: TeamStatus
  created_by: number
  created_at: string
  member_count: number
}

export interface TeamMemberOut {
  user_id: number
  username: string
  role: 'leader' | 'member'
  joined_at: string
}

export interface TeamDetail extends TeamOut {
  members: TeamMemberOut[]
}

export interface TeamProfileOut {
  team_id: number
  team_name: string
  member_count: number
  coverage: Record<string, { members: number; avg_level: number }>
  gaps: string[]
  weak: string[]
  composite_score: number
  score_grade: string
  score_algorithm_version: string
  score_breakdown: Record<
    'skill_strength' | 'skill_coverage' | 'awards' | 'experience' | 'composition',
    DimensionScore
  >
  score_summary: string
}

// ---------- 招募 ----------
export interface RecruitmentOut {
  id: number
  team_id: number
  title: string
  competition_track: string
  target_size: number
  required_roles: string[]
  required_skills: string[]
  description: string | null
  status: 'open' | 'closed'
  created_at: string
  current_members: number
}

export interface TeamCard {
  id: number
  team_id: number
  title: string
  competition_track: string
  target_size: number
  required_skills: string[]
  current_members: number
  team_name: string
  team_status: string
}

export interface Page<T> {
  items: T[]
  total: number
  skip: number
  limit: number
}

// ---------- 申请 ----------
export type ApplicationStatus = 'pending' | 'accepted' | 'rejected'

export interface ApplicationOut {
  id: number
  recruitment_id: number
  team_id: number
  applicant_id: number
  status: ApplicationStatus
  message: string | null
  review_note: string | null
  created_at: string
  reviewed_at: string | null
}

export interface ApplicationWithApplicant extends ApplicationOut {
  applicant: {
    id: number
    username: string
    real_name: string | null
    school: string | null
    student_number: string | null
    college: string | null
  } | null
  skills: { name: string; level: number }[]
  resume: ResumeOut | null
}

// ---------- 推荐 ----------
export interface DimensionScore {
  score: number
  weight: number
  reason: string
}

export interface RecommendationItem {
  target_type: 'recruitment' | 'user'
  target_id: number
  title: string
  team_id: number | null
  score: number
  breakdown: Record<'skill_match' | 'complement' | 'experience' | 'role_fit' | 'time_fit' | 'preference_fit', DimensionScore>
  strengths: string[]
  gaps: string[]
}

export interface RecommendationOut {
  id: number
  user_id: number
  target_type: string
  target_id: number
  score: number
  breakdown: Record<string, unknown>
  strengths: string[]
  gaps: string[]
  algorithm_version: string
  created_at: string
}

// ---------- 消息与通知 ----------
export interface MessageOut {
  id: number
  team_id: number
  sender_id: number
  sender_name: string
  content: string
  message_type: 'text' | 'system' | 'resource'
  attachment: AttachmentOut | null
  created_at: string
}

export interface AttachmentOut {
  name: string
  kind: 'image' | 'video' | 'file'
  mime_type: string
  size: number
  expires_at: string | null
  expired: boolean
  download_url: string | null
}

export interface ChatPolicy {
  max_bytes: number
  retention_hours: number
  cleanup_interval_seconds: number
  allowed_kinds: ('image' | 'video' | 'file')[]
}

export interface NotificationOut {
  id: number
  user_id: number
  title: string
  content: string | null
  is_read: boolean
  created_at: string
}

// ---------- 资金审批 ----------
export type FundingStatus = 'pending' | 'approved' | 'rejected'
export type FundingCategory =
  | 'activity'
  | 'travel'
  | 'material'
  | 'contest'
  | 'other'

export interface FundingPerson {
  id: number
  username: string
  real_name: string | null
  school: string | null
  student_number: string | null
  college: string | null
}

export interface FundingTimelineEvent {
  id: number
  action: 'submitted' | 'approved' | 'rejected'
  operator: FundingPerson
  note: string | null
  created_at: string
}

export interface FundingRequestOut {
  id: number
  applicant_id: number
  title: string
  category: FundingCategory
  amount: number
  purpose: string
  budget_details: string | null
  expected_date: string | null
  status: FundingStatus
  review_note: string | null
  reviewed_by: number | null
  created_at: string
  updated_at: string
  reviewed_at: string | null
}

export interface FundingRequestDetail extends FundingRequestOut {
  applicant: FundingPerson
  timeline: FundingTimelineEvent[]
}

export interface FundingStats {
  total: number
  pending: number
  approved: number
  rejected: number
  approved_amount: number
}

// ---------- 线上测试与阅卷 ----------
export type AssessmentStatus = 'draft' | 'published' | 'closed'
export type AssessmentPhase =
  | 'draft'
  | 'upcoming'
  | 'open'
  | 'ended'
  | 'closed'
export type AssessmentFileKind = 'paper' | 'bundle'

export interface AssessmentFileOut {
  id: number
  kind: AssessmentFileKind
  name: string
  mime_type: string
  size: number
  download_url: string
  created_at: string
}

export interface SubmissionFileOut {
  id: number
  name: string
  mime_type: string
  size: number
  download_url: string
}

export interface AssessmentGrade {
  score: number
  comment: string | null
  grader: {
    id: number
    username: string
    real_name: string | null
    school: string | null
    student_number: string | null
    college: string | null
  } | null
  graded_at: string
}

export interface AssessmentSubmission {
  id: number
  assessment_id: number
  user_id: number
  latest_version: number
  submitted_at: string | null
  files: SubmissionFileOut[]
  grade: AssessmentGrade | null
  is_graded: boolean
}

export interface Assessment {
  id: number
  title: string
  description: string | null
  instructions: string | null
  start_at: string
  end_at: string
  max_score: number
  status: AssessmentStatus
  phase: AssessmentPhase
  can_enter: boolean
  created_by: number
  creator: {
    id: number
    username: string
    real_name: string | null
    school: string | null
    student_number: string | null
    college: string | null
  } | null
  files: AssessmentFileOut[]
  my_submission: AssessmentSubmission | null
  submission_count: number
  pending_count: number
  graded_count: number
  created_at: string
  published_at: string | null
}

export interface AssessmentCreate {
  title: string
  description?: string | null
  instructions?: string | null
  start_at: string
  end_at: string
  max_score: number
}

export interface TeacherSubmission {
  submission_id: number
  student: {
    id: number
    username: string
    real_name: string | null
    school: string | null
    student_number: string | null
    college: string | null
  }
  latest_version: number
  version_count: number
  submitted_at: string
  file_count: number
  is_graded: boolean
  score: number | null
}

export interface AssessmentStats {
  participant_count: number
  submitted_count: number
  pending_count: number
  graded_count: number
  submission_version_count: number
  average_score: number | null
  highest_score: number | null
  lowest_score: number | null
}

export interface AssessmentResult {
  assessment_id: number
  title: string
  score: number
  max_score: number
  rank: number
  participant_count: number
  submission_version: number
  comment: string | null
  graded_at: string
}

export interface SubmissionVersionDetail {
  id: number
  version_no: number
  submitted_at: string
  files: SubmissionFileOut[]
  grade: AssessmentGrade | null
}

export interface SubmissionDetail extends AssessmentSubmission {
  versions: SubmissionVersionDetail[]
}

// ---------- 项目申报与文档 ----------
export type ProjectStatus =
  | 'draft'
  | 'pending'
  | 'approved'
  | 'rejected'
  | 'archived'

export interface ProjectPerson {
  id: number
  username: string
  real_name: string | null
  school: string | null
  college: string | null
}

export interface ProjectMember {
  user: ProjectPerson
  role: string
  joined_at: string
}

export interface ProjectProgress {
  id: number
  title: string
  content: string
  progress_percent: number
  author: ProjectPerson
  created_at: string
}

export interface ProjectTimeline {
  id: number
  action: string
  operator: ProjectPerson
  note: string | null
  created_at: string
}

export interface ProjectSummary {
  id: number
  title: string
  project_type: string
  summary: string
  status: ProjectStatus
  owner: ProjectPerson
  start_date: string
  end_date: string
  estimated_budget: number
  actual_budget: number | null
  members: ProjectMember[]
  latest_progress: ProjectProgress | null
  document_count: number
  created_at: string
  updated_at: string
}

export interface ProjectDetail extends ProjectSummary {
  description: string
  review_note: string | null
  reviewer: ProjectPerson | null
  submitted_at: string | null
  reviewed_at: string | null
  progress: ProjectProgress[]
  timeline: ProjectTimeline[]
}

export interface ProjectMemberInput {
  user_id: number
  role: string
}

export interface ProjectCreate {
  title: string
  project_type: string
  summary: string
  description: string
  start_date: string
  end_date: string
  estimated_budget: number
  members: ProjectMemberInput[]
}

export type DocumentCategory =
  | 'meeting_minutes'
  | 'project_application'
  | 'project_progress'
  | 'report'
  | 'policy'
  | 'other'

export interface DocumentOut {
  id: number
  title: string
  category: DocumentCategory
  source_type: 'meeting' | 'project' | 'general'
  project_id: number | null
  project_title: string | null
  owner: ProjectPerson
  original_name: string | null
  tags: string[]
  size: number
  excerpt: string
  markdown: string | null
  download_url: string
  created_at: string
  updated_at: string
}
