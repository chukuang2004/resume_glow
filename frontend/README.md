# Resume Glow - 前端应用

AI 简历智能优化系统的前端应用，基于 React + TypeScript + Vite 构建。

## 功能特性

- 📤 **简历上传**：支持 PDF、DOCX、TXT 格式，拖拽上传，最大 5MB
- 📊 **智能诊断**：五维雷达图可视化评分（岗位匹配度、技术栈、影响力、结构、职业化）
- 👤 **用户画像**：AI 分析简历后展示画像，用户可确认或修正
- 💬 **AI 采访**：引导式对话挖掘经历亮点
- ✨ **结果对比**：Before & After 对比视图，Markdown 渲染
- 📥 **一键导出**：支持 PDF / Word 格式下载
- ⚠️ **错误处理**：解析失败时展示结构化错误信息与解决方案

## 技术栈

- **框架**: React 18 + TypeScript
- **构建工具**: Vite 5
- **UI 库**: Ant Design 5
- **图表**: ECharts
- **Markdown**: react-markdown + remark-gfm
- **HTTP 客户端**: Axios

## 快速开始

### 安装依赖

```bash
npm install
```

### 开发模式

```bash
npm run dev
```

应用将在 http://localhost:3000 启动

### 构建生产版本

```bash
npm run build
```

### 预览生产构建

```bash
npm run preview
```

## 环境配置

### API 代理

开发模式下，`/api` 请求会代理到后端。请在 `vite.config.ts` 中配置 `server.proxy`：

```ts
proxy: {
  '/api': {
    target: 'http://localhost:8000',  // 与后端 PORT 一致
    changeOrigin: true,
  },
},
```

**注意**：确保 `target` 端口与后端 `PORT` 一致（默认 8000）。

## 项目结构

```
src/
├── components/              # 组件
│   ├── UploadStage/         # 上传阶段（简历 + JD）
│   ├── DiagnosticStage/     # 诊断阶段（雷达图 + 采访）
│   │   ├── RadarChart.tsx   # 五维雷达图
│   │   └── InterviewBox.tsx  # 采访输入框
│   ├── ProfileConfirmationStage/  # 用户画像确认
│   ├── ResultStage/         # 结果阶段（对比 + 下载）
│   └── ErrorStage/          # 错误展示
├── services/
│   └── api.ts               # API 封装
├── types/
│   └── index.ts             # TypeScript 类型
├── utils/                   # 工具函数
├── App.tsx                  # 主应用
└── main.tsx                 # 入口
```

## API 接口

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/v1/resume/optimize` | POST | 上传简历和 JD |
| `/api/v1/resume/status/{thread_id}` | GET | 查询任务状态（轮询） |
| `/api/v1/resume/answer` | POST | 提交补充回答 |
| `/api/v1/resume/confirm-profile` | POST | 确认用户画像 |
| `/api/v1/resume/download/{thread_id}` | GET | 下载简历（format=pdf\|docx） |

## 应用阶段

| 阶段 | 说明 |
|------|------|
| UPLOAD | 上传简历与 JD |
| ANALYZING | 诊断中，轮询状态 |
| PROFILE_CONFIRMING | 等待用户确认画像 |
| INTERVIEWING | 展示追问，等待用户回答 |
| COMPLETED | 展示优化结果，提供下载 |
| ERROR | 展示错误信息 |

## 参考文档

- UI 设计: `doc/UI.md`
- API 规格: `doc/api.md`
- 通信协议: `doc/Communication_Protocol.md`
