import React, { useState, useEffect } from 'react';
import { Card, Select, Button, message, Spin, Tag, Typography } from 'antd';
import { CheckOutlined } from '@ant-design/icons';
import { getStatus, confirmProfile } from '../../services/api';
import type { UserProfile } from '../../types';
import './index.css';

const { Title, Text, Paragraph } = Typography;
const { Option } = Select;

interface ProfileConfirmationStageProps {
  threadId: string;
  onComplete: () => void;
}

const ProfileConfirmationStage: React.FC<ProfileConfirmationStageProps> = ({
  threadId,
  onComplete,
}) => {
  const [userProfile, setUserProfile] = useState<UserProfile | null>(null);
  const [confirmedProfile, setConfirmedProfile] = useState<Partial<UserProfile>>({});
  const [loading, setLoading] = useState<boolean>(true);
  const [submitting, setSubmitting] = useState<boolean>(false);

  // 获取用户画像
  useEffect(() => {
    const fetchProfile = async () => {
      try {
        setLoading(true);
        const response = await getStatus(threadId);
        
        if (response.code === 200 && response.data?.user_profile) {
          setUserProfile(response.data.user_profile);
          // 初始化确认的画像（默认使用AI分析的）
          setConfirmedProfile(response.data.user_profile);
        }
      } catch (error: any) {
        console.error('获取用户画像失败:', error);
        message.error(error.response?.data?.message || '获取用户画像失败，请稍后重试');
      } finally {
        setLoading(false);
      }
    };

    fetchProfile();
  }, [threadId]);

  const handleConfirm = async () => {
    if (!userProfile) return;

    try {
      setSubmitting(true);
      const profileToSubmit: UserProfile = {
        experience_level: confirmedProfile.experience_level || userProfile.experience_level,
        resume_quality: confirmedProfile.resume_quality || userProfile.resume_quality,
        data_richness: confirmedProfile.data_richness || userProfile.data_richness,
        project_experience: confirmedProfile.project_experience || userProfile.project_experience,
        reasoning: userProfile.reasoning,
      };

      const response = await confirmProfile(threadId, profileToSubmit);
      
      if (response.code === 200) {
        message.success('画像确认成功，正在继续处理...');
        onComplete();
      }
    } catch (error: any) {
      console.error('确认画像失败:', error);
      message.error(error.response?.data?.message || '确认失败，请稍后重试');
    } finally {
      setSubmitting(false);
    }
  };

  const getDimensionLabel = (dimension: string, value: string) => {
    const labels: Record<string, Record<string, string>> = {
      experience_level: {
        fresh_graduate: '应届生',
        junior: '初级（1-3年）',
        mid: '中级（3-5年）',
        senior: '高级（5年以上）',
      },
      resume_quality: {
        well_structured: '结构清晰，重点突出',
        chronological: '流水账式，缺少重点',
        fragmented: '内容零散，逻辑不清',
      },
      data_richness: {
        rich: '有丰富的量化数据',
        moderate: '有部分量化数据',
        poor: '几乎没有量化数据',
      },
      project_experience: {
        rich: '有丰富的项目经验（3个以上）',
        moderate: '有部分项目经验（1-3个）',
        poor: '几乎没有项目经验',
      },
    };
    return labels[dimension]?.[value] || value;
  };

  if (loading) {
    return (
      <div className="profile-confirmation-stage">
        <div className="loading-container">
          <Spin size="large" />
          <p>正在加载用户画像...</p>
        </div>
      </div>
    );
  }

  if (!userProfile) {
    return (
      <div className="profile-confirmation-stage">
        <Card>
          <Text type="danger">无法获取用户画像信息</Text>
        </Card>
      </div>
    );
  }

  return (
    <div className="profile-confirmation-stage">
      <Card className="profile-card">
        <Title level={4} style={{ marginBottom: 8 }}>AI 已分析您的简历</Title>
        <Paragraph style={{ marginBottom: 16, fontSize: 13 }}>
          请确认或修正以下信息，这将影响后续的提问策略。
        </Paragraph>
        <div className="highlight-notice">
          <Text strong style={{ color: '#1890ff', fontSize: 13 }}>
            💡 重要提示：
          </Text>
          <Text style={{ color: '#1890ff', fontSize: 13, marginLeft: 4 }}>
            如果简历上没有体现，但实际有积累，请修正
          </Text>
        </div>

        <div className="profile-dimensions">
          {/* 经验水平 */}
          <div className="dimension-card">
            <div className="dimension-header">
              <Title level={4}>经验水平</Title>
              <Tag color="blue">AI分析</Tag>
            </div>
            <Paragraph type="secondary">
              {userProfile.reasoning?.experience_level || '无分析理由'}
            </Paragraph>
            <Select
              value={confirmedProfile.experience_level || userProfile.experience_level}
              onChange={(value) =>
                setConfirmedProfile({ ...confirmedProfile, experience_level: value })
              }
              style={{ width: '100%', marginTop: 6 }}
              size="small"
            >
              <Option value="fresh_graduate">应届生</Option>
              <Option value="junior">初级（1-3年）</Option>
              <Option value="mid">中级（3-5年）</Option>
              <Option value="senior">高级（5年以上）</Option>
            </Select>
          </div>

          {/* 简历质量 */}
          <div className="dimension-card">
            <div className="dimension-header">
              <Title level={4}>简历质量</Title>
              <Tag color="blue">AI分析</Tag>
            </div>
            <Paragraph type="secondary">
              {userProfile.reasoning?.resume_quality || '无分析理由'}
            </Paragraph>
            <Select
              value={confirmedProfile.resume_quality || userProfile.resume_quality}
              onChange={(value) =>
                setConfirmedProfile({ ...confirmedProfile, resume_quality: value })
              }
              style={{ width: '100%', marginTop: 6 }}
              size="small"
            >
              <Option value="well_structured">结构清晰，重点突出</Option>
              <Option value="chronological">流水账式，缺少重点</Option>
              <Option value="fragmented">内容零散，逻辑不清</Option>
            </Select>
          </div>

          {/* 数据积累 */}
          <div className="dimension-card">
            <div className="dimension-header">
              <Title level={4}>数据积累</Title>
              <Tag color="blue">AI分析</Tag>
            </div>
            <Paragraph type="secondary">
              {userProfile.reasoning?.data_richness || '无分析理由'}
            </Paragraph>
            <Select
              value={confirmedProfile.data_richness || userProfile.data_richness}
              onChange={(value) =>
                setConfirmedProfile({ ...confirmedProfile, data_richness: value })
              }
              style={{ width: '100%', marginTop: 6 }}
              size="small"
            >
              <Option value="rich">有丰富的量化数据</Option>
              <Option value="moderate">有部分量化数据</Option>
              <Option value="poor">几乎没有量化数据</Option>
            </Select>
          </div>

          {/* 项目经验 */}
          <div className="dimension-card">
            <div className="dimension-header">
              <Title level={4}>项目经验</Title>
              <Tag color="blue">AI分析</Tag>
            </div>
            <Paragraph type="secondary">
              {userProfile.reasoning?.project_experience || '无分析理由'}
            </Paragraph>
            <Select
              value={confirmedProfile.project_experience || userProfile.project_experience}
              onChange={(value) =>
                setConfirmedProfile({ ...confirmedProfile, project_experience: value })
              }
              style={{ width: '100%', marginTop: 6 }}
              size="small"
            >
              <Option value="rich">有丰富的项目经验（3个以上）</Option>
              <Option value="moderate">有部分项目经验（1-3个）</Option>
              <Option value="poor">几乎没有项目经验</Option>
            </Select>
          </div>
        </div>

        <div className="confirm-button-container">
          <Button
            type="primary"
            size="middle"
            icon={<CheckOutlined />}
            onClick={handleConfirm}
            loading={submitting}
            block
          >
            确认并继续
          </Button>
        </div>
      </Card>
    </div>
  );
};

export default ProfileConfirmationStage;
