import React, { useState } from 'react';
import { Layout, message } from 'antd';
import UploadStage from './components/UploadStage';
import DiagnosticStage from './components/DiagnosticStage';
import ProfileConfirmationStage from './components/ProfileConfirmationStage';
import ResultStage from './components/ResultStage';
import ErrorStage from './components/ErrorStage';
import { uploadResume } from './services/api';
import type { AppStage, RadarData, ErrorInfo } from './types';
import './App.css';

const { Header, Content } = Layout;

const App: React.FC = () => {
  const [stage, setStage] = useState<AppStage>('UPLOAD');
  const [threadId, setThreadId] = useState<string | null>(null);
  const [radarData, setRadarData] = useState<RadarData | null>(null);
  const [optimizedContent, setOptimizedContent] = useState<string | null>(null);
  const [originalContent, setOriginalContent] = useState<string | null>(null);
  const [editSummary, setEditSummary] = useState<string | null>(null);
  const [uploading, setUploading] = useState<boolean>(false);
  const [errorInfo, setErrorInfo] = useState<ErrorInfo | null>(null);


  const handleUpload = async (file: File, jdContent: string) => {
    try {
      setUploading(true);
      setOriginalContent(null); // 这里可以后续从文件解析获取
      
      const response = await uploadResume(file, jdContent);
      
      if (response.code === 200 && response.data) {
        setThreadId(response.data.thread_id);
        setStage('ANALYZING');
        if (response.data.status === 'PENDING') {
          message.success('文件上传成功，正在处理中...');
        } else {
          message.success('文件上传成功，AI 专家开始诊断...');
        }
      } else {
        message.error(response.message || '上传失败');
      }
    } catch (error: any) {
      if (import.meta.env.DEV) {
        console.error('上传失败:', error.message);
      }
      // FastAPI错误格式: {detail: "..."}
      const errorMessage = 
        error.response?.data?.detail || 
        error.response?.data?.message || 
        error.message || 
        '上传失败，请检查后端服务是否正常运行';
      
      message.error(errorMessage);
    } finally {
      setUploading(false);
    }
  };

  const handleDiagnosticComplete = (
    finalRadarData: RadarData,
    content: string,
    summary: string,
    originalContent: string
  ) => {
    setRadarData(finalRadarData);
    setOptimizedContent(content);
    setEditSummary(summary);
    setOriginalContent(originalContent);
    setStage('COMPLETED');
    message.success('简历优化完成！');
  };

  const handleError = (error: ErrorInfo) => {
    setErrorInfo(error);
    setStage('ERROR');
  };

  const handleReset = () => {
    setStage('UPLOAD');
    setThreadId(null);
    setRadarData(null);
    setOptimizedContent(null);
    setOriginalContent(null);
    setEditSummary(null);
    setErrorInfo(null);
  };

  return (
    <Layout className="app-layout">
      <Header className="app-header">
        <div className="header-content">
          <h1 className="app-title">✨ Resume Glow - AI 简历智能优化系统</h1>
          <p className="app-subtitle">3分钟，让你的简历匹配度提升 50%</p>
        </div>
      </Header>
      <Content className="app-content">
        {stage === 'UPLOAD' && (
          <UploadStage onStart={handleUpload} loading={uploading} />
        )}
        
        {(stage === 'ANALYZING' || stage === 'INTERVIEWING') && threadId && (
          <DiagnosticStage
            threadId={threadId}
            onComplete={handleDiagnosticComplete}
            onProfileConfirming={() => {
              // 当检测到PROFILE_CONFIRMING状态时，切换到画像确认阶段
              setStage('PROFILE_CONFIRMING');
            }}
            onError={handleError}
            onReset={handleReset}
          />
        )}
        
        {stage === 'PROFILE_CONFIRMING' && threadId && (
          <ProfileConfirmationStage
            threadId={threadId}
            onComplete={() => {
              // 画像确认后，继续到诊断阶段
              setStage('ANALYZING');
            }}
          />
        )}
        
        {stage === 'ERROR' && errorInfo && (
          <ErrorStage
            errorInfo={errorInfo}
            onReset={handleReset}
          />
        )}
        
        {stage === 'COMPLETED' && threadId && radarData && (
          <ResultStage
            threadId={threadId}
            originalContent={originalContent || '原始简历内容'}
            optimizedContent={optimizedContent}
            editSummary={editSummary || ''}
            radarData={radarData}
          />
        )}
        
        {stage !== 'UPLOAD' && (
          <div className="reset-button-container">
            <button className="reset-button" onClick={handleReset}>
              重新开始
            </button>
          </div>
        )}
      </Content>
    </Layout>
  );
};

export default App;
