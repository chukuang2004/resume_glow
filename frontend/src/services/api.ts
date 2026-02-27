import axios from 'axios';
import type { ApiResponse, InitResponse, StatusResponse, UserProfile } from '../types';

const api = axios.create({
  baseURL: '/api/v1',
  timeout: 30000,
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (import.meta.env.DEV) {
      console.error('API错误:', error.response?.status, error.message);
    }
    return Promise.reject(error);
  }
);

// 上传简历和JD，初始化优化任务
export const uploadResume = async (
  resumeFile: File,
  jdContent: string,
  userId?: string
): Promise<ApiResponse<InitResponse>> => {
  const formData = new FormData();
  formData.append('resume_file', resumeFile);
  formData.append('jd_content', jdContent);
  if (userId) {
    formData.append('user_id', userId);
  }

  const response = await api.post<ApiResponse<InitResponse>>(
    '/resume/optimize',
    formData,
    {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    }
  );
  return response.data;
};

// 查询任务状态
export const getStatus = async (
  threadId: string
): Promise<ApiResponse<StatusResponse>> => {
  const response = await api.get<ApiResponse<StatusResponse>>(
    `/resume/status/${threadId}`
  );
  return response.data;
};

// 提交补充回答
export const submitAnswer = async (
  threadId: string,
  answer: string
): Promise<ApiResponse> => {
  const response = await api.post<ApiResponse>('/resume/answer', {
    thread_id: threadId,
    answer,
  });
  return response.data;
};

// 确认用户画像
export const confirmProfile = async (
  threadId: string,
  userProfile: UserProfile
): Promise<ApiResponse> => {
  const response = await api.post<ApiResponse>('/resume/confirm-profile', {
    thread_id: threadId,
    user_profile: userProfile,
  });
  return response.data;
};

// 下载优化后的简历
export const downloadResume = async (
  threadId: string,
  format: 'pdf' | 'docx' = 'pdf'
): Promise<Blob> => {
  const response = await api.get(`/resume/download/${threadId}?format=${format}`, {
    responseType: 'blob',
  });
  return response.data;
};

export default api;
