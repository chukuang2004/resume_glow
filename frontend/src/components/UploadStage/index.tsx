import React, { useState } from 'react';
import { Upload, Button, Input, Card, message, Spin, Tag, Space } from 'antd';
import { InboxOutlined, FileTextOutlined, LinkOutlined, FileSearchOutlined, SafetyOutlined } from '@ant-design/icons';
import type { UploadFile } from 'antd';
import { isValidFileType, formatFileSize } from '../../utils';
import './index.css';

const { TextArea } = Input;
const { Dragger } = Upload;

interface UploadStageProps {
  onStart: (file: File, jdContent: string) => void;
  loading?: boolean;
}

// 示例JD内容
const EXAMPLE_JD = `职位：高级后端开发工程师

任职要求：
1. 本科及以上学历，计算机相关专业，5年以上后端开发经验
2. 精通 Java/Python/Go 至少一种语言，熟悉 Spring Boot、Django 等框架
3. 熟悉 MySQL、Redis、消息队列（RabbitMQ/Kafka）等中间件
4. 有分布式系统、微服务架构设计和开发经验
5. 熟悉 Docker、Kubernetes 等容器化技术
6. 具备良好的代码规范和团队协作能力

工作内容：
1. 负责核心业务系统的架构设计与开发
2. 优化系统性能，提升系统稳定性和可扩展性
3. 参与技术方案评审，推动技术改进
4. 指导初级开发人员，进行代码审查`;

const UploadStage: React.FC<UploadStageProps> = ({ onStart, loading = false }) => {
  const [file, setFile] = useState<File | null>(null);
  const [jdContent, setJdContent] = useState<string>('');
  const [fileList, setFileList] = useState<UploadFile[]>([]);
  const [resumePreview, setResumePreview] = useState<{ name?: string; position?: string; experience?: string } | null>(null);
  const [parsingUrl, setParsingUrl] = useState<boolean>(false);

  const handleFileChange = (info: any) => {
    const { file: uploadFile } = info;
    
    if (uploadFile.status === 'removed') {
      setFile(null);
      setFileList([]);
      setResumePreview(null);
      return;
    }

    // Ant Design Upload 组件在 beforeUpload 返回 false 时，文件对象可能在以下位置：
    // 1. uploadFile.originFileObj (原始文件对象)
    // 2. uploadFile 本身（如果它是 File 实例）
    // 3. info.fileList[0].originFileObj
    let selectedFile: File | null = null;

    if (uploadFile.originFileObj instanceof File) {
      selectedFile = uploadFile.originFileObj;
    } else if (uploadFile instanceof File) {
      selectedFile = uploadFile;
    } else if (info.fileList && info.fileList.length > 0) {
      const firstFile = info.fileList[0];
      if (firstFile.originFileObj instanceof File) {
        selectedFile = firstFile.originFileObj;
      } else if (firstFile instanceof File) {
        selectedFile = firstFile;
      }
    }

    if (!selectedFile) {
      message.error('文件读取失败，请重新选择文件');
      return;
    }

    if (!isValidFileType(selectedFile)) {
      message.error('仅支持 PDF、DOCX 或 TXT 格式的文件');
      return;
    }

    if (selectedFile.size > 5 * 1024 * 1024) {
      message.error('文件大小不能超过 5MB');
      return;
    }

    setFile(selectedFile);
    setFileList([uploadFile]);
    
    // 模拟简历预览（实际应该从后端获取解析结果）
    // 这里先显示文件名，后续可以调用API获取解析后的信息
    setResumePreview({
      name: selectedFile.name.replace(/\.[^/.]+$/, ''),
      position: '待解析',
      experience: '待解析'
    });
  };

  const handlePasteUrl = async () => {
    try {
      const url = await navigator.clipboard.readText();
      if (url && (url.includes('boss') || url.includes('liepin') || url.includes('zhipin') || url.includes('51job'))) {
        setParsingUrl(true);
        // 这里应该调用后端API解析URL
        // 暂时模拟
        setTimeout(() => {
          message.info('URL解析功能需要后端支持，请手动粘贴JD内容');
          setParsingUrl(false);
        }, 1000);
      } else {
        message.warning('请先复制一个有效的招聘网站链接（Boss直聘/猎聘/智联等）');
      }
    } catch (error) {
      message.warning('无法读取剪贴板，请手动粘贴JD内容');
    }
  };

  const handleLoadExample = () => {
    setJdContent(EXAMPLE_JD);
    message.success('已加载示例JD，您可以在此基础上修改');
  };

  const handleStart = () => {
    if (!file) {
      message.warning('请先上传简历文件');
      return;
    }

    if (!jdContent.trim()) {
      message.warning('请输入目标岗位描述');
      return;
    }

    onStart(file, jdContent);
  };

  // 判断按钮状态和提示信息
  const getButtonState = () => {
    const hasFile = !!file;
    const hasJD = !!jdContent.trim();
    
    if (hasFile && hasJD) {
      return { disabled: false, hint: null, className: 'ready' };
    } else if (!hasFile && !hasJD) {
      return { disabled: true, hint: '请上传简历并输入JD', className: 'disabled' };
    } else if (!hasFile) {
      return { disabled: true, hint: '还差一步：请上传简历', className: 'disabled' };
    } else {
      return { disabled: true, hint: '还差一步：请输入目标岗位描述', className: 'disabled' };
    }
  };

  const buttonState = getButtonState();

  return (
    <div className="upload-stage">
      <div className="upload-container">
        <Card className="upload-card" title={
          <div className="card-title">
            <span>简历上传区</span>
            <Tag icon={<SafetyOutlined />} color="success" className="privacy-tag">
              数据加密保护
            </Tag>
          </div>
        }>
          <Dragger
            fileList={fileList}
            onChange={handleFileChange}
            beforeUpload={() => false}
            accept=".pdf,.docx,.txt"
            maxCount={1}
          >
            <p className="ant-upload-drag-icon">
              <InboxOutlined />
            </p>
            <p className="ant-upload-text">点击或拖拽文件到此区域上传</p>
            <p className="ant-upload-hint">
              支持 PDF、DOCX、TXT 格式，最大 5MB
            </p>
            <p className="privacy-hint">
              🔒 您的数据受加密保护，仅用于 AI 诊断
            </p>
            {file && (
              <div className="file-info">
                <FileTextOutlined /> {file.name} ({formatFileSize(file.size)})
              </div>
            )}
          </Dragger>
          
          {/* 简历预览卡片 */}
          {resumePreview && (
            <div className="resume-preview">
              <div className="preview-header">
                <FileSearchOutlined /> 简历预览
              </div>
              <div className="preview-content">
                <div className="preview-item">
                  <span className="preview-label">文件名：</span>
                  <span className="preview-value">{resumePreview.name}</span>
                </div>
                <div className="preview-item">
                  <span className="preview-label">状态：</span>
                  <Tag color="processing">已解析，准备诊断</Tag>
                </div>
              </div>
            </div>
          )}
        </Card>

        <Card className="jd-card" title="目标岗位描述 (JD)">
          <div className="jd-actions">
            <Space>
              <Button
                size="small"
                icon={<LinkOutlined />}
                onClick={handlePasteUrl}
                loading={parsingUrl}
              >
                一键粘贴URL
              </Button>
              <Button
                size="small"
                type="dashed"
                onClick={handleLoadExample}
              >
                加载示例JD
              </Button>
            </Space>
          </div>
          <TextArea
            value={jdContent}
            onChange={(e) => setJdContent(e.target.value)}
            placeholder="请输入目标岗位的职位描述，包括任职要求、技能要求、工作内容等...&#10;&#10;或者粘贴招聘网站链接（Boss直聘/猎聘/智联等）"
            rows={12}
            showCount
            maxLength={2000}
          />
        </Card>
      </div>

      {/* 三步走示意图 */}
      <div className="process-steps">
        <div className="step-item">
          <div className="step-number">1</div>
          <div className="step-content">
            <div className="step-title">上传资料</div>
            <div className="step-desc">简历 + 目标岗位</div>
          </div>
        </div>
        <div className="step-arrow">→</div>
        <div className="step-item">
          <div className="step-number">2</div>
          <div className="step-content">
            <div className="step-title">智能追问</div>
            <div className="step-desc">AI挖掘亮点</div>
          </div>
        </div>
        <div className="step-arrow">→</div>
        <div className="step-item">
          <div className="step-number">3</div>
          <div className="step-content">
            <div className="step-title">生成简历</div>
            <div className="step-desc">高匹配度输出</div>
          </div>
        </div>
      </div>

      <div className="action-bar">
        {buttonState.hint && (
          <div className="button-hint">{buttonState.hint}</div>
        )}
        <Button
          type="primary"
          size="large"
          onClick={(e) => {
            e.preventDefault();
            e.stopPropagation();
            handleStart();
          }}
          disabled={buttonState.disabled || loading}
          loading={loading}
          className={`start-button ${buttonState.className}`}
        >
          {loading ? 'AI 专家正在阅读您的简历...' : '开始智能诊断'}
        </Button>
      </div>
    </div>
  );
};

export default UploadStage;
