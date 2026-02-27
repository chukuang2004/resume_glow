// API 响应类型定义
export interface ApiResponse<T = any> {
  code: number;
  data: T;
  message: string;
}

// 雷达图数据
export interface RadarData {
  matching: number;
  tech_stack: number;
  impact: number;
  structure: number;
  professionalism: number;
}

// 诊断详情
export interface ScoreDetails {
  current_total: number;
  suggestion: string;
}

// 采访信息
export interface InterviewInfo {
  question: string;
  field_key?: string;
}

// 任务状态
export type TaskStatus = 'PENDING' | 'ANALYZING' | 'PROFILE_CONFIRMING' | 'INTERVIEWING' | 'SUCCESS' | 'ERROR';

// 下一步动作
export type NextAction = 'PROCESSING' | 'NEED_INFO' | 'COMPLETED' | 'ERROR';

// 错误信息
export interface ErrorInfo {
  type: string;           // 错误类型代码: SCANNED_PDF, EMPTY_FILE, UNSUPPORTED_FORMAT, PARSE_ERROR
  message: string;        // 用户友好的错误标题
  detail: string;         // 详细错误描述
  solution: string;       // 解决方案
}

// 用户画像
export interface UserProfile {
  experience_level: 'fresh_graduate' | 'junior' | 'mid' | 'senior';
  resume_quality: 'well_structured' | 'chronological' | 'fragmented';
  data_richness: 'rich' | 'moderate' | 'poor';
  project_experience: 'rich' | 'moderate' | 'poor';
  reasoning?: {
    experience_level?: string;
    resume_quality?: string;
    data_richness?: string;
    project_experience?: string;
  };
}

// 状态查询响应
export interface StatusResponse {
  status: TaskStatus;
  next_action: NextAction;
  radar_data?: RadarData;
  score_details?: ScoreDetails;
  interview?: InterviewInfo;
  optimized_content?: string;
  edit_summary?: string;
  user_profile?: UserProfile;
  error_info?: ErrorInfo;  // 错误详情（ERROR状态时）
}

// 初始化响应
export interface InitResponse {
  thread_id: string;
  status: string;
}

// 应用状态
export type AppStage = 'UPLOAD' | 'ANALYZING' | 'PROFILE_CONFIRMING' | 'INTERVIEWING' | 'COMPLETED' | 'ERROR';

export interface AppState {
  stage: AppStage;
  threadId: string | null;
  radarData: RadarData | null;
  currentQuestion: string | null;
  optimizedContent: string | null;
  originalContent: string | null;
  scoreDetails: ScoreDetails | null;
  editSummary: string | null;
}
