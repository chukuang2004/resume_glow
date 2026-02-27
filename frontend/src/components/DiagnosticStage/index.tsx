import React, { useState, useEffect } from 'react';
import { Card, Input, Button, message, Spin, Tag } from 'antd';
import { SendOutlined } from '@ant-design/icons';
import RadarChart from './RadarChart';
import InterviewBox from './InterviewBox';
import { getStatus, submitAnswer } from '../../services/api';
import type { RadarData, ScoreDetails, ErrorInfo } from '../../types';
import './index.css';

const { TextArea } = Input;

interface DiagnosticStageProps {
  threadId: string;
  onComplete: (radarData: RadarData, optimizedContent: string, editSummary: string, originalContent: string) => void;
  onProfileConfirming?: () => void;
  onError?: (errorInfo: ErrorInfo) => void;  // 新增：错误回调
  onReset?: () => void;
}

const DiagnosticStage: React.FC<DiagnosticStageProps> = ({ 
  threadId, 
  onComplete, 
  onProfileConfirming,
  onError,
  onReset 
}) => {
  const [radarData, setRadarData] = useState<RadarData | null>(null);
  const [currentQuestion, setCurrentQuestion] = useState<string>('');
  const [answer, setAnswer] = useState<string>('');
  const [scoreDetails, setScoreDetails] = useState<ScoreDetails | null>(null);
  const [loading, setLoading] = useState<boolean>(false);
  const [submitting, setSubmitting] = useState<boolean>(false);
  const [status, setStatus] = useState<'PENDING' | 'ANALYZING' | 'INTERVIEWING' | 'SUCCESS' | 'ERROR'>('PENDING');

  // 轮询状态
  useEffect(() => {
    if (!threadId) return;

    const pollStatus = async () => {
      try {
        setLoading(true);
        const response = await getStatus(threadId);
        
        if (response.code === 200 && response.data) {
          const data = response.data;
          setStatus(data.status);

          if (data.radar_data) {
            setRadarData(data.radar_data);
          }

          if (data.score_details) {
            setScoreDetails(data.score_details);
          }

          if (data.next_action === 'COMPLETED' && data.optimized_content) {
            // 任务完成
            setStatus('SUCCESS');
            const finalRadarData = data.radar_data || radarData;
            if (finalRadarData) {
              onComplete(
                finalRadarData,
                data.optimized_content,
                data.edit_summary || '',
                data.resume_raw || ''
              );
            }
            return;
          }

          if (data.status === 'PENDING') {
            setStatus('PENDING');
            setCurrentQuestion('');
          } else if (data.status === 'ERROR') {
            setStatus('ERROR');
            setCurrentQuestion('');
            // 错误状态：调用 onError 通知父组件
            if (data.error_info && onError) {
              onError(data.error_info);
            }
            return;
          } else if (data.status === 'PROFILE_CONFIRMING') {
            // 如果状态是PROFILE_CONFIRMING，通知父组件切换到画像确认阶段
            if (onProfileConfirming) {
              onProfileConfirming();
            }
            setStatus('ANALYZING');
            setCurrentQuestion('');
          } else if (data.interview?.question) {
            setCurrentQuestion(data.interview.question);
            setStatus('INTERVIEWING');
          } else if (data.status === 'ANALYZING' || data.status === 'DIAGNOSING') {
            setStatus('ANALYZING');
            setCurrentQuestion('');
          }
        }
      } catch (error: any) {
        console.error('轮询状态失败:', error);
        message.error(error.response?.data?.message || '获取状态失败，请稍后重试');
      } finally {
        setLoading(false);
      }
    };

    // 立即执行一次
    pollStatus();

    // 每3秒轮询一次（ERROR状态时停止轮询）
    let interval: NodeJS.Timeout;
    if (status !== 'ERROR') {
      interval = setInterval(pollStatus, 3000);
    }

    return () => {
      if (interval) clearInterval(interval);
    };
  }, [threadId, onComplete, onProfileConfirming, onError, status]);

  const handleSubmitAnswer = async () => {
    if (!answer.trim()) {
      message.warning('请输入您的回答');
      return;
    }

    try {
      setSubmitting(true);
      const response = await submitAnswer(threadId, answer);
      
      if (response.code === 200) {
        message.success('信息提交成功，正在重新评估...');
        setAnswer('');
        setCurrentQuestion('');
        setStatus('ANALYZING');
        // 触发重新轮询
        setTimeout(() => {
          const pollStatus = async () => {
            const res = await getStatus(threadId);
            if (res.code === 200 && res.data) {
              if (res.data.radar_data) {
                setRadarData(res.data.radar_data);
              }
              if (res.data.interview?.question) {
                setCurrentQuestion(res.data.interview.question);
                setStatus('INTERVIEWING');
              }
            }
          };
          pollStatus();
        }, 2000);
      }
    } catch (error: any) {
      console.error('提交回答失败:', error);
      message.error(error.response?.data?.message || '提交失败，请稍后重试');
    } finally {
      setSubmitting(false);
    }
  };

  const getDimensionStatus = (value: number) => {
    if (value >= 80) return { color: 'success', text: '优秀' };
    if (value >= 60) return { color: 'warning', text: '良好' };
    return { color: 'error', text: '待补充' };
  };

  return (
    <div className="diagnostic-stage">
      <div className="diagnostic-header">
        <h2>AI 智能诊断中</h2>
        {status === 'PENDING' && (
          <div className="progress-info">
            <Spin size="small" /> 正在处理上传的文件...
          </div>
        )}
        {status === 'ANALYZING' && (
          <div className="progress-info">
            <Spin size="small" /> AI 专家正在分析您的简历...
          </div>
        )}
      </div>

      <div className="diagnostic-content">
        <div className="left-panel">
          <Card title="五维匹配度评分" className="radar-card">
            {radarData ? (
              <>
                <RadarChart data={radarData} />
                <div className="dimension-list">
                  <div className="dimension-item">
                    <span className="dimension-label">岗位匹配度</span>
                    <Tag color={getDimensionStatus(radarData.matching).color}>
                      {radarData.matching}/100分 - {getDimensionStatus(radarData.matching).text}
                    </Tag>
                  </div>
                  <div className="dimension-item">
                    <span className="dimension-label">技术栈完备度</span>
                    <Tag color={getDimensionStatus(radarData.tech_stack).color}>
                      {radarData.tech_stack}/100分 - {getDimensionStatus(radarData.tech_stack).text}
                    </Tag>
                  </div>
                  <div className="dimension-item">
                    <span className="dimension-label">影响力与量化</span>
                    <Tag color={getDimensionStatus(radarData.impact).color}>
                      {radarData.impact}/100分 - {getDimensionStatus(radarData.impact).text}
                    </Tag>
                  </div>
                  <div className="dimension-item">
                    <span className="dimension-label">逻辑与结构</span>
                    <Tag color={getDimensionStatus(radarData.structure).color}>
                      {radarData.structure}/100分 - {getDimensionStatus(radarData.structure).text}
                    </Tag>
                  </div>
                  <div className="dimension-item">
                    <span className="dimension-label">职业化程度</span>
                    <Tag color={getDimensionStatus(radarData.professionalism).color}>
                      {radarData.professionalism}/100分 - {getDimensionStatus(radarData.professionalism).text}
                    </Tag>
                  </div>
                </div>
                {scoreDetails && (
                  <div className="score-summary">
                    <div className="total-score">
                      平均分: <strong>{scoreDetails.current_total}/100</strong> 分
                      <span style={{ fontSize: 12, color: '#999', marginLeft: 8 }}>
                        (五个维度的平均分，每项满分100分)
                      </span>
                    </div>
                    {scoreDetails.suggestion && (
                      <div className="suggestion">{scoreDetails.suggestion}</div>
                    )}
                  </div>
                )}
              </>
            ) : (
              <div className="empty-radar">
                <Spin size="large" />
                <p>正在生成诊断报告...</p>
              </div>
            )}
          </Card>
        </div>

        <div className="right-panel">
          <Card title="AI 专家采访" className="interview-card">
            <InterviewBox
              question={currentQuestion}
              status={status}
              onAnswerChange={setAnswer}
              answer={answer}
              onSubmit={handleSubmitAnswer}
              submitting={submitting}
            />
          </Card>
        </div>
      </div>
    </div>
  );
};

export default DiagnosticStage;
