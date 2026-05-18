"""
工具模块包

包含各种工具函数和工具类。
"""

from .network import (
    setup_proxy,
    get_proxy_config,
    get_requests_proxy_config,
    with_retry,
    configure_network_settings,
    clear_proxy_settings,
    is_proxy_enabled,
    get_network_status,
    DEFAULT_TIMEOUT,
    DEFAULT_RETRY_COUNT,
    DEFAULT_RETRY_DELAY,
    ENV_HTTP_PROXY,
    ENV_HTTPS_PROXY,
    ENV_NO_PROXY,
    ENV_PROXY_TIMEOUT,
    ENV_PROXY_RETRY_COUNT,
    ENV_PROXY_RETRY_DELAY,
)

__all__ = [
    'setup_proxy',
    'get_proxy_config',
    'get_requests_proxy_config',
    'with_retry',
    'configure_network_settings',
    'clear_proxy_settings',
    'is_proxy_enabled',
    'get_network_status',
    'DEFAULT_TIMEOUT',
    'DEFAULT_RETRY_COUNT',
    'DEFAULT_RETRY_DELAY',
    'ENV_HTTP_PROXY',
    'ENV_HTTPS_PROXY',
    'ENV_NO_PROXY',
    'ENV_PROXY_TIMEOUT',
    'ENV_PROXY_RETRY_COUNT',
    'ENV_PROXY_RETRY_DELAY',
]