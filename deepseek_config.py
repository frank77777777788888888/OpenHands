"""
Deepseek API 配置和工具函数

这个文件提供了Deepseek API的配置管理和常用工具函数
"""

import os
from typing import Any, Optional


class DeepseekAPIConfig:
    """Deepseek API配置管理"""

    # 支持的模型列表
    SUPPORTED_MODELS = {
        'deepseek-coder': {
            'description': '专业代码生成模型',
            'best_for': '代码生成、代码解释、代码优化',
            'context_length': 16384,
            'recommended_temperature': 0.1,
        },
        'deepseek-chat': {
            'description': '通用对话模型',
            'best_for': '通用对话、文本生成、问答',
            'context_length': 32768,
            'recommended_temperature': 0.7,
        },
    }

    # API端点配置
    API_ENDPOINTS = {'chat_completions': '/chat/completions', 'models': '/models'}

    @classmethod
    def get_api_key(cls) -> Optional[str]:
        """获取API密钥"""
        return os.getenv('DEEPSEEK_API_KEY')

    @classmethod
    def validate_model(cls, model: str) -> bool:
        """验证模型名称"""
        return model in cls.SUPPORTED_MODELS

    @classmethod
    def get_model_info(cls, model: str) -> dict[str, Any]:
        """获取模型信息"""
        return cls.SUPPORTED_MODELS.get(model, {})

    @classmethod
    def get_recommended_temperature(cls, model: str) -> float:
        """获取推荐的温度参数"""
        model_info = cls.get_model_info(model)
        return model_info.get('recommended_temperature', 0.7)

    @classmethod
    def list_models(cls) -> dict[str, dict[str, Any]]:
        """列出所有支持的模型"""
        return cls.SUPPORTED_MODELS


def setup_environment():
    """设置环境变量和依赖检查"""

    print('🔧 检查环境配置...')

    # 检查API密钥
    api_key = DeepseekAPIConfig.get_api_key()
    if api_key:
        print('✅ 找到Deepseek API密钥')
    else:
        print('⚠️  未找到DEEPSEEK_API_KEY环境变量')
        print("   请设置: export DEEPSEEK_API_KEY='your_api_key'")

    # 检查依赖
    required_packages = ['requests']
    missing_packages = []

    for package in required_packages:
        try:
            __import__(package)
            print(f'✅ {package} 已安装')
        except ImportError:
            missing_packages.append(package)
            print(f'❌ {package} 未安装')

    if missing_packages:
        print('\n📦 安装缺失的包:')
        print(f'   pip install {" ".join(missing_packages)}')
        return False

    return True


def create_sample_config():
    """创建示例配置文件"""

    config_content = """# Deepseek API 配置示例
# 复制此文件为 .env 并填入你的配置

# Deepseek API密钥 (必需)
DEEPSEEK_API_KEY=your_deepseek_api_key_here

# 可选配置
DEEPSEEK_MODEL=deepseek-coder
DEEPSEEK_BASE_URL=https://api.deepseek.com/v1
DEEPSEEK_TEMPERATURE=0.1
DEEPSEEK_MAX_TOKENS=4000

# 工作目录配置
WORK_DIR=./deepseek_workspace
LOG_LEVEL=INFO
"""

    with open('/workspace/project/OpenHands/.env.example', 'w', encoding='utf-8') as f:
        f.write(config_content.strip())

    print('📝 已创建配置示例文件: .env.example')


if __name__ == '__main__':
    print('🔧 Deepseek API 配置工具')
    print('=' * 40)

    # 设置环境
    env_ok = setup_environment()

    # 显示模型信息
    print('\n📋 支持的模型:')
    for model, info in DeepseekAPIConfig.list_models().items():
        print(f'   • {model}: {info["description"]}')
        print(f'     适用于: {info["best_for"]}')
        print(f'     推荐温度: {info["recommended_temperature"]}')
        print()

    # 创建示例配置
    create_sample_config()

    if env_ok:
        print('✅ 环境配置完成，可以开始使用Deepseek代码生成系统')
    else:
        print('⚠️  请先完成环境配置')
