#!/usr/bin/env python3
"""
网络工具模块 - 统一的代理配置管理

提供统一的代理配置、连接超时和重试机制管理。
支持环境变量配置，便于容器化部署。
"""

import os
import logging
import time
from typing import Dict, Optional, Any, Union
from functools import wraps

logger = logging.getLogger(__name__)

# 默认配置
DEFAULT_TIMEOUT = 30  # 默认超时时间（秒）
DEFAULT_RETRY_COUNT = 3  # 默认重试次数
DEFAULT_RETRY_DELAY = 2  # 默认重试延迟（秒）

# 环境变量名称
ENV_HTTP_PROXY = "HTTP_PROXY"
ENV_HTTPS_PROXY = "HTTPS_PROXY"
ENV_NO_PROXY = "NO_PROXY"
ENV_PROXY_TIMEOUT = "PROXY_TIMEOUT"
ENV_PROXY_RETRY_COUNT = "PROXY_RETRY_COUNT"
ENV_PROXY_RETRY_DELAY = "PROXY_RETRY_DELAY"


def setup_proxy(proxy_url: Optional[str] = None, no_proxy: Optional[str] = None) -> None:
    """
    设置系统代理配置
    
    Args:
        proxy_url: 代理服务器URL（如：http://127.0.0.1:18118）
                  如果为None，则从环境变量读取
        no_proxy: 不需要代理的主机列表（逗号分隔）
                 如果为None，则从环境变量读取或使用默认值
    
    Returns:
        None
    """
    try:
        # 确定代理URL
        if proxy_url is None:
            # 尝试从环境变量获取
            proxy_url = os.environ.get(ENV_HTTP_PROXY) or os.environ.get(ENV_HTTPS_PROXY)
        
        # 确定no_proxy列表
        if no_proxy is None:
            no_proxy = os.environ.get(ENV_NO_PROXY, "localhost,127.0.0.1,192.168.0.*")
        
        if proxy_url:
            # 设置环境变量
            os.environ["http_proxy"] = proxy_url
            os.environ["HTTP_PROXY"] = proxy_url
            os.environ["https_proxy"] = proxy_url
            os.environ["HTTPS_PROXY"] = proxy_url
            
            # 设置NO_PROXY
            os.environ["no_proxy"] = no_proxy
            os.environ["NO_PROXY"] = no_proxy
            
            logger.info(f"代理配置已设置: {proxy_url}")
            logger.info(f"NO_PROXY: {no_proxy}")
        else:
            # 清除代理设置
            for env_var in ["http_proxy", "HTTP_PROXY", "https_proxy", "HTTPS_PROXY", "no_proxy", "NO_PROXY"]:
                if env_var in os.environ:
                    del os.environ[env_var]
            logger.info("代理配置已清除")
            
    except Exception as e:
        logger.error(f"设置代理配置失败: {e}")
        raise


def get_proxy_config() -> Dict[str, Any]:
    """
    获取当前代理配置
    
    Returns:
        代理配置字典，包含以下键：
        - http_proxy: HTTP代理URL
        - https_proxy: HTTPS代理URL
        - no_proxy: 不需要代理的主机列表
        - timeout: 超时时间（秒）
        - retry_count: 重试次数
        - retry_delay: 重试延迟（秒）
    """
    config = {
        "http_proxy": os.environ.get("http_proxy") or os.environ.get("HTTP_PROXY"),
        "https_proxy": os.environ.get("https_proxy") or os.environ.get("HTTPS_PROXY"),
        "no_proxy": os.environ.get("no_proxy") or os.environ.get("NO_PROXY"),
        "timeout": int(os.environ.get(ENV_PROXY_TIMEOUT, DEFAULT_TIMEOUT)),
        "retry_count": int(os.environ.get(ENV_PROXY_RETRY_COUNT, DEFAULT_RETRY_COUNT)),
        "retry_delay": int(os.environ.get(ENV_PROXY_RETRY_DELAY, DEFAULT_RETRY_DELAY)),
    }
    
    return config


def get_requests_proxy_config() -> Optional[Dict[str, str]]:
    """
    获取requests库兼容的代理配置
    
    Returns:
        requests库代理配置字典，格式为：
        {
            "http": "http://proxy_url:port",
            "https": "https://proxy_url:port"
        }
        如果没有代理配置，返回None
    """
    config = get_proxy_config()
    http_proxy = config.get("http_proxy")
    https_proxy = config.get("https_proxy")
    
    if http_proxy or https_proxy:
        proxy_dict = {}
        if http_proxy:
            proxy_dict["http"] = http_proxy
        if https_proxy:
            proxy_dict["https"] = https_proxy
        return proxy_dict
    
    return None


def with_retry(max_retries: Optional[int] = None, delay: Optional[int] = None):
    """
    重试装饰器
    
    Args:
        max_retries: 最大重试次数，如果为None则使用配置值
        delay: 重试延迟（秒），如果为None则使用配置值
    
    Returns:
        装饰器函数
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # 获取配置
            config = get_proxy_config()
            retry_count = max_retries if max_retries is not None else config["retry_count"]
            retry_delay = delay if delay is not None else config["retry_delay"]
            
            last_exception = None
            
            for attempt in range(retry_count + 1):  # +1 包括第一次尝试
                try:
                    if attempt > 0:
                        logger.info(f"重试 {func.__name__}，第 {attempt} 次尝试")
                    
                    return func(*args, **kwargs)
                    
                except Exception as e:
                    last_exception = e
                    
                    if attempt < retry_count:
                        logger.warning(f"{func.__name__} 失败: {e}，{retry_delay}秒后重试...")
                        time.sleep(retry_delay)
                    else:
                        logger.error(f"{func.__name__} 在 {retry_count + 1} 次尝试后失败")
            
            # 所有重试都失败，抛出最后一个异常
            raise last_exception
        
        return wrapper
    return decorator


def configure_network_settings(
    timeout: Optional[int] = None,
    retry_count: Optional[int] = None,
    retry_delay: Optional[int] = None
) -> None:
    """
    配置网络设置
    
    Args:
        timeout: 超时时间（秒）
        retry_count: 重试次数
        retry_delay: 重试延迟（秒）
    
    Returns:
        None
    """
    if timeout is not None:
        os.environ[ENV_PROXY_TIMEOUT] = str(timeout)
        logger.info(f"超时时间设置为: {timeout}秒")
    
    if retry_count is not None:
        os.environ[ENV_PROXY_RETRY_COUNT] = str(retry_count)
        logger.info(f"重试次数设置为: {retry_count}")
    
    if retry_delay is not None:
        os.environ[ENV_PROXY_RETRY_DELAY] = str(retry_delay)
        logger.info(f"重试延迟设置为: {retry_delay}秒")


def clear_proxy_settings() -> None:
    """
    清除所有代理设置
    
    Returns:
        None
    """
    proxy_env_vars = [
        "http_proxy", "HTTP_PROXY",
        "https_proxy", "HTTPS_PROXY",
        "no_proxy", "NO_PROXY",
        ENV_PROXY_TIMEOUT,
        ENV_PROXY_RETRY_COUNT,
        ENV_PROXY_RETRY_DELAY
    ]
    
    for env_var in proxy_env_vars:
        if env_var in os.environ:
            del os.environ[env_var]
    
    logger.info("所有代理设置已清除")


def is_proxy_enabled() -> bool:
    """
    检查代理是否启用
    
    Returns:
        True如果代理已启用，否则False
    """
    config = get_proxy_config()
    return bool(config["http_proxy"] or config["https_proxy"])


def get_network_status() -> Dict[str, Any]:
    """
    获取网络状态信息
    
    Returns:
        网络状态字典
    """
    config = get_proxy_config()
    
    return {
        "proxy_enabled": is_proxy_enabled(),
        "http_proxy": config["http_proxy"],
        "https_proxy": config["https_proxy"],
        "no_proxy": config["no_proxy"],
        "timeout": config["timeout"],
        "retry_count": config["retry_count"],
        "retry_delay": config["retry_delay"],
        "environment_variables": {
            "HTTP_PROXY": os.environ.get("HTTP_PROXY"),
            "HTTPS_PROXY": os.environ.get("HTTPS_PROXY"),
            "NO_PROXY": os.environ.get("NO_PROXY"),
        }
    }


# 模块初始化时自动设置代理（如果环境变量存在）
def _initialize_module():
    """模块初始化函数"""
    try:
        # 检查是否有代理环境变量
        http_proxy = os.environ.get(ENV_HTTP_PROXY)
        https_proxy = os.environ.get(ENV_HTTPS_PROXY)
        
        if http_proxy or https_proxy:
            setup_proxy()
            logger.info("网络模块初始化完成，代理已配置")
        else:
            logger.info("网络模块初始化完成，未检测到代理配置")
    except Exception as e:
        logger.warning(f"网络模块初始化失败: {e}")


# 执行初始化
_initialize_module()


if __name__ == "__main__":
    # 测试代码
    import json
    
    # 设置日志
    logging.basicConfig(level=logging.INFO)
    
    print("网络工具模块测试")
    print("=" * 50)
    
    # 显示当前配置
    status = get_network_status()
    print("当前网络状态:")
    print(json.dumps(status, indent=2, ensure_ascii=False))
    
    # 测试代理设置
    print("\n测试代理设置...")
    test_proxy = "http://127.0.0.1:18118"
    setup_proxy(test_proxy)
    
    # 显示更新后的配置
    status = get_network_status()
    print("更新后的网络状态:")
    print(json.dumps(status, indent=2, ensure_ascii=False))
    
    # 测试清除代理
    print("\n测试清除代理...")
    clear_proxy_settings()
    
    status = get_network_status()
    print("清除后的网络状态:")
    print(json.dumps(status, indent=2, ensure_ascii=False))
    
    print("\n测试完成！")