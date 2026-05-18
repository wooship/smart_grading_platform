# 智能批改平台

基于 AI 的智能作业/试卷批改系统，基于 Flask 构建。

## 概述

智能批改平台利用 AI 技术实现完整的试卷批改流程自动化——从上传扫描件、自动分割题目、提取标准答案，到智能批改学生作答并生成详细 PDF 报告。教师可通过直观的 Web 界面审查和调整 AI 给出的分数。

## 功能特性

- **智能图片分割** - AI 自动识别并分割试卷中的每一道题目区域
- **AI 智能批改** - AI 自动评估学生答案，提供评分和详细的文字反馈
- **标准答案提取** - 自动从上传的标准答案文档（PDF/图片/文本）中提取参考答案和分值
- **多格式支持** - 支持 PDF、JPG、PNG 文件上传
- **实时进度** - 实时显示从上传到出报告的完整批改进度
- **人工审核介入** - 增强版审核界面，支持批量操作、筛选和手动修正分数
- **PDF 报告导出** - 生成专业的 PDF 格式成绩报告，含每道题详细结果
- **API 密钥负载均衡** - 支持多个 API 密钥轮换，提升吞吐量和可靠性
- **代理支持** - 内置网络代理配置与自动重试机制，适配各种网络环境

## 技术栈

- **后端**: Flask (Python)
- **AI 引擎**: AI 视觉与语言模型（通过 `google-genai` SDK）
- **存储**: 内存存储 + JSON 文件持久化
- **PDF**: ReportLab, PyMuPDF, pdfplumber, pypdf
- **前端**: HTML, Tailwind CSS, Vanilla JavaScript

## 快速开始

### 1. 环境设置

```bash
# 创建虚拟环境
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# .venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt
```

### 2. 配置环境变量

在项目根目录创建 `.env` 文件：

```env
# AI API 密钥（必需，用于真实 AI 批改）
GOOGLE_API_KEY=your_api_key_here

# 可选：多个 API 密钥实现负载均衡
GOOGLE_API_KEY_1=your_second_key
GOOGLE_API_KEY_2=your_third_key

# Flask 密钥
SECRET_KEY=your_secret_key_here

# 代理配置（可选）
HTTP_PROXY=http://127.0.0.1:7890
HTTPS_PROXY=http://127.0.0.1:7890
NO_PROXY=localhost,127.0.0.1
```

### 3. 启动应用

```bash
python app.py
```

应用运行在 `http://localhost:5001`

## 项目结构

```
smart_grading_platform/
├── app.py                    # Flask 主应用（路由、后台批改逻辑）
├── config.py                 # 配置文件（API 密钥、模型参数）
├── requirements.txt          # Python 依赖
├── .env                      # 环境变量
│
├── services/
│   ├── gemini_service.py     # AI 模型集成（分割、批改、答案提取）
│   └── pdf_service.py        # PDF 报告生成
│
├── utils/
│   ├── network.py            # 网络工具（代理、重试、超时）
│   └── README.md             # 网络模块文档
│
├── templates/                # HTML 模板
│   ├── index.html            # 试卷上传页面
│   ├── rubric.html           # 标准答案上传页面
│   ├── grading.html          # 批改进度页面
│   ├── review_enhanced.html  # 增强版审核界面
│   └── report.html           # 报告页面
│
├── static/
│   └── uploads/              # 上传文件及生成的结果
│
└── examples/
    └── 自动批改作文/           # 作文批改示例
```

## 使用流程

1. **上传试卷** — 上传试卷照片或 PDF
2. **自动分割** — AI 自动识别页面布局，将每道题裁剪为独立图片
3. **上传标准答案** — 上传标准答案文档（PDF/图片/文本）
4. **答案提取** — AI 自动提取每道题的参考答案及满分值
5. **AI 批改** — AI 依据标准答案逐题评分，返回分数、评语和置信度
6. **人工审核** — 审查 AI 评分结果，修正分数，批量确认
7. **导出报告** — 下载格式化 PDF 报告，包含每道题详细结果

## 配置说明

### 环境变量

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `GOOGLE_API_KEY` | 主 AI API 密钥 | 必需 |
| `GOOGLE_API_KEY_1` | 次级 API 密钥（负载均衡） | 可选 |
| `GOOGLE_API_KEY_2` | 第三 API 密钥（负载均衡） | 可选 |
| `SECRET_KEY` | Flask 会话密钥 | `default_secret_key_for_dev` |
| `HTTP_PROXY` / `HTTPS_PROXY` | 网络代理 | 可选 |

### AI 模型参数（config.py）

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `GEMINI_MODEL_NAME` | AI 模型标识 | `gemini-3-flash-preview` |
| `GEMINI_TEMPERATURE` | 模型温度 | `0.01` |
| `GEMINI_MAX_TOKENS` | 最大输出 token | `8192` |

## 模拟模式

未配置有效 API 密钥时，系统自动使用模拟模式，返回预设的测试评分结果，便于完整测试 UI 流程而无需消耗 API 配额。

## 架构特点

- **后台处理**：图片分割和批改在后台线程中执行，保持 UI 响应流畅
- **JSON 持久化**：所有批改结果保存为 JSON 文件，作为数据最终来源
- **重试机制**：所有 AI API 调用均包含可配置的重试装饰器
- **负载均衡**：多个 API 密钥自动轮换，提升并发处理能力
- **置信度评分**：每道题附带置信度分数，低置信度结果自动标记待人工审核

## 许可证

MIT
