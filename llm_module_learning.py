"""
OpenHands LLM模块学习代码

这个文件帮助你理解OpenHands中LLM模块的核心功能和职责。
LLM模块是OpenHands与各种语言模型交互的核心组件。

主要职责：
1. 语言模型配置管理
2. 模型调用和响应处理
3. 异步和流式处理
4. 重试机制和错误处理
5. 成本跟踪和指标收集
6. 函数调用支持
7. 模型特性检测
8. 调试和日志记录
"""

import asyncio
import time
from dataclasses import dataclass
from typing import Any, Optional

# ==================== 1. 配置管理 ====================


@dataclass
class LLMConfig:
    """LLM配置类 - 管理语言模型的各种参数"""

    # 基本配置
    model: str = 'gpt-4o'
    api_key: str = ''
    base_url: Optional[str] = None
    api_version: Optional[str] = None

    # 生成参数
    temperature: float = 0.0
    max_output_tokens: int = 4096
    top_p: Optional[float] = None
    top_k: Optional[int] = None

    # 重试配置
    num_retries: int = 8
    retry_min_wait: int = 15
    retry_max_wait: int = 120
    retry_multiplier: float = 2.0

    # 功能开关
    drop_params: bool = True
    log_completions: bool = False
    log_completions_folder: Optional[str] = None

    def __post_init__(self):
        """配置后处理 - 验证配置的有效性"""
        if self.log_completions and not self.log_completions_folder:
            raise ValueError('启用日志记录时必须指定日志文件夹')

        if self.temperature < 0 or self.temperature > 2:
            raise ValueError('temperature必须在0-2之间')

        print(f'✅ LLM配置初始化完成: {self.model}')


# ==================== 2. 指标和成本跟踪 ====================


@dataclass
class TokenUsage:
    """令牌使用统计"""

    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0

    def __add__(self, other: 'TokenUsage') -> 'TokenUsage':
        """支持令牌使用统计的累加"""
        return TokenUsage(
            prompt_tokens=self.prompt_tokens + other.prompt_tokens,
            completion_tokens=self.completion_tokens + other.completion_tokens,
            total_tokens=self.total_tokens + other.total_tokens,
        )


@dataclass
class Metrics:
    """LLM指标收集器 - 跟踪使用情况和成本"""

    model_name: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_cost: float = 0.0
    request_count: int = 0
    error_count: int = 0

    def add_usage(self, usage: TokenUsage, cost: float = 0.0):
        """添加使用统计"""
        self.prompt_tokens += usage.prompt_tokens
        self.completion_tokens += usage.completion_tokens
        self.total_cost += cost
        self.request_count += 1

        print(
            f'📊 指标更新: 请求{self.request_count}次, '
            f'总令牌{self.prompt_tokens + self.completion_tokens}, '
            f'总成本${self.total_cost:.4f}'
        )

    def add_error(self):
        """记录错误"""
        self.error_count += 1
        print(f'❌ 错误计数: {self.error_count}')

    def get_summary(self) -> dict[str, Any]:
        """获取指标摘要"""
        return {
            'model': self.model_name,
            'requests': self.request_count,
            'errors': self.error_count,
            'prompt_tokens': self.prompt_tokens,
            'completion_tokens': self.completion_tokens,
            'total_cost': self.total_cost,
            'success_rate': (self.request_count - self.error_count)
            / max(self.request_count, 1),
        }


# ==================== 3. 模型特性检测 ====================


@dataclass
class ModelFeatures:
    """模型特性描述"""

    supports_function_calling: bool = False
    supports_vision: bool = False
    supports_streaming: bool = True
    supports_reasoning_effort: bool = False
    supports_prompt_caching: bool = False
    max_context_length: int = 4096

    def __str__(self):
        features = []
        if self.supports_function_calling:
            features.append('函数调用')
        if self.supports_vision:
            features.append('视觉理解')
        if self.supports_streaming:
            features.append('流式输出')
        if self.supports_reasoning_effort:
            features.append('推理控制')
        if self.supports_prompt_caching:
            features.append('提示缓存')

        return f'支持特性: {", ".join(features) if features else "基础功能"}'


def get_model_features(model_name: str) -> ModelFeatures:
    """根据模型名称获取特性信息"""

    # 模拟不同模型的特性
    if 'gpt-4' in model_name.lower():
        return ModelFeatures(
            supports_function_calling=True,
            supports_vision='vision' in model_name.lower(),
            supports_streaming=True,
            supports_prompt_caching=True,
            max_context_length=128000,
        )
    elif 'claude' in model_name.lower():
        return ModelFeatures(
            supports_function_calling=True,
            supports_vision=True,
            supports_streaming=True,
            supports_prompt_caching=True,
            max_context_length=200000,
        )
    elif 'o1' in model_name.lower() or 'o3' in model_name.lower():
        return ModelFeatures(
            supports_function_calling=False,
            supports_vision=False,
            supports_streaming=False,
            supports_reasoning_effort=True,
            max_context_length=128000,
        )
    else:
        return ModelFeatures()


# ==================== 4. 重试机制 ====================


class RetryMixin:
    """重试机制混入类"""

    def __init__(self):
        self.retry_count = 0

    def retry_decorator(
        self,
        num_retries: int,
        retry_exceptions: tuple,
        retry_min_wait: int,
        retry_max_wait: int,
        retry_multiplier: float,
    ):
        """重试装饰器"""

        def decorator(func):
            def wrapper(*args, **kwargs):
                last_exception = None
                wait_time = retry_min_wait

                for attempt in range(num_retries + 1):
                    try:
                        result = func(*args, **kwargs)
                        if attempt > 0:
                            print(f'✅ 重试成功，第{attempt + 1}次尝试')
                        return result
                    except retry_exceptions as e:
                        last_exception = e
                        if attempt < num_retries:
                            print(
                                f'⚠️  第{attempt + 1}次尝试失败: {e}, {wait_time}秒后重试...'
                            )
                            time.sleep(wait_time)
                            wait_time = min(
                                wait_time * retry_multiplier, retry_max_wait
                            )
                        else:
                            print('❌ 所有重试都失败了')

                raise last_exception

            return wrapper

        return decorator


# ==================== 5. 调试和日志 ====================


class DebugMixin:
    """调试功能混入类"""

    def log_request(self, messages: list[dict], model: str):
        """记录请求信息"""
        if hasattr(self, 'config') and self.config.log_completions:
            print(f'🔍 [DEBUG] 请求模型: {model}')
            print(f'🔍 [DEBUG] 消息数量: {len(messages)}')
            for i, msg in enumerate(messages):
                print(
                    f'🔍 [DEBUG] 消息{i + 1}: {msg.get("role", "unknown")} - {len(str(msg.get("content", "")))[:100]}...'
                )

    def log_response(self, response: dict, duration: float):
        """记录响应信息"""
        if hasattr(self, 'config') and self.config.log_completions:
            print(f'🔍 [DEBUG] 响应时间: {duration:.2f}秒')
            if 'usage' in response:
                usage = response['usage']
                print(f'🔍 [DEBUG] 令牌使用: {usage}')


# ==================== 6. 核心LLM类 ====================


class LLMError(Exception):
    """LLM相关错误的基类"""

    pass


class RateLimitError(LLMError):
    """速率限制错误"""

    pass


class APIConnectionError(LLMError):
    """API连接错误"""

    pass


class LLM(RetryMixin, DebugMixin):
    """
    LLM核心类 - OpenHands中语言模型交互的核心组件

    主要职责：
    1. 管理模型配置和连接
    2. 处理模型调用和响应
    3. 实现重试机制和错误处理
    4. 收集使用指标和成本
    5. 支持调试和日志记录
    """

    def __init__(self, config: LLMConfig, service_id: str):
        super().__init__()
        self.config = config
        self.service_id = service_id
        self.metrics = Metrics(model_name=config.model)
        self.model_features = get_model_features(config.model)

        print('🚀 LLM初始化完成:')
        print(f'   模型: {config.model}')
        print(f'   服务ID: {service_id}')
        print(f'   {self.model_features}')

    def is_function_calling_active(self) -> bool:
        """检查是否支持函数调用"""
        return self.model_features.supports_function_calling

    def is_vision_active(self) -> bool:
        """检查是否支持视觉理解"""
        return self.model_features.supports_vision

    def is_streaming_active(self) -> bool:
        """检查是否支持流式输出"""
        return self.model_features.supports_streaming

    def completion(self, messages: list[dict[str, str]], **kwargs) -> dict[str, Any]:
        """
        执行模型完成调用

        这是LLM模块的核心方法，负责：
        1. 准备请求参数
        2. 调用模型API
        3. 处理响应
        4. 更新指标
        """
        start_time = time.time()

        # 记录请求
        self.log_request(messages, self.config.model)

        try:
            # 模拟API调用
            response = self._simulate_api_call(messages, **kwargs)

            # 计算耗时
            duration = time.time() - start_time

            # 记录响应
            self.log_response(response, duration)

            # 更新指标
            if 'usage' in response:
                usage = TokenUsage(
                    prompt_tokens=response['usage']['prompt_tokens'],
                    completion_tokens=response['usage']['completion_tokens'],
                    total_tokens=response['usage']['total_tokens'],
                )
                cost = self._calculate_cost(usage)
                self.metrics.add_usage(usage, cost)

            return response

        except Exception:
            self.metrics.add_error()
            raise

    def _simulate_api_call(
        self, messages: list[dict[str, str]], **kwargs
    ) -> dict[str, Any]:
        """模拟API调用（实际项目中这里会调用真实的LLM API）"""

        # 模拟网络延迟
        time.sleep(0.1)

        # 模拟偶发错误（降低概率以便演示）
        import random

        if random.random() < 0.02:  # 2%的概率出错
            if random.random() < 0.5:
                raise RateLimitError('模拟速率限制错误')
            else:
                raise APIConnectionError('模拟连接错误')

        # 模拟响应
        last_message = messages[-1]['content'] if messages else ''
        response_text = f"这是对'{last_message[:50]}...'的模拟响应"

        return {
            'choices': [{'message': {'role': 'assistant', 'content': response_text}}],
            'usage': {
                'prompt_tokens': sum(len(msg['content']) // 4 for msg in messages),
                'completion_tokens': len(response_text) // 4,
                'total_tokens': sum(len(msg['content']) // 4 for msg in messages)
                + len(response_text) // 4,
            },
        }

    def _calculate_cost(self, usage: TokenUsage) -> float:
        """计算调用成本（简化版本）"""
        # 简化的成本计算，实际项目中会根据不同模型有不同的定价
        prompt_cost = usage.prompt_tokens * 0.00001  # $0.01/1K tokens
        completion_cost = usage.completion_tokens * 0.00003  # $0.03/1K tokens
        return prompt_cost + completion_cost


# ==================== 7. 异步LLM ====================


class AsyncLLM(LLM):
    """
    异步LLM类 - 支持异步操作的语言模型接口

    主要用于：
    1. 并发处理多个请求
    2. 非阻塞的模型调用
    3. 提高系统吞吐量
    """

    async def acompletion(
        self, messages: list[dict[str, str]], **kwargs
    ) -> dict[str, Any]:
        """异步完成调用"""
        print(f'🔄 开始异步调用: {self.config.model}')

        # 模拟异步API调用
        await asyncio.sleep(0.1)  # 模拟网络延迟

        # 调用同步版本（实际项目中会有真正的异步实现）
        return self.completion(messages, **kwargs)


# ==================== 8. 流式LLM ====================


class StreamingLLM(LLM):
    """
    流式LLM类 - 支持流式输出的语言模型接口

    主要用于：
    1. 实时显示生成内容
    2. 降低首字节延迟
    3. 改善用户体验
    """

    def stream_completion(self, messages: list[dict[str, str]], **kwargs):
        """流式完成调用"""
        print(f'🌊 开始流式调用: {self.config.model}')

        # 模拟流式响应
        response_text = '这是一个流式响应的示例，内容会逐步生成。'

        for i, char in enumerate(response_text):
            time.sleep(0.05)  # 模拟生成延迟
            yield {'choices': [{'delta': {'content': char}}], 'index': i}

        # 最后发送完成信号
        yield {
            'choices': [{'finish_reason': 'stop'}],
            'usage': {
                'prompt_tokens': sum(len(msg['content']) // 4 for msg in messages),
                'completion_tokens': len(response_text) // 4,
                'total_tokens': sum(len(msg['content']) // 4 for msg in messages)
                + len(response_text) // 4,
            },
        }


# ==================== 9. LLM注册表 ====================


class LLMRegistry:
    """
    LLM注册表 - 管理多个LLM实例

    主要功能：
    1. 管理不同的LLM配置
    2. 提供LLM实例的创建和获取
    3. 支持多模型切换
    """

    def __init__(self):
        self.llms: dict[str, LLM] = {}
        self.configs: dict[str, LLMConfig] = {}

    def register_llm(self, name: str, config: LLMConfig) -> LLM:
        """注册一个LLM实例"""
        llm = LLM(config, service_id=name)
        self.llms[name] = llm
        self.configs[name] = config
        print(f'📝 注册LLM: {name} -> {config.model}')
        return llm

    def get_llm(self, name: str) -> LLM:
        """获取LLM实例"""
        if name not in self.llms:
            raise ValueError(f"LLM '{name}' 未注册")
        return self.llms[name]

    def list_llms(self) -> list[str]:
        """列出所有注册的LLM"""
        return list(self.llms.keys())


# ==================== 10. 学习演示函数 ====================


def demonstrate_llm_module():
    """演示LLM模块的核心功能"""

    print('=' * 60)
    print('🎓 OpenHands LLM模块学习演示')
    print('=' * 60)

    # 1. 配置管理演示
    print('\n1️⃣  配置管理演示')
    print('-' * 30)

    config = LLMConfig(
        model='gpt-4o',
        api_key='demo_key',
        temperature=0.7,
        max_output_tokens=2000,
        num_retries=3,
    )

    # 2. LLM实例创建
    print('\n2️⃣  LLM实例创建')
    print('-' * 30)

    llm = LLM(config, service_id='demo-service')

    # 3. 模型特性检测
    print('\n3️⃣  模型特性检测')
    print('-' * 30)

    print(f'函数调用支持: {llm.is_function_calling_active()}')
    print(f'视觉理解支持: {llm.is_vision_active()}')
    print(f'流式输出支持: {llm.is_streaming_active()}')

    # 4. 基本调用演示
    print('\n4️⃣  基本调用演示')
    print('-' * 30)

    messages = [{'role': 'user', 'content': '你好，请介绍一下OpenHands项目'}]

    try:
        response = llm.completion(messages)
        print(f'响应: {response["choices"][0]["message"]["content"]}')
    except Exception as e:
        print(f'调用失败: {e}')

    # 5. 指标查看
    print('\n5️⃣  指标统计')
    print('-' * 30)

    metrics_summary = llm.metrics.get_summary()
    for key, value in metrics_summary.items():
        print(f'{key}: {value}')

    # 6. 异步调用演示
    print('\n6️⃣  异步调用演示')
    print('-' * 30)

    async def async_demo():
        async_llm = AsyncLLM(config, service_id='async-demo')
        try:
            response = await async_llm.acompletion(messages)
            print(f'异步响应: {response["choices"][0]["message"]["content"]}')
        except Exception as e:
            print(f'异步调用失败: {e}')

    asyncio.run(async_demo())

    # 7. 流式调用演示
    print('\n7️⃣  流式调用演示')
    print('-' * 30)

    streaming_llm = StreamingLLM(config, service_id='streaming-demo')
    print('流式响应: ', end='')

    for chunk in streaming_llm.stream_completion(messages):
        if 'choices' in chunk and 'delta' in chunk['choices'][0]:
            content = chunk['choices'][0]['delta'].get('content', '')
            if content:
                print(content, end='', flush=True)
    print()  # 换行

    # 8. LLM注册表演示
    print('\n8️⃣  LLM注册表演示')
    print('-' * 30)

    registry = LLMRegistry()

    # 注册多个LLM
    gpt4_config = LLMConfig(model='gpt-4o', api_key='key1')
    claude_config = LLMConfig(model='claude-3-sonnet', api_key='key2')

    registry.register_llm('gpt4', gpt4_config)
    registry.register_llm('claude', claude_config)

    print(f'已注册的LLM: {registry.list_llms()}')

    # 使用注册的LLM
    gpt4_llm = registry.get_llm('gpt4')
    print(f'获取到GPT-4 LLM: {gpt4_llm.config.model}')

    print('\n' + '=' * 60)
    print('✅ LLM模块学习演示完成！')
    print('=' * 60)

    print('\n📚 LLM模块核心职责总结:')
    print('1. 配置管理 - 统一管理各种模型参数和设置')
    print('2. 模型调用 - 封装与不同LLM提供商的交互')
    print('3. 异步支持 - 提供非阻塞的并发调用能力')
    print('4. 流式处理 - 支持实时的内容生成和显示')
    print('5. 重试机制 - 自动处理网络错误和速率限制')
    print('6. 指标收集 - 跟踪使用情况、成本和性能')
    print('7. 特性检测 - 自动识别模型支持的功能')
    print('8. 调试支持 - 提供详细的日志和调试信息')


if __name__ == '__main__':
    demonstrate_llm_module()
