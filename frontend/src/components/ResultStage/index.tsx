import React, { useState } from 'react';
import { Card, Button, message, Spin } from 'antd';
import { DownloadOutlined, FilePdfOutlined, FileWordOutlined, ReloadOutlined } from '@ant-design/icons';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { downloadResume } from '../../services/api';
import type { RadarData } from '../../types';
import './index.css';

interface ResultStageProps {
  threadId: string;
  originalContent: string;
  optimizedContent: string;
  editSummary: string;
  radarData: RadarData;
}

const ResultStage: React.FC<ResultStageProps> = ({
  threadId,
  originalContent,
  optimizedContent,
  editSummary,
  radarData,
}) => {
  const [downloading, setDownloading] = useState<{ pdf: boolean; docx: boolean }>({
    pdf: false,
    docx: false,
  });

  const handleDownload = async (format: 'pdf' | 'docx') => {
    try {
      setDownloading((prev) => ({ ...prev, [format]: true }));
      const blob = await downloadResume(threadId, format);
      
      // 创建下载链接
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `优化后的简历.${format === 'pdf' ? 'pdf' : 'docx'}`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(url);
      
      message.success('下载成功！');
    } catch (error: any) {
      console.error('下载失败:', error);
      message.error(error.response?.data?.message || '下载失败，请稍后重试');
    } finally {
      setDownloading((prev) => ({ ...prev, [format]: false }));
    }
  };

  // 提取关键词（简单实现，实际可以从后端获取）
  const extractKeywords = (text: string): string[] => {
    const keywords: string[] = [];
    // 匹配加粗文本、数字+%、技术栈等
    const patterns = [
      /(\d+%)/g,
      /(\d+ms)/g,
      /(Redis|MySQL|Spring|Docker|Kubernetes|React|Vue|Python|Java|Go)/gi,
      /(优化|提升|降低|主导|构建|驱动)/g,
    ];
    
    patterns.forEach((pattern) => {
      const matches = text.match(pattern);
      if (matches) {
        keywords.push(...matches);
      }
    });
    
    return Array.from(new Set(keywords));
  };

  const highlightText = (text: string): string => {
    const keywords = extractKeywords(text);
    let highlighted = text;
    
    keywords.forEach((keyword) => {
      const regex = new RegExp(`(${keyword.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')})`, 'gi');
      highlighted = highlighted.replace(regex, '<mark class="highlight">$1</mark>');
    });
    
    return highlighted;
  };

  const averageScore = Math.round(
    (radarData.matching +
      radarData.tech_stack +
      radarData.impact +
      radarData.structure +
      radarData.professionalism) /
      5
  );

  // 检查是否验证失败（但即使验证失败，也要展示生成的简历内容）
  const isValidationFailed = editSummary && (
    editSummary.includes('内容验证失败') || 
    editSummary.includes('验证失败') ||
    editSummary.includes('可疑数据')
  );

  // 是否有优化内容（即使验证失败，只要optimizedContent存在就显示）
  const hasOptimizedContent = optimizedContent && optimizedContent !== originalContent;

  return (
    <div className="result-stage">
      <div className="result-header">
        <h2>优化完成！</h2>
        <div className="score-badge">
          最终评分: <strong>{averageScore}</strong> 分
        </div>
      </div>

      {editSummary && (
        <Card className="summary-card" title="优化摘要">
          <p>{editSummary}</p>
        </Card>
      )}

      <div className="comparison-container">
        <Card className="comparison-card" title="原始简历">
          <div className="content-box original">
            <pre>{originalContent}</pre>
          </div>
        </Card>

        {hasOptimizedContent && (
          <Card 
            className="comparison-card" 
            title={
              <span>
                优化后的简历
                {isValidationFailed && (
                  <span style={{ color: '#ff4d4f', marginLeft: 8, fontSize: 12 }}>
                    ⚠️ 验证失败，请核实可疑数据
                  </span>
                )}
              </span>
            }
          >
            <div className="content-box optimized">
              <ReactMarkdown
                remarkPlugins={[remarkGfm]}
                components={{
                  h1: ({node, ...props}) => <h1 className="markdown-h1" {...props} />,
                  h2: ({node, ...props}) => <h2 className="markdown-h2" {...props} />,
                  h3: ({node, ...props}) => <h3 className="markdown-h3" {...props} />,
                  h4: ({node, ...props}) => <h4 className="markdown-h4" {...props} />,
                  p: ({node, ...props}) => <p className="markdown-p" {...props} />,
                  ul: ({node, ...props}) => <ul className="markdown-ul" {...props} />,
                  ol: ({node, ...props}) => <ol className="markdown-ol" {...props} />,
                  li: ({node, ...props}) => <li className="markdown-li" {...props} />,
                  strong: ({node, ...props}) => <strong className="markdown-strong" {...props} />,
                  em: ({node, ...props}) => <em className="markdown-em" {...props} />,
                  code: ({node, inline, ...props}: any) => 
                    inline ? (
                      <code className="markdown-code-inline" {...props} />
                    ) : (
                      <code className="markdown-code-block" {...props} />
                    ),
                }}
              >
                {optimizedContent}
              </ReactMarkdown>
            </div>
          </Card>
        )}
      </div>

      {hasOptimizedContent && (
        <div className="download-bar">
          <Button
            type="primary"
            size="large"
            icon={<FilePdfOutlined />}
            onClick={() => handleDownload('pdf')}
            loading={downloading.pdf}
            disabled={isValidationFailed}
            title={isValidationFailed ? '验证失败，请先核实可疑数据' : ''}
          >
            下载 PDF
          </Button>
          <Button
            size="large"
            icon={<FileWordOutlined />}
            onClick={() => handleDownload('docx')}
            loading={downloading.docx}
            disabled={isValidationFailed}
            title={isValidationFailed ? '验证失败，请先核实可疑数据' : ''}
          >
            下载 Word
          </Button>
        </div>
      )}
    </div>
  );
};

export default ResultStage;
