import React from 'react';
import { Card, Button, Result, Typography } from 'antd';
import { 
  FileExcelOutlined, 
  LockOutlined, 
  WarningOutlined, 
  FileUnknownOutlined, 
  CloseCircleOutlined,
  ReloadOutlined 
} from '@ant-design/icons';
import type { ErrorInfo } from '../../types';
import './index.css';

const { Text, Paragraph } = Typography;

interface ErrorStageProps {
  errorInfo: ErrorInfo;
  onReset: () => void;
}

// 根据错误类型显示不同图标和颜色
const getErrorConfig = (type: string) => {
  switch (type) {
    case 'SCANNED_PDF':
      return {
        icon: <FileExcelOutlined style={{ color: '#faad14' }} />,
        title: '无法解析扫描件PDF',
        status: 'warning' as const,
      };
    case 'FILE_PASSWORD_PROTECTED':
      return {
        icon: <LockOutlined style={{ color: '#faad14' }} />,
        title: 'PDF文件受密码保护',
        status: 'warning' as const,
      };
    case 'EMPTY_FILE':
    case 'FILE_CORRUPTED':
      return {
        icon: <WarningOutlined style={{ color: '#ff4d4f' }} />,
        title: '文件损坏或内容为空',
        status: 'error' as const,
      };
    case 'UNSUPPORTED_FORMAT':
      return {
        icon: <FileUnknownOutlined style={{ color: '#ff4d4f' }} />,
        title: '不支持的文件格式',
        status: 'error' as const,
      };
    default:
      return {
        icon: <CloseCircleOutlined style={{ color: '#ff4d4f' }} />,
        title: '处理失败',
        status: 'error' as const,
      };
  }
};

const ErrorStage: React.FC<ErrorStageProps> = ({ errorInfo, onReset }) => {
  const config = getErrorConfig(errorInfo.type);

  return (
    <div className="error-stage">
      <Card className="error-card">
        <Result
          icon={config.icon}
          title={config.title}
          status={config.status}
          subTitle={
            <div className="error-content">
              <div className="error-detail-section">
                <Text strong>错误详情：</Text>
                <Paragraph type="secondary">{errorInfo.detail}</Paragraph>
              </div>
              
              <div className="error-solution-section">
                <Text strong style={{ color: '#52c41a' }}>解决方案：</Text>
                <Paragraph style={{ color: '#52c41a' }}>{errorInfo.solution}</Paragraph>
              </div>
            </div>
          }
          extra={[
            <Button
              type="primary"
              size="large"
              icon={<ReloadOutlined />}
              onClick={onReset}
              key="reset"
            >
              重新上传简历
            </Button>,
          ]}
        />
      </Card>
    </div>
  );
};

export default ErrorStage;
