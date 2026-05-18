# 网络工具模块 (network.py)

统一的代理配置管理模块，提供代理设置、连接超时和重试机制管理。

## 功能特性

- ✅ 统一的代理配置管理
- ✅ 支持环境变量配置（便于容器化部署）
- ✅ 自动从环境变量读取代理设置
- ✅ 提供requests库兼容的代理配置格式
- ✅ 内置重试装饰器（@with_retry）
- ✅ 连接超时配置管理
- ✅ 网络状态监控
- ✅ 参考examples/自动批改作文/main.py中的代理配置示例

## 快速开始

### 基本使用

```python
from utils.network import setup_proxy, get_proxy_config

# 设置代理
setup_proxy("http://127.0.0.1:18118", "localhost,127.0.0.1")

# 获取配置
config = get_proxy_config()
print(f"HTTP代理: {config['http_proxy']}")
print(f"超时时间: {config['timeout']}秒")
```

### 环境变量配置

```bash
# 设置环境变量
export HTTP_PROXY="http://127.0.0.1:18118"
export NO_PROXY="localhost,127.0.0.1,*.internal"
```

```python
# 代码中自动读取环境变量
from utils.network import setup_proxy

# 不传参数，自动从环境变量读取
setup_proxy()
```

### 与requests库集成

```python
import requests
from utils.network import get_requests_proxy_config

# 获取requests兼容的代理配置
proxy_config = get_requests_proxy_config()

# 使用代理发送请求
response = requests.get(
    "https://api.example.com/data",
    proxies=proxy_config,
    timeout=30
)
```

### 使用重试装饰器

```python
from utils.network import with_retry

@with_retry(max_retries=3, delay=2)
def call_external_api():
    """调用可能失败的外部API"""
    # ... API调用代码 ...
    return result
```

## API参考

### 主要函数

#### `setup_proxy(proxy_url=None, no_proxy=None)`
设置系统代理配置。

**参数:**
- `proxy_url`: 代理服务器URL（如：`http://127.0.0.1:18118`），如果为None则从环境变量读取
- `no_proxy`: 不需要代理的主机列表（逗号分隔），如果为None则从环境变量读取或使用默认值

#### `get_proxy_config()`
获取当前代理配置。

**返回:**
```python
{
    "http_proxy": "http://proxy_url:port",  # 或 None
    "https_proxy": "https://proxy_url:port",  # 或 None
    "no_proxy": "localhost,127.0.0.1",
    "timeout": 30,  # 超时时间（秒）
    "retry_count": 3,  # 重试次数
    "retry_delay": 2  # 重试延迟（秒）
}
```

#### `get_requests_proxy_config()`
获取requests库兼容的代理配置。

**返回:**
```python
{
    "http": "http://proxy_url:port",
    "https": "https://proxy_url:port"
}
# 或 None（如果没有代理配置）
```

#### `with_retry(max_retries=None, delay=None)`
重试装饰器。

**参数:**
- `max_retries`: 最大重试次数，如果为None则使用配置值
- `delay`: 重试延迟（秒），如果为None则使用配置值

#### `configure_network_settings(timeout=None, retry_count=None, retry_delay=None)`
配置网络设置。

**参数:**
- `timeout`: 超时时间（秒）
- `retry_count`: 重试次数
- `retry_delay`: 重试延迟（秒）

#### `clear_proxy_settings()`
清除所有代理设置。

#### `is_proxy_enabled()`
检查代理是否启用。

**返回:** `True` 如果代理已启用，否则 `False`

#### `get_network_status()`
获取网络状态信息。

### 环境变量

| 变量名 | 描述 | 默认值 |
|--------|------|--------|
| `HTTP_PROXY` | HTTP代理URL | - |
| `HTTPS_PROXY` | HTTPS代理URL | - |
| `NO_PROXY` | 不需要代理的主机列表 | `localhost,127.0.0.1,192.168.0.*` |
| `PROXY_TIMEOUT` | 超时时间（秒） | `30` |
| `PROXY_RETRY_COUNT` | 重试次数 | `3` |
| `PROXY_RETRY_DELAY` | 重试延迟（秒） | `2` |

### 常量

- `DEFAULT_TIMEOUT = 30`
- `DEFAULT_RETRY_COUNT = 3`
- `DEFAULT_RETRY_DELAY = 2`

## 在Gemini服务中使用示例

```python
import google.generativeai as genai
import logging
from utils.network import setup_proxy, get_proxy_config, with_retry

logger = logging.getLogger(__name__)

class GeminiService:
    def __init__(self):
        # 初始化时设置代理
        self.setup_network()
        self.models = []
        self.current_key_index = 0
        self.initialize_models()
    
    def setup_network(self):
        """设置网络配置"""
        try:
            # 从环境变量或配置文件读取代理设置
            setup_proxy()
            
            config = get_proxy_config()
            logger.info(f"网络配置已设置: {config}")
            
        except Exception as e:
            logger.warning(f"网络配置设置失败: {e}")
    
    @with_retry(max_retries=3, delay=2)
    def call_gemini_api_with_retry(self, prompt, image=None):
        """带重试机制的Gemini API调用"""
        try:
            model = self.get_next_model()
            
            if image:
                response = model.generate_content([prompt, image])
            else:
                response = model.generate_content(prompt)
            
            return response
            
        except Exception as e:
            logger.error(f"Gemini API调用失败: {e}")
            raise
```

## 运行示例

```bash
# 运行使用示例
cd /Users/wxm/smart_grading_platform
python3 smart_grading_app/utils/example_usage.py

# 直接测试模块
python3 -c "
import sys
sys.path.insert(0, 'smart_grading_app')
from utils.network import *
setup_proxy('http://127.0.0.1:18118')
print(get_network_status())
"
```

## 设计原则

1. **统一管理**: 所有网络相关配置集中管理
2. **环境变量优先**: 支持通过环境变量配置，便于容器化部署
3. **向后兼容**: 参考现有examples/自动批改作文/main.py中的代理配置方式
4. **易于集成**: 提供与requests库兼容的配置格式
5. **容错机制**: 内置重试和超时机制

## 文件结构

```
smart_grading_app/utils/
├── __init__.py          # 包导出文件
├── network.py           # 主模块文件
├── example_usage.py     # 使用示例
└── README.md           # 本文档
```