# 智能批改平台优化计划

## Context

### Original Request
基于项目分析结果，制定完整的优化计划，包括Gemini代理访问、上传页面修复和流程优化

### Interview Summary
**Key Discussions**:
- 项目是智能批改平台，使用Flask + Gemini API + SQLite技术栈
- 已发现三个核心问题：
  1. Gemini需要代理访问（主应用无负载均衡，示例应用有负载均衡但配置冲突）
  2. 上传页面点击无响应（可能访问了静态UI文件或JavaScript执行时机问题）
  3. 流程不完整：缺少进度条显示、标准答案文件上传、优化的人工复审界面、打印报告功能
- 从examples目录找到了代理配置示例（硬编码代理地址）
- 从essay_grading_service.py找到了API密钥负载均衡实现（轮询算法）

**Research Findings**:
1. **项目结构**: Flask应用 + 独立的作文批改示例系统
2. **Gemini服务问题**: 
   - 主应用gemini_service.py只使用第一个API密钥
   - 示例应用essay_grading_service.py有负载均衡但全局配置冲突
   - 代理配置不一致（示例硬编码，主应用依赖环境变量）
3. **上传页面问题**:
   - UI目录中的code.html是静态设计稿，无JavaScript功能
   - templates/index.html有完整功能但可能存在DOM加载时机问题
4. **流程缺失**:
   - 进度条静态显示65%，无实时更新
   - 标准答案只支持文本输入，不支持文件上传
   - 人工复审界面缺少筛选、搜索、批量操作
   - 报告导出只有window.print()，无专业格式

---

## Work Objectives

### Core Objective
修复智能批改平台的三个核心问题，提升系统稳定性、用户体验和功能完整性

### Concrete Deliverables
1. 修复Gemini代理访问问题，支持负载均衡和代理配置
2. 修复上传页面点击无响应问题
3. 实现完整的批改流程：实时进度条、标准答案文件上传、优化的人工复审界面、专业报告导出

### Definition of Done
- [ ] 所有TODO任务完成并通过验收标准验证
- [ ] 系统能够稳定处理试卷批改全流程
- [ ] 用户界面响应正常，无点击无响应问题
- [ ] Gemini API访问支持代理和负载均衡

### Must Have
1. Gemini代理访问支持（HTTP代理 + API密钥负载均衡）
2. 上传页面功能正常（点击响应 + 文件上传）
3. 实时进度条显示
4. 标准答案文件上传支持（PDF/图片）
5. 人工复审界面优化（筛选、搜索、批量操作）
6. 专业报告导出（PDF格式）

### Must NOT Have (Guardrails)
- 不引入复杂的前端框架（保持纯JavaScript + Tailwind CSS）
- 不改变现有数据库结构（除非必要）
- 不降低系统性能
- 不破坏现有功能

### Technical Decisions (Confirmed)
1. **代理配置方式**: 环境变量（灵活性高，便于容器化部署）
2. **进度条实现**: 轮询方式（3秒轮询频率，简单可靠）
3. **标准答案格式**: PDF优先支持，图片格式后续添加
4. **报告导出**: PDF必须支持，Excel建议支持（用于数据分析）

---

## Verification Strategy

### Test Decision
- **Infrastructure exists**: NO（需要设置测试环境）
- **User wants tests**: Manual verification（详细手动验证步骤）
- **Framework**: 无测试框架，使用详细的手动验证

### Manual QA Only
**CRITICAL**: 由于没有自动化测试，手动验证必须详尽。

**By Deliverable Type**:

| Type | Verification Tool | Procedure |
|------|------------------|-----------|
| **前端/UI** | Playwright浏览器自动化 | 导航、交互、截图验证 |
| **API/后端** | curl / httpie | 发送请求，验证响应 |
| **文件上传** | 浏览器 + 后端日志 | 上传文件，验证保存和处理 |
| **Gemini API** | Python REPL + 日志 | 调用API，验证响应和错误处理 |

**Evidence Required**:
- 命令运行实际输出
- 浏览器截图用于视觉更改
- 响应体用于API更改
- 终端输出用于CLI更改

---

## Task Flow

```
Phase 1: 基础设施修复 (1-3)
    ↓
Phase 2: 核心功能修复 (4-6)
    ↓
Phase 3: 流程优化增强 (7-10)
```

## Parallelization

| Group | Tasks | Reason |
|-------|-------|--------|
| A | 1, 2 | 独立的Gemini服务改进 |
| B | 4, 5 | 前端修复可以并行 |
| C | 7, 8, 9 | 流程优化功能相对独立 |

| Task | Depends On | Reason |
|------|------------|--------|
| 3 | 1, 2 | 需要先完成Gemini服务改进 |
| 6 | 4, 5 | 需要先修复前端基础问题 |
| 10 | 7, 8, 9 | 报告生成依赖其他流程优化 |

---

## TODOs

### Phase 1: 基础设施修复

- [ ] 1. 修复Gemini API密钥负载均衡

  **What to do**:
  - 修改 `smart_grading_app/services/gemini_service.py`
  - 实现类似 `essay_grading_service.py` 的负载均衡逻辑
  - 修复全局配置冲突问题（使用客户端实例而非全局配置）
  - 添加API密钥轮询算法

  **Must NOT do**:
  - 不改变现有的API调用接口
  - 不降低现有功能的性能

  **Parallelizable**: YES (与任务2并行)

  **References**:
  - `examples/自动批改作文/services/essay_grading_service.py:57-64` - API密钥负载均衡实现（轮询算法）
  - `smart_grading_app/services/gemini_service.py:10-14` - 当前固定使用第一个API密钥的问题
  - `smart_grading_app/config.py:12-17` - API密钥配置列表

  **Acceptance Criteria**:
  - [ ] 修改后的gemini_service.py支持多个API密钥轮询使用
  - [ ] 使用curl测试API调用：`curl -X POST http://localhost:5000/api/test-gemini` → 返回成功响应
  - [ ] 查看日志确认不同API密钥被轮询使用
  - [ ] 截图：Gemini服务日志显示负载均衡工作

- [ ] 2. 统一代理配置管理

  **What to do**:
  - 创建 `smart_grading_app/utils/network.py` 工具模块
  - 实现统一的代理配置函数，支持环境变量和配置文件
  - 修改所有Gemini服务调用使用统一的网络配置
  - 添加连接超时和重试机制

  **Must NOT do**:
  - 不硬编码代理地址
  - 不破坏现有的网络请求

  **Parallelizable**: YES (与任务1并行)

  **References**:
  - `examples/自动批改作文/main.py:15-20` - 硬编码代理配置示例
  - `smart_grading_app/config.py` - 配置管理参考
  - 官方文档：`https://requests.readthedocs.io/en/latest/user/advanced/#proxies` - 代理配置最佳实践

  **Acceptance Criteria**:
  - [ ] 创建 `utils/network.py` 文件，包含代理配置函数
  - [ ] 修改gemini_service.py使用新的网络配置
  - [ ] 使用Python REPL验证代理配置：`python -c "from utils.network import setup_proxy; setup_proxy('http://127.0.0.1:8080')"`
  - [ ] 测试Gemini API调用通过代理工作
  - [ ] 截图：网络工具模块代码结构

- [ ] 3. 增强错误处理和重试机制

  **What to do**:
  - 在 `utils/network.py` 中添加重试装饰器
  - 实现指数退避重试策略
  - 添加详细的错误分类和日志记录
  - 修改Gemini服务使用新的错误处理

  **Must NOT do**:
  - 不引入复杂的第三方依赖
  - 不改变现有的错误处理接口

  **Parallelizable**: NO (依赖任务1和2)

  **References**:
  - `examples/自动批改作文/services/essay_grading_service.py:74-135` - 带重试的批改函数实现
  - `examples/自动批改作文/config/settings.py:36-37` - 重试配置参数
  - 官方文档：`https://docs.python.org/3/library/logging.html` - Python日志记录

  **Acceptance Criteria**:
  - [ ] 实现重试装饰器，支持最大重试次数和指数退避
  - [ ] 添加详细的错误分类（网络错误、API错误、解析错误等）
  - [ ] 测试网络故障场景：断开网络后重试机制生效
  - [ ] 查看错误日志确认错误分类正确
  - [ ] 截图：重试机制在错误情况下的工作日志

### Phase 2: 核心功能修复

- [ ] 4. 修复上传页面点击无响应问题

  **What to do**:
  - 修改 `smart_grading_app/templates/index.html`
  - 添加DOM加载检查：`document.addEventListener('DOMContentLoaded', ...)`
  - 添加元素存在性检查：`if (dropZone) { ... }`
  - 改进错误处理和用户反馈

  **Must NOT do**:
  - 不改变页面布局和样式
  - 不引入新的JavaScript框架

  **Parallelizable**: YES (与任务5并行)

  **References**:
  - `smart_grading_app/templates/index.html:91-145` - 当前JavaScript上传逻辑
  - `smart_grading_app/templates/index.html:69-72` - 文件选择和按钮点击事件
  - `smart_grading_app/templates/index.html:128-144` - 拖放事件处理
  - MDN文档：`https://developer.mozilla.org/en-US/docs/Web/API/Document/DOMContentLoaded_event` - DOMContentLoaded事件

  **Acceptance Criteria**:
  - [ ] 使用Playwright浏览器自动化：
    - 导航到：`http://localhost:5000/`
    - 操作：点击"选择文件"按钮
    - 验证：文件选择对话框打开
    - 操作：选择测试文件（test.pdf）
    - 验证：上传成功，页面跳转到标准答案页面
  - [ ] 测试拖放功能：拖拽文件到上传区域
  - [ ] 测试错误情况：选择无效文件类型
  - [ ] 截图：上传页面正常工作状态

- [ ] 5. 验证后端上传API功能

  **What to do**:
  - 检查 `smart_grading_app/app.py` 中的 `/upload` 路由
  - 验证文件保存路径和权限
  - 测试数据库记录创建
  - 确保API响应格式正确

  **Must NOT do**:
  - 不改变现有的数据库结构
  - 不降低上传性能

  **Parallelizable**: YES (与任务4并行)

  **References**:
  - `smart_grading_app/app.py:24-44` - 上传API实现
  - `smart_grading_app/config.py:28-29` - 上传文件夹配置
  - `smart_grading_app/services/database_service.py` - 数据库服务

  **Acceptance Criteria**:
  - [ ] 使用curl测试上传API：`curl -X POST -F "file=@test.pdf" http://localhost:5000/upload`
  - [ ] 验证响应：返回JSON包含 `exam_id` 和 `redirect_url`
  - [ ] 验证文件保存：检查 `static/uploads/` 目录存在上传的文件
  - [ ] 验证数据库记录：检查SQLite数据库中的exams表有新记录
  - [ ] 截图：API响应和文件保存位置

- [ ] 6. 修复前端JavaScript执行时机问题

  **What to do**:
  - 分析当前JavaScript代码执行时机
  - 确保所有事件绑定在DOM加载完成后执行
  - 添加页面加载状态指示
  - 优化JavaScript代码结构

  **Must NOT do**:
  - 不将JavaScript移到外部文件（保持内联）
  - 不改变现有的功能逻辑

  **Parallelizable**: NO (依赖任务4和5)

  **References**:
  - `smart_grading_app/templates/index.html:91-145` - 当前JavaScript代码位置
  - 浏览器开发者工具Console标签页 - 检查JavaScript错误
  - MDN文档：`https://developer.mozilla.org/en-US/docs/Web/API/EventTarget/addEventListener` - 事件监听器最佳实践

  **Acceptance Criteria**:
  - [ ] 打开浏览器开发者工具，Console标签页无JavaScript错误
  - [ ] 测试页面加载：刷新页面，所有事件绑定正常工作
  - [ ] 测试异步加载：模拟慢速网络，确保JavaScript在DOM加载后执行
  - [ ] 验证事件监听器：使用浏览器开发者工具检查元素的事件监听器
  - [ ] 截图：浏览器Console无错误，事件监听器正确绑定

### Phase 3: 流程优化增强

- [ ] 7. 实现实时进度条显示

  **What to do**:
  - 修改 `smart_grading_app/app.py` 中的 `grading_status` 端点
  - 实现基于实际处理步骤的进度计算
  - 修改 `templates/grading.html` 实现进度实时更新
  - 添加详细的状态步骤显示

  **Must NOT do**:
  - 不引入WebSocket等复杂实时通信框架（使用3秒轮询）
  - 不改变现有的批改流程

  **Parallelizable**: YES (与任务8和9并行)

  **References**:
  - `smart_grading_app/app.py` - 查找grading_status相关代码
  - `smart_grading_app/templates/grading.html` - 当前进度条实现
  - `smart_grading_app/services/gemini_service.py` - 批改步骤了解
  - MDN文档：`https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API` - Fetch API轮询实现

  **Acceptance Criteria**:
  - [ ] 修改后端：`/api/grading_status/<exam_id>` 返回实际进度（0-100%）和当前步骤
  - [ ] 修改前端：`grading.html` 每3秒轮询进度并更新进度条和状态文本
  - [ ] 测试完整流程：上传文件 → 开始批改 → 观察进度条从0%到100%实时更新
  - [ ] 验证进度计算：每个处理步骤（分割25%、批改50%、审核75%、完成100%）对应特定进度值
  - [ ] 截图：进度条从0%到100%的实时更新过程，显示3秒轮询间隔

- [ ] 8. 添加标准答案文件上传功能（PDF优先）

  **What to do**:
  - 修改 `templates/rubric.html` 添加文件上传控件
  - 在 `gemini_service.py` 中添加 `parse_pdf_answer_sheet` 方法
  - 支持PDF格式的标准答案解析（使用PyPDF2或pdfplumber）
  - 修改数据库存储标准答案文件路径
  - 保留现有的文本输入方式作为备选

  **Must NOT do**:
  - 不支持Word文档格式（简化实现）
  - 不改变现有的文本标准答案输入方式

  **Parallelizable**: YES (与任务7和9并行)

  **References**:
  - `smart_grading_app/templates/rubric.html` - 当前标准答案输入界面
  - `smart_grading_app/services/gemini_service.py` - 添加新的解析方法
  - `smart_grading_app/services/database_service.py` - 修改数据库存储
  - PyPDF2文档：`https://pypdf2.readthedocs.io/en/latest/` - PDF解析库

  **Acceptance Criteria**:
  - [ ] 前端：`rubric.html` 同时支持文本输入和PDF文件上传
  - [ ] 后端：新增 `/api/upload_answer_sheet` 端点处理PDF文件上传
  - [ ] 解析功能：`parse_pdf_answer_sheet` 方法能解析PDF中的标准答案文本
  - [ ] 测试PDF上传：上传PDF标准答案文件，系统正确解析并显示文本内容
  - [ ] 截图：标准答案PDF文件上传界面和解析结果

- [ ] 9. 优化人工复审界面

  **What to do**:
  - 修改 `templates/review.html` 添加筛选功能
  - 实现按置信度、分数范围筛选
  - 添加搜索功能（按题目编号、内容）
  - 实现批量操作（批量确认、批量跳过）

  **Must NOT do**:
  - 不改变现有的单个题目复审逻辑
  - 不引入复杂的前端状态管理

  **Parallelizable**: YES (与任务7和8并行)

  **References**:
  - `smart_grading_app/templates/review.html` - 当前复审界面
  - `smart_grading_app/services/database_service.py` - 数据库查询接口
  - `smart_grading_app/app.py` - 复审相关API端点
  - MDN文档：`https://developer.mozilla.org/en-US/docs/Web/API/Document/querySelectorAll` - DOM筛选实现

  **Acceptance Criteria**:
  - [ ] 筛选功能：按置信度（<0.8, 0.8-0.9, >0.9）筛选题目
  - [ ] 搜索功能：按题目编号或内容关键词搜索
  - [ ] 批量操作：选择多个题目，批量确认或跳过
  - [ ] 测试筛选：使用低置信度题目测试筛选功能
  - [ ] 截图：优化后的复审界面，显示筛选和搜索控件

- [ ] 10. 实现专业报告导出功能（PDF必须，Excel建议）

  **What to do**:
  - 实现PDF报告生成服务（使用ReportLab或WeasyPrint）
  - 添加Excel导出功能（使用pandas，建议支持）
  - 设计专业的报告模板
  - 修改 `templates/report.html` 添加导出选项
  - 优先保证PDF导出质量，Excel作为可选功能

  **Must NOT do**:
  - 不依赖昂贵的第三方服务
  - 不改变现有的HTML报告显示

  **Parallelizable**: NO (依赖任务7、8、9)

  **References**:
  - `smart_grading_app/templates/report.html` - 当前报告页面
  - `smart_grading_app/services/gemini_service.py:180-206` - 报告生成逻辑
  - ReportLab文档：`https://docs.reportlab.com/` - PDF生成
  - WeasyPrint文档：`https://doc.courtbouillon.org/weasyprint/stable/` - HTML转PDF
  - pandas文档：`https://pandas.pydata.org/docs/` - Excel导出

  **Acceptance Criteria**:
  - [ ] PDF导出必须：点击"导出PDF"生成格式良好的PDF报告
  - [ ] Excel导出建议：点击"导出Excel"生成包含详细数据的Excel文件（如时间允许）
  - [ ] 报告模板：设计专业的报告模板，包含学校Logo、学生信息、分数统计等
  - [ ] 测试PDF导出：生成PDF报告，验证格式和内容正确
  - [ ] 截图：PDF报告预览和导出界面

---

## Commit Strategy

| After Task | Message | Files | Verification |
|------------|---------|-------|--------------|
| 1 | `feat(gemini): add API key load balancing` | `services/gemini_service.py` | `curl测试API调用` |
| 2 | `feat(network): add unified proxy configuration` | `utils/network.py`, `services/gemini_service.py` | `Python REPL验证代理` |
| 3 | `feat(error): enhance error handling and retry` | `utils/network.py`, `services/gemini_service.py` | `测试网络故障场景` |
| 4 | `fix(upload): fix click non-response issue` | `templates/index.html` | `Playwright浏览器测试` |
| 5 | `test(upload): verify backend API functionality` | `app.py`, `config.py` | `curl测试上传API` |
| 6 | `fix(js): fix JavaScript execution timing` | `templates/index.html` | `浏览器Console检查` |
| 7 | `feat(progress): implement real-time progress bar` | `app.py`, `templates/grading.html` | `测试进度实时更新` |
| 8 | `feat(answer): add answer sheet file upload` | `templates/rubric.html`, `services/gemini_service.py` | `测试文件上传解析` |
| 9 | `feat(review): optimize manual review interface` | `templates/review.html` | `测试筛选搜索功能` |
| 10 | `feat(report): add professional report export` | `templates/report.html`, `新增PDF服务` | `测试PDF/Excel导出` |

---

## Success Criteria

### Verification Commands
```bash
# 测试Gemini API负载均衡
curl -X POST http://localhost:5000/api/test-gemini

# 测试文件上传
curl -X POST -F "file=@test.pdf" http://localhost:5000/upload

# 测试进度查询
curl http://localhost:5000/api/grading_status/1

# 测试报告导出
curl -o report.pdf http://localhost:5000/api/report/1/export/pdf
```

### Final Checklist
- [ ] 所有"Must Have"功能实现
- [ ] 所有"Must NOT Have"约束遵守
- [ ] Gemini代理访问支持负载均衡和代理配置
- [ ] 上传页面点击响应正常
- [ ] 实时进度条显示准确
- [ ] 标准答案文件上传支持PDF/图片
- [ ] 人工复审界面支持筛选、搜索、批量操作
- [ ] 专业报告导出支持PDF/Excel格式
- [ ] 系统性能未降低
- [ ] 现有功能未破坏