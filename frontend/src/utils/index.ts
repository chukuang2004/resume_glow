// 打字机效果工具函数
export const typewriterEffect = (
  text: string,
  callback: (char: string) => void,
  speed: number = 50
): Promise<void> => {
  return new Promise((resolve) => {
    let index = 0;
    const timer = setInterval(() => {
      if (index < text.length) {
        callback(text[index]);
        index++;
      } else {
        clearInterval(timer);
        resolve();
      }
    }, speed);
  });
};

// 格式化文件大小
export const formatFileSize = (bytes: number): string => {
  if (bytes === 0) return '0 Bytes';
  const k = 1024;
  const sizes = ['Bytes', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i];
};

// 验证文件类型
export const isValidFileType = (file: File): boolean => {
  const validTypes = ['application/pdf', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document', 'text/plain'];
  return validTypes.includes(file.type) || file.name.endsWith('.pdf') || file.name.endsWith('.docx') || file.name.endsWith('.txt');
};

// 高亮关键词（用于结果展示）
export const highlightKeywords = (text: string, keywords: string[]): string => {
  let highlighted = text;
  keywords.forEach((keyword) => {
    const regex = new RegExp(`(${keyword})`, 'gi');
    highlighted = highlighted.replace(regex, '<mark>$1</mark>');
  });
  return highlighted;
};

// 解析JD URL（判断是否为招聘网站链接）
export const parseJDUrl = async (url: string): Promise<string> => {
  // 这里应该调用后端API来解析URL并提取JD内容
  // 暂时返回空字符串，实际实现需要后端支持
  const supportedDomains = ['boss', 'liepin', 'zhipin', '51job', 'lagou'];
  const isSupported = supportedDomains.some(domain => url.includes(domain));
  
  if (!isSupported) {
    throw new Error('不支持的招聘网站，请手动粘贴JD内容');
  }
  
  // TODO: 调用后端API解析URL
  return '';
};
