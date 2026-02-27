import React, { useState, useEffect } from 'react';
import { Input, Button, Empty } from 'antd';
import { SendOutlined } from '@ant-design/icons';
import { typewriterEffect } from '../../utils';
import './InterviewBox.css';

const { TextArea } = Input;

interface InterviewBoxProps {
  question: string;
  status: 'PENDING' | 'ANALYZING' | 'INTERVIEWING' | 'SUCCESS' | 'ERROR';
  answer: string;
  onAnswerChange: (value: string) => void;
  onSubmit: () => void;
  submitting: boolean;
}

const InterviewBox: React.FC<InterviewBoxProps> = ({
  question,
  status,
  answer,
  onAnswerChange,
  onSubmit,
  submitting,
}) => {
  const [displayedQuestion, setDisplayedQuestion] = useState<string>('');
  const [isTyping, setIsTyping] = useState<boolean>(false);

  useEffect(() => {
    if (question && status === 'INTERVIEWING') {
      setDisplayedQuestion('');
      setIsTyping(true);
      
      typewriterEffect(
        question,
        (char) => {
          setDisplayedQuestion((prev) => prev + char);
        },
        30
      ).then(() => {
        setIsTyping(false);
      });
    } else if (!question) {
      setDisplayedQuestion('');
    }
  }, [question, status]);

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && (e.metaKey || e.ctrlKey)) {
      onSubmit();
    }
  };

  if (status === 'PENDING') {
    return (
      <div className="interview-box analyzing">
        <div className="analyzing-content">
          <div className="loading-dots">
            <span></span>
            <span></span>
            <span></span>
          </div>
          <p>正在处理上传的文件，请稍候...</p>
        </div>
      </div>
    );
  }

  if (status === 'ERROR') {
    return (
      <div className="interview-box error">
        <div className="error-content">
          <p style={{ color: 'red' }}>处理失败，请重新上传文件</p>
        </div>
      </div>
    );
  }

  if (status === 'ANALYZING') {
    return (
      <div className="interview-box analyzing">
        <div className="analyzing-content">
          <div className="loading-dots">
            <span></span>
            <span></span>
            <span></span>
          </div>
          <p>AI 专家正在分析您的简历，请稍候...</p>
        </div>
      </div>
    );
  }

  if (status === 'SUCCESS') {
    return (
      <div className="interview-box success">
        <div className="success-content">
          <p>✓ 诊断完成！正在生成优化后的简历...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="interview-box">
      {question ? (
        <>
          <div className="question-section">
            <div className="question-header">
              <span className="ai-label">AI 专家提问</span>
            </div>
            <div className="question-content">
              {displayedQuestion}
              {isTyping && <span className="cursor">|</span>}
            </div>
          </div>

          <div className="answer-section">
            <TextArea
              value={answer}
              onChange={(e) => onAnswerChange(e.target.value)}
              placeholder="请输入您的回答，帮助 AI 更好地优化您的简历..."
              rows={6}
              onKeyDown={handleKeyPress}
              disabled={submitting}
            />
            <div className="answer-actions">
              <Button
                type="primary"
                icon={<SendOutlined />}
                onClick={onSubmit}
                loading={submitting}
                disabled={!answer.trim()}
                block
              >
                {submitting ? '提交中...' : '提交回答'}
              </Button>
              <div className="hint">
                提示：按 Ctrl/Cmd + Enter 快速提交
              </div>
            </div>
          </div>
        </>
      ) : (
        <Empty description="等待 AI 专家提问..." />
      )}
    </div>
  );
};

export default InterviewBox;
