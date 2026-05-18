# 智能批改平台优化计划

## Context

### Original Request
基于项目分析结果，制定完整的智能批改平台优化计划，解决三个核心问题：
1. Gemini代理访问问题
2. 上传页面点击无响应问题  
3. 完整批改流程优化

### Interview Summary
**Key Discussions**:
- 项目技术栈：Flask + Gemini API + SQLite + 前端HTML/CSS/JS
- 已发现三个核心问题及其根本原因
- 技术决策：统一使用utils/network.py管理代理配置
- 测试策略：添加完整测试套件（pytest + unittest）
- 部署环境：本地开发环境（macOS/Linux兼容）
- 性能要求：标准性能要求（单用户，响应时间<5秒）
- 数据安全：标准安全性（基本数据保护）

**Research Findings**:
1. **代理配置冲突**：示例应用硬编码代理地址`http://127.0.0.1:18118`，主应用使用统一网络工具
2. **上传页面问题**：UI文件夹中的HTML文件不完整，主页面功能基本正常但需要优化
3. **流程完整性**：核心流程已实现，但缺少批量处理、用户管理、班级管理等高级功能
4. **代码质量**：存在LSP错误，需要修复导入问题和类型检查问题

### 自我审查发现的差距
**CRITICAL GAPS**:
1. 需要验证代理服务`127.0.0.1:18118`是否正在运行
2. 需要确认Gemini API密钥的有效性和配额状态
3. 需要修复现有的LSP导入错误

**MINOR GAPS**:
1. 文件上传缺少大小限制验证
2. 错误处理不够完善（仅使用alert）
3. 缺少上传进度显示

**AMBIGUOUS GAPS**:
1. 示例应用的处理方式：修复还是移除？
2. UI文件夹中的不完整文件：删除还是保留为设计参考？

---

## Work Objectives

### Core Objective
通过系统化优化解决智能批改平台的三个核心问题，提升系统稳定性、用户体验和功能完整性，确保在本地开发环境中可靠运行。

### Concrete Deliverables
1. 统一的代理配置管理系统
2. 修复的上传页面，支持更好的用户体验
3. 完善的批改流程，包含进度显示和错误处理
4. 完整的测试套件，覆盖核心功能
5. 修复的代码质量问题（LSP错误）

### Definition of Done
- [ ] 所有三个核心问题得到解决
- [ ] 测试套件通过率100%
- [ ] 代码LSP错误清零
- [ ] 在本地环境中验证所有功能正常工作

### Must Have
1. 统一的代理配置，消除硬编码冲突
2. 可靠的文件上传功能
3. 完整的批改流程（上传→分割→批改→复审→报告）
4. 基本的错误处理和日志记录
5. 完整的测试覆盖

### Must NOT Have (Guardrails)
1. 不要引入新的技术栈（保持Flask + SQLite）
2. 不要开发用户管理系统（超出本次优化范围）
3. 不要实现批量处理功能（保持单文件处理）
4. 不要添加复杂的部署配置（保持本地开发环境）
5. 不要修改数据库结构（保持向后兼容）

---

## Verification Strategy

### Test Decision
- **Infrastructure exists**: NO（需要新建）
- **User wants tests**: YES（完整测试套件）
- **Framework**: pytest + unittest
- **Target coverage**: ≥80%核心代码

### Test Setup Task
- [ ] 0. Setup Test Infrastructure
  - Install: `pip install pytest pytest-cov`
  - Config: Create `pytest.ini` and `requirements-test.txt`
  - Verify: `pytest --version` → shows version info
  - Example: Create `tests/test_basic.py`
  - Verify: `pytest tests/` → 1 test passes

### TDD Workflow
每个TODO遵循RED-GREEN-REFACTOR：
1. **RED**: 先写失败的测试
2. **GREEN**: 实现最小代码使测试通过
3. **REFACTOR**: 重构代码，保持测试通过

---

## Task Flow

```
Task 1 → Task 2 → Task 3 → Task 4
    ↘ Task 5 (parallel with 3,4)
```

## Parallelization

| Group | Tasks | Reason |
|-------|-------|--------|
| A | 1, 2 | 代理配置和网络相关 |
| B | 3, 4 | 前端优化相关 |
| C | 5, 6 | 测试和代码质量 |

| Task | Depends On | Reason |
|------|------------|--------|
| 2 | 1 | 需要先修复代理配置 |
| 4 | 3 | 需要先修复上传页面 |
| 6 | 5 | 需要先设置测试基础设施 |

---

## TODOs

### Phase 1: 基础设施和代理配置修复

- [ ] 1. 修复代理配置冲突

  **What to do**:
  - 检查代理服务状态：`curl -x http://127.0.0.1:18118 http://www.google.com`
  - 移除示例应用中的硬编码代理：`examples/自动批改作文/main.py:16`
  - 统一使用`utils/network.py`的`setup_proxy()`函数
  - 更新环境变量配置：在`.env`中添加`HTTP_PROXY=http://127.0.0.1:18118`
  - 验证Gemini API密钥有效性

  **Must NOT do**:
  - 不要修改主应用的网络工具逻辑
  - 不要删除示例应用（用户决定保留但不修复）

  **Parallelizable**: NO（基础依赖）

  **References**:
  - `smart_grading_app/utils/network.py:31-76` - `setup_proxy()`函数实现
  - `examples/自动批改作文/main.py:16` - 硬编码代理地址
  - `smart_grading_app/services/gemini_service.py:15-20` - 网络配置初始化

  **Acceptance Criteria**:
  - [ ] 测试文件：`tests/test_proxy_config.py`
  - [ ] 测试覆盖：代理配置、环境变量读取、网络设置
  - [ ] `pytest tests/test_proxy_config.py` → PASS (≥3 tests, 0 failures)

  **Manual Execution Verification**:
  - [ ] 使用interactive_bash测试代理连接：
    ```
    $ python3 -c "from smart_grading_app.utils.network import setup_proxy; setup_proxy('http://127.0.0.1:18118'); print('Proxy configured')"
    Expected: Proxy configured
    ```
  - [ ] 验证环境变量：
    ```
    $ python3 -c "import os; print('HTTP_PROXY:', os.environ.get('HTTP_PROXY'))"
    Expected: HTTP_PROXY: http://127.0.0.1:18118
    ```

  **Evidence Required**:
  - [ ] 命令输出截图保存到`.sisyphus/evidence/proxy-test.png`
  - [ ] 测试运行结果日志

  **Commit**: YES
  - Message: `fix(proxy): unify proxy configuration and remove hardcoded settings`
  - Files: `examples/自动批改作文/main.py`, `.env`, `smart_grading_app/utils/network.py`
  - Pre-commit: `pytest tests/test_proxy_config.py`

- [ ] 2. 修复LSP导入错误和代码质量问题

  **What to do**:
  - 修复`google.generativeai`导入问题：检查pip包安装
  - 修复`PIL`导入问题：确保Pillow包已安装
  - 修复`dotenv`导入问题：确保python-dotenv包已安装
  - 修复`flask`导入问题：确保Flask包已安装
  - 修复类型检查问题：添加类型注解或修复None处理

  **Must NOT do**:
  - 不要修改业务逻辑，只修复导入和类型问题
  - 不要删除任何现有功能

  **Parallelizable**: YES（与1并行）

  **References**:
  - `smart_grading_app/services/gemini_service.py:1-8` - 导入错误位置
  - `smart_grading_app/app.py:1-10` - Flask导入错误
  - `smart_grading_app/config.py:1-5` - dotenv导入错误

  **Acceptance Criteria**:
  - [ ] 测试文件：`tests/test_imports.py`
  - [ ] 测试覆盖：所有关键模块的导入测试
  - [ ] `pytest tests/test_imports.py` → PASS (≥5 tests, 0 failures)

  **Manual Execution Verification**:
  - [ ] 验证所有导入：
    ```
    $ python3 -c "import google.generativeai; import flask; import dotenv; from PIL import Image; print('All imports successful')"
    Expected: All imports successful
    ```
  - [ ] 检查LSP错误：
    ```
    $ python3 -m py_compile smart_grading_app/*.py smart_grading_app/**/*.py
    Expected: No syntax errors
    ```

  **Evidence Required**:
  - [ ] 导入测试输出截图
  - [ ] LSP错误修复前后对比

  **Commit**: YES
  - Message: `fix(imports): resolve LSP import errors and type checking issues`
  - Files: `requirements.txt`, `smart_grading_app/**/*.py`
  - Pre-commit: `python3 -m py_compile smart_grading_app/*.py smart_grading_app/**/*.py`

### Phase 2: 前端和用户体验优化

- [ ] 3. 修复上传页面点击无响应问题

  **What to do**:
  - 检查`index.html`中的JavaScript执行时机
  - 修复事件绑定问题：确保`DOMContentLoaded`后绑定
  - 添加上传进度显示：使用XMLHttpRequest的progress事件
  - 增强错误处理：替换alert为更友好的提示
  - 添加文件验证：类型、大小、空文件检查
  - 注意：UI文件夹中的不完整文件保留作为设计参考（用户决定）

  **Must NOT do**:
  - 不要重写整个前端，只修复现有问题
  - 不要引入新的前端框架

  **Parallelizable**: NO（依赖Phase 1完成）

  **References**:
  - `smart_grading_app/templates/index.html:92-150` - 上传JavaScript逻辑
  - `UI/upload_exam_papers/code.html` - 不完整的UI文件
  - `smart_grading_app/app.py:24-44` - 上传路由处理

  **Acceptance Criteria**:
  - [ ] 测试文件：`tests/test_upload_frontend.py`
  - [ ] 测试覆盖：文件选择、FormData创建、fetch调用、错误处理
  - [ ] `pytest tests/test_upload_frontend.py` → PASS (≥4 tests, 0 failures)

  **Manual Execution Verification**:
  - [ ] 使用playwright浏览器自动化测试：
    - 启动应用：`python3 smart_grading_app/app.py`
    - 导航到：`http://localhost:5000/`
    - 操作：选择测试文件`test_data/sample.pdf`
    - 验证：上传按钮响应，进度显示正常
    - 截图：保存到`.sisyphus/evidence/upload-test.png`

  **Evidence Required**:
  - [ ] 浏览器测试截图
  - [ ] 控制台无JavaScript错误
  - [ ] 上传成功响应日志

  **Commit**: YES
  - Message: `fix(upload): resolve click non-response and improve user experience`
  - Files: `smart_grading_app/templates/index.html`
  - Pre-commit: `python3 test_upload.py`

- [ ] 4. 完善批改流程和用户界面

  **What to do**:
  - 优化进度条显示：添加时间预估和详细状态
  - 增强标准答案上传：支持多种格式和批量输入
  - 优化人工复审界面：改进布局和操作流程
  - 完善打印报告功能：添加导出选项和格式设置
  - 添加批改结果缓存：避免重复处理相同内容

  **Must NOT do**:
  - 不要添加新的批改算法
  - 不要修改数据库结构

  **Parallelizable**: YES（与3并行）

  **References**:
  - `smart_grading_app/templates/grading.html` - 进度页面
  - `smart_grading_app/templates/rubric.html` - 标准答案页面
  - `smart_grading_app/templates/review.html` - 复审页面
  - `smart_grading_app/templates/report.html` - 报告页面

  **Acceptance Criteria**:
  - [ ] 测试文件：`tests/test_grading_flow.py`
  - [ ] 测试覆盖：完整流程测试，包括各页面跳转
  - [ ] `pytest tests/test_grading_flow.py` → PASS (≥6 tests, 0 failures)

  **Manual Execution Verification**:
  - [ ] 完整流程测试：
    - 上传文件 → 输入标准答案 → 查看进度 → 人工复审 → 生成报告
    - 每个步骤截图保存
    - 验证数据一致性：前端显示与后端数据匹配

  **Evidence Required**:
  - [ ] 完整流程截图序列
  - [ ] 数据库状态验证日志
  - [ ] 各页面功能验证记录

  **Commit**: YES
  - Message: `feat(ui): enhance grading flow with better progress tracking and user interface`
  - Files: `smart_grading_app/templates/*.html`, `smart_grading_app/app.py`（相关路由）
  - Pre-commit: `pytest tests/test_grading_flow.py`

### Phase 3: 测试和质量保证

- [ ] 5. 设置完整的测试基础设施

  **What to do**:
  - 创建测试目录结构：`tests/unit/`, `tests/integration/`, `tests/e2e/`
  - 配置pytest：创建`pytest.ini`, `conftest.py`
  - 设置测试依赖：创建`requirements-test.txt`
  - 添加测试工具：测试数据库、模拟API、测试客户端
  - 配置代码覆盖率：`pytest-cov`配置
  - 添加CI配置：GitHub Actions工作流

  **Must NOT do**:
  - 不要修改生产代码逻辑
  - 不要添加过于复杂的测试框架

  **Parallelizable**: NO（依赖Phase 1,2完成）

  **References**:
  - `test_upload.py` - 现有测试示例
  - `test_progress.html` - 前端测试示例
  - 最佳实践：pytest官方文档

  **Acceptance Criteria**:
  - [ ] 测试文件：`tests/test_infrastructure.py`
  - [ ] 测试覆盖：测试框架配置验证
  - [ ] `pytest --collect-only` → 显示所有测试用例
  - [ ] `pytest --cov=smart_grading_app` → 显示覆盖率报告

  **Manual Execution Verification**:
  - [ ] 验证测试配置：
    ```
    $ pytest --version
    Expected: pytest X.Y.Z
    $ pytest tests/ --co -q
    Expected: Lists all test files
    $ python3 -m pytest --cov=smart_grading_app --cov-report=term-missing
    Expected: Shows coverage report
    ```

  **Evidence Required**:
  - [ ] 测试配置验证输出
  - [ ] 覆盖率报告截图
  - [ ] 测试运行成功日志

  **Commit**: YES
  - Message: `test(infra): setup complete testing infrastructure with pytest and coverage`
  - Files: `pytest.ini`, `conftest.py`, `requirements-test.txt`, `tests/`, `.github/workflows/`
  - Pre-commit: `pytest tests/ --co -q`

- [ ] 6. 实现完整的测试套件

  **What to do**:
  - 单元测试：测试单个函数和类（≥30个测试）
  - 集成测试：测试模块间交互（≥15个测试）
  - E2E测试：测试完整用户流程（≥5个测试）
  - API测试：测试所有REST端点（≥10个测试）
  - 前端测试：测试JavaScript功能（≥5个测试）
  - 性能测试：测试响应时间和资源使用
  - 达到≥80%代码覆盖率目标

  **Must NOT do**:
  - 不要测试第三方库的功能
  - 不要添加过于脆弱的测试

  **Parallelizable**: NO（依赖5完成）

  **References**:
  - `smart_grading_app/app.py` - 所有API端点
  - `smart_grading_app/services/` - 核心业务逻辑
  - `smart_grading_app/templates/` - 前端功能

  **Acceptance Criteria**:
  - [ ] 测试文件：`tests/test_coverage.py`
  - [ ] 测试覆盖：覆盖率验证测试
  - [ ] `pytest --cov=smart_grading_app --cov-report=html` → 生成HTML报告
  - [ ] 覆盖率：≥80%核心代码，≥90%关键路径

  **Manual Execution Verification**:
  - [ ] 运行完整测试套件：
    ```
    $ python3 -m pytest tests/ -v
    Expected: All tests pass
    $ python3 -m pytest --cov=smart_grading_app --cov-report=term-missing --cov-fail-under=80
    Expected: Coverage ≥80%
    ```

  **Evidence Required**:
  - [ ] 测试运行结果汇总
  - [ ] 覆盖率报告HTML文件
  - [ ] 测试失败详情（如有）

  **Commit**: YES
  - Message: `test(suite): implement comprehensive test suite with 80%+ coverage`
  - Files: `tests/**/*.py`
  - Pre-commit: `pytest --cov=smart_grading_app --cov-fail-under=80`

### Phase 4: 最终验证和文档

- [ ] 7. 系统集成测试和最终验证

  **What to do**:
  - 运行完整的端到端测试流程
  - 验证所有三个核心问题已解决
  - 性能测试：响应时间<5秒要求
  - 稳定性测试：长时间运行和错误恢复
  - 兼容性测试：macOS和Linux环境
  - 生成测试报告和验证文档

  **Must NOT do**:
  - 不要修改已通过测试的功能
  - 不要添加新的需求

  **Parallelizable**: NO（依赖所有前面任务）

  **References**:
  - 所有前面任务的验收标准
  - 用户原始需求文档
  - 测试结果和证据

  **Acceptance Criteria**:
  - [ ] 验证文件：`VALIDATION_REPORT.md`
  - [ ] 包含：问题解决验证、性能测试结果、兼容性验证
  - [ ] 所有验收标准通过率100%

  **Manual Execution Verification**:
  - [ ] 完整系统验证：
    - 启动应用：`python3 smart_grading_app/app.py`
    - 执行完整用户流程3次
    - 监控性能：响应时间、内存使用、错误率
    - 验证代理配置：Gemini API访问成功
    - 验证上传功能：文件上传和处理正常

  **Evidence Required**:
  - [ ] 验证报告文档
  - [ ] 性能测试结果图表
  - [ ] 系统运行截图集

  **Commit**: YES
  - Message: `docs(validation): add comprehensive system validation report`
  - Files: `VALIDATION_REPORT.md`, `performance_results/`
  - Pre-commit: `python3 smart_grading_app/app.py & sleep 5 && curl http://localhost:5000/`

- [ ] 8. 更新文档和部署指南

  **What to do**:
  - 更新README.md：添加优化说明和新的功能
  - 创建部署指南：本地开发环境设置步骤
  - 添加API文档：所有端点的详细说明
  - 创建用户指南：如何使用优化后的功能
  - 添加故障排除指南：常见问题解决方案
  - 更新代码注释：关键函数的文档字符串

  **Must NOT do**:
  - 不要删除现有的有用文档
  - 不要添加过于技术化的内容

  **Parallelizable**: YES（与7并行）

  **References**:
  - 现有README.md
  - 代码中的文档字符串
  - 测试和验证结果

  **Acceptance Criteria**:
  - [ ] 文档文件：`README.md`, `DEPLOYMENT.md`, `API_DOCS.md`
  - [ ] 文档完整性：所有新功能都有说明
  - [ ] 文档可读性：非技术人员也能理解

  **Manual Execution Verification**:
  - [ ] 文档验证：
    - 按照部署指南设置新环境
    - 按照用户指南执行完整流程
    - 验证API文档的准确性
    - 检查所有链接和引用

  **Evidence Required**:
  - [ ] 文档截图
  - [ ] 新环境设置验证日志
  - [ ] 用户指南测试记录

  **Commit**: YES
  - Message: `docs(update): comprehensive documentation for optimized platform`
  - Files: `README.md`, `DEPLOYMENT.md`, `API_DOCS.md`, `USER_GUIDE.md`
  - Pre-commit: `markdownlint *.md`

---

## Commit Strategy

| After Task | Message | Files | Verification |
|------------|---------|-------|--------------|
| 1 | `fix(proxy): unify proxy configuration` | examples/, .env, network.py | `pytest tests/test_proxy_config.py` |
| 2 | `fix(imports): resolve LSP import errors` | requirements.txt, **/*.py | `python3 -m py_compile **/*.py` |
| 3 | `fix(upload): resolve click non-response` | templates/index.html, UI/ | `python3 test_upload.py` |
| 4 | `feat(ui): enhance grading flow` | templates/*.html, app.py | `pytest tests/test_grading_flow.py` |
| 5 | `test(infra): setup testing infrastructure` | pytest.ini, tests/, .github/ | `pytest tests/ --co -q` |
| 6 | `test(suite): implement comprehensive test suite` | tests/**/*.py | `pytest --cov --cov-fail-under=80` |
| 7 | `docs(validation): add validation report` | VALIDATION_REPORT.md | `curl http://localhost:5000/` |
| 8 | `docs(update): comprehensive documentation` | *.md files | `markdownlint *.md` |

---

## Success Criteria

### Verification Commands
```bash
# 1. 测试套件通过
pytest tests/ -v

# 2. 代码覆盖率达标
pytest --cov=smart_grading_app --cov-report=term-missing --cov-fail-under=80

# 3. 无LSP错误
python3 -m py_compile smart_grading_app/*.py smart_grading_app/**/*.py

# 4. 应用启动正常
python3 smart_grading_app/app.py &
sleep 5
curl http://localhost:5000/ | grep "智阅平台"

# 5. 完整流程测试
python3 tests/e2e/test_full_workflow.py
```

### Final Checklist
- [ ] 所有三个核心问题验证通过
  - [ ] Gemini代理访问正常
  - [ ] 上传页面点击响应正常
  - [ ] 完整批改流程运行正常
- [ ] 测试覆盖率≥80%
- [ ] 代码质量：无LSP错误，类型检查通过
- [ ] 文档完整：README、部署指南、API文档
- [ ] 性能要求：响应时间<5秒（本地环境）
- [ ] 兼容性：macOS和Linux环境验证

### 时间估算
- **Phase 1 (代理和代码质量)**: 2-3天
- **Phase 2 (前端优化)**: 3-4天
- **Phase 3 (测试基础设施)**: 2-3天
- **Phase 4 (验证和文档)**: 1-2天
- **总计**: 8-12个工作日

### 风险缓解
1. **代理配置复杂**: 提供详细的配置指南和故障排除
2. **测试覆盖率目标高**: 优先测试核心功能，逐步增加覆盖
3. **前端兼容性问题**: 使用标准JavaScript，避免浏览器特定功能
4. **时间压力**: 按优先级分阶段实施，确保核心问题先解决