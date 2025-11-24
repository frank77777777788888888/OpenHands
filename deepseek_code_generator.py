"""
OpenHands + Deepseek API 最小代码生成通路

这个文件展示了如何使用Deepseek API与OpenHands的LLM、Agent和Runtime模块
创建一个完整的代码生成和执行系统。

主要功能：
1. 使用Deepseek API作为LLM提供商
2. 集成Agent进行智能决策
3. 使用Runtime执行生成的代码
4. 提供完整的代码生成到执行的闭环
"""

import os
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from typing import Any, Optional

# ==================== 1. Deepseek LLM配置 ====================


@dataclass
class DeepseekConfig:
    """Deepseek API配置"""

    api_key: str
    model: str = 'deepseek-coder'  # 或者 "deepseek-chat"
    base_url: str = 'https://api.deepseek.com/v1'
    temperature: float = 0.1  # 代码生成用较低温度
    max_tokens: int = 4000

    def __post_init__(self):
        if not self.api_key:
            raise ValueError('Deepseek API key is required')
        print(f'✅ Deepseek配置初始化: {self.model}')


# ==================== 2. 简化的LLM客户端 ====================


class DeepseekLLM:
    """Deepseek LLM客户端 - 简化版本"""

    def __init__(self, config: DeepseekConfig):
        self.config = config
        self.request_count = 0
        self.total_tokens = 0

        print(f'🚀 Deepseek LLM初始化: {config.model}')

    def completion(self, messages: list[dict[str, str]]) -> dict[str, Any]:
        """调用Deepseek API"""
        try:
            import requests
        except ImportError:
            print('❌ 需要安装requests: pip install requests')
            return self._mock_response(messages)

        headers = {
            'Authorization': f'Bearer {self.config.api_key}',
            'Content-Type': 'application/json',
        }

        payload = {
            'model': self.config.model,
            'messages': messages,
            'temperature': self.config.temperature,
            'max_tokens': self.config.max_tokens,
            'stream': False,
        }

        try:
            print('🔄 调用Deepseek API...')
            response = requests.post(
                f'{self.config.base_url}/chat/completions',
                headers=headers,
                json=payload,
                timeout=30,
            )

            if response.status_code == 200:
                result = response.json()
                self.request_count += 1
                if 'usage' in result:
                    self.total_tokens += result['usage'].get('total_tokens', 0)

                print(f'✅ API调用成功 (请求#{self.request_count})')
                return result
            else:
                print(f'❌ API调用失败: {response.status_code} - {response.text}')
                return self._mock_response(messages)

        except Exception as e:
            print(f'❌ API调用异常: {e}')
            return self._mock_response(messages)

    def _mock_response(self, messages: list[dict[str, str]]) -> dict[str, Any]:
        """模拟响应（当API不可用时）"""
        user_content = messages[-1].get('content', '') if messages else ''

        # 简单的代码生成逻辑
        if 'python' in user_content.lower() or '代码' in user_content:
            mock_code = '''# 生成的Python代码示例
def hello_world():
    """简单的Hello World函数"""
    print("Hello from Deepseek!")
    return "Success"

if __name__ == "__main__":
    result = hello_world()
    print(f"执行结果: {result}")'''

            response_content = f'我来为您生成Python代码：\n\n```python\n{mock_code}\n```\n\n这个代码定义了一个简单的函数并执行它。'
        else:
            response_content = (
                f'我理解您的需求：{user_content[:100]}...\n\n让我来帮您处理这个任务。'
            )

        return {
            'choices': [
                {'message': {'role': 'assistant', 'content': response_content}}
            ],
            'usage': {
                'prompt_tokens': len(user_content) // 4,
                'completion_tokens': len(response_content) // 4,
                'total_tokens': (len(user_content) + len(response_content)) // 4,
            },
        }

    def get_stats(self) -> dict[str, Any]:
        """获取使用统计"""
        return {
            'requests': self.request_count,
            'total_tokens': self.total_tokens,
            'model': self.config.model,
        }


# ==================== 3. 简化的Runtime ====================


class SimpleRuntime:
    """简化的Runtime - 用于代码执行"""

    def __init__(self, work_dir: Optional[str] = None):
        self.work_dir = work_dir or tempfile.mkdtemp(prefix='deepseek_runtime_')
        os.makedirs(self.work_dir, exist_ok=True)
        print(f'🏗️  Runtime初始化: {self.work_dir}')

    def execute_python(
        self, code: str, filename: str = 'generated_code.py'
    ) -> dict[str, Any]:
        """执行Python代码"""
        file_path = os.path.join(self.work_dir, filename)

        try:
            # 写入代码文件
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(code)

            print(f'📝 代码已保存到: {file_path}')

            # 执行代码
            print('⚡ 执行Python代码...')
            result = subprocess.run(
                [sys.executable, file_path],
                cwd=self.work_dir,
                capture_output=True,
                text=True,
                timeout=30,
            )

            return {
                'success': result.returncode == 0,
                'stdout': result.stdout,
                'stderr': result.stderr,
                'return_code': result.returncode,
                'file_path': file_path,
            }

        except subprocess.TimeoutExpired:
            return {
                'success': False,
                'stdout': '',
                'stderr': '代码执行超时 (30秒)',
                'return_code': -1,
                'file_path': file_path,
            }
        except Exception as e:
            return {
                'success': False,
                'stdout': '',
                'stderr': f'执行错误: {e}',
                'return_code': -1,
                'file_path': file_path,
            }

    def execute_bash(self, command: str) -> dict[str, Any]:
        """执行Bash命令"""
        try:
            print(f'⚡ 执行命令: {command}')
            result = subprocess.run(
                command,
                shell=True,
                cwd=self.work_dir,
                capture_output=True,
                text=True,
                timeout=30,
            )

            return {
                'success': result.returncode == 0,
                'stdout': result.stdout,
                'stderr': result.stderr,
                'return_code': result.returncode,
                'command': command,
            }

        except subprocess.TimeoutExpired:
            return {
                'success': False,
                'stdout': '',
                'stderr': '命令执行超时 (30秒)',
                'return_code': -1,
                'command': command,
            }
        except Exception as e:
            return {
                'success': False,
                'stdout': '',
                'stderr': f'执行错误: {e}',
                'return_code': -1,
                'command': command,
            }

    def read_file(self, filename: str) -> str:
        """读取文件内容"""
        file_path = os.path.join(self.work_dir, filename)
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception as e:
            return f'读取文件失败: {e}'

    def list_files(self) -> list[str]:
        """列出工作目录中的文件"""
        try:
            return os.listdir(self.work_dir)
        except Exception as e:
            return [f'列出文件失败: {e}']

    def cleanup(self):
        """清理工作目录"""
        try:
            import shutil

            shutil.rmtree(self.work_dir)
            print(f'🧹 清理工作目录: {self.work_dir}')
        except Exception as e:
            print(f'⚠️  清理失败: {e}')


# ==================== 4. 代码生成Agent ====================


class CodeGeneratorAgent:
    """代码生成Agent - 使用Deepseek进行智能代码生成"""

    def __init__(self, llm: DeepseekLLM, runtime: SimpleRuntime):
        self.llm = llm
        self.runtime = runtime
        self.conversation_history: list[dict[str, str]] = []

        # 系统提示 - 专门针对代码生成优化
        self.system_prompt = """你是一个专业的代码生成助手，使用Deepseek模型。

你的能力：
1. 根据需求生成高质量的Python代码
2. 提供代码解释和注释
3. 生成可执行的完整代码
4. 处理错误和调试

代码生成规则：
- 总是生成完整、可执行的代码
- 包含必要的导入语句
- 添加适当的注释和文档字符串
- 包含错误处理
- 提供使用示例

请根据用户需求生成代码，并说明代码的功能。"""

        print('🤖 CodeGeneratorAgent初始化完成')

    def generate_code(self, requirement: str) -> dict[str, Any]:
        """根据需求生成代码"""

        # 准备消息
        messages = [{'role': 'system', 'content': self.system_prompt}]

        # 添加历史对话（保留最近5轮）
        messages.extend(self.conversation_history[-10:])

        # 添加当前需求
        user_message = f'请根据以下需求生成Python代码：\n\n{requirement}\n\n请提供完整的、可执行的代码，并包含必要的注释。'
        messages.append({'role': 'user', 'content': user_message})

        # 调用LLM
        response = self.llm.completion(messages)
        assistant_content = response['choices'][0]['message']['content']

        # 更新对话历史
        self.conversation_history.append({'role': 'user', 'content': user_message})
        self.conversation_history.append(
            {'role': 'assistant', 'content': assistant_content}
        )

        # 提取代码
        code = self._extract_code(assistant_content)

        return {
            'requirement': requirement,
            'response': assistant_content,
            'code': code,
            'has_code': bool(code),
        }

    def _extract_code(self, content: str) -> str:
        """从响应中提取代码"""
        import re

        # 查找Python代码块
        python_blocks = re.findall(r'```python\n(.*?)\n```', content, re.DOTALL)
        if python_blocks:
            return python_blocks[0].strip()

        # 查找一般代码块
        code_blocks = re.findall(r'```\n(.*?)\n```', content, re.DOTALL)
        if code_blocks:
            return code_blocks[0].strip()

        # 如果没有代码块，尝试查找看起来像代码的部分
        lines = content.split('\n')
        code_lines = []
        in_code = False

        for line in lines:
            # 简单的代码检测逻辑
            if any(
                keyword in line
                for keyword in ['def ', 'import ', 'class ', 'if __name__']
            ):
                in_code = True

            if in_code:
                code_lines.append(line)

            # 如果遇到明显的非代码行，停止收集
            if (
                in_code
                and line.strip()
                and not any(
                    c in line
                    for c in [
                        '#',
                        'def',
                        'class',
                        'import',
                        'print',
                        '=',
                        '(',
                        ')',
                        '{',
                        '}',
                        'if',
                        'for',
                        'while',
                        'try',
                        'except',
                    ]
                )
            ):
                if not line.strip().startswith((' ', '\t')):  # 不是缩进行
                    break

        return '\n'.join(code_lines).strip() if code_lines else ''

    def execute_generated_code(
        self, code: str, filename: str = 'generated_code.py'
    ) -> dict[str, Any]:
        """执行生成的代码"""
        if not code:
            return {
                'success': False,
                'error': '没有代码可执行',
                'stdout': '',
                'stderr': '',
            }

        print('🔧 执行生成的代码...')
        result = self.runtime.execute_python(code, filename)

        if result['success']:
            print('✅ 代码执行成功')
            if result['stdout']:
                print(f'📤 输出:\n{result["stdout"]}')
        else:
            print('❌ 代码执行失败')
            if result['stderr']:
                print(f'📤 错误:\n{result["stderr"]}')

        return result

    def get_conversation_summary(self) -> dict[str, Any]:
        """获取对话摘要"""
        return {
            'total_exchanges': len(self.conversation_history) // 2,
            'llm_stats': self.llm.get_stats(),
            'work_dir': self.runtime.work_dir,
            'files': self.runtime.list_files(),
        }


# ==================== 5. 完整的代码生成系统 ====================


class DeepseekCodeGenerationSystem:
    """完整的Deepseek代码生成系统"""

    def __init__(self, api_key: str, model: str = 'deepseek-coder'):
        # 初始化配置
        self.config = DeepseekConfig(api_key=api_key, model=model)

        # 初始化组件
        self.llm = DeepseekLLM(self.config)
        self.runtime = SimpleRuntime()
        self.agent = CodeGeneratorAgent(self.llm, self.runtime)

        print('🎯 Deepseek代码生成系统初始化完成')

    def generate_and_execute(
        self, requirement: str, auto_execute: bool = True
    ) -> dict[str, Any]:
        """生成并执行代码的完整流程"""

        print(f'\n{"=" * 60}')
        print(f'🚀 开始代码生成任务: {requirement}')
        print(f'{"=" * 60}')

        # 1. 生成代码
        print('\n1️⃣  代码生成阶段')
        print('-' * 30)

        generation_result = self.agent.generate_code(requirement)

        print(f'📝 需求: {generation_result["requirement"]}')
        print(f'🤖 AI响应: {generation_result["response"][:200]}...')

        if not generation_result['has_code']:
            print('⚠️  未检测到代码，跳过执行阶段')
            return {
                'requirement': requirement,
                'generation': generation_result,
                'execution': None,
                'success': False,
            }

        print('✅ 代码生成成功')
        print(f'📄 生成的代码:\n```python\n{generation_result["code"]}\n```')

        # 2. 执行代码
        execution_result = None
        if auto_execute:
            print('\n2️⃣  代码执行阶段')
            print('-' * 30)

            execution_result = self.agent.execute_generated_code(
                generation_result['code']
            )

            if execution_result['success']:
                print('✅ 代码执行成功')
                if execution_result['stdout']:
                    print(f'📤 程序输出:\n{execution_result["stdout"]}')
            else:
                print('❌ 代码执行失败')
                if execution_result['stderr']:
                    print(f'📤 错误信息:\n{execution_result["stderr"]}')

        # 3. 返回完整结果
        result = {
            'requirement': requirement,
            'generation': generation_result,
            'execution': execution_result,
            'success': execution_result['success']
            if execution_result
            else generation_result['has_code'],
            'summary': self.agent.get_conversation_summary(),
        }

        print(f'\n{"=" * 60}')
        print('✅ 任务完成')
        print(f'{"=" * 60}')

        return result

    def interactive_mode(self):
        """交互模式"""
        print("\n🎮 进入交互模式 (输入 'quit' 退出)")
        print('💡 你可以描述你想要的代码功能，我会为你生成并执行代码')

        while True:
            try:
                requirement = input('\n👤 请描述你的代码需求: ').strip()

                if requirement.lower() in ['quit', 'exit', '退出', 'q']:
                    print('👋 再见！')
                    break

                if not requirement:
                    print('⚠️  请输入有效的需求描述')
                    continue

                # 生成并执行代码
                result = self.generate_and_execute(requirement)

                # 显示摘要
                summary = result['summary']
                print('\n📊 会话摘要:')
                print(f'   对话轮数: {summary["total_exchanges"]}')
                print(f'   LLM请求: {summary["llm_stats"]["requests"]}')
                print(f'   总令牌: {summary["llm_stats"]["total_tokens"]}')
                print(f'   生成文件: {len(summary["files"])} 个')

            except KeyboardInterrupt:
                print('\n👋 用户中断，退出交互模式')
                break
            except Exception as e:
                print(f'❌ 发生错误: {e}')

    def cleanup(self):
        """清理资源"""
        self.runtime.cleanup()


# ==================== 6. 演示和测试函数 ====================


def demo_code_generation():
    """演示代码生成功能"""

    print('🎓 Deepseek代码生成系统演示')
    print('=' * 50)

    # 检查API密钥
    api_key = os.getenv('DEEPSEEK_API_KEY', '')
    if not api_key:
        print('⚠️  未设置DEEPSEEK_API_KEY环境变量，将使用模拟模式')
        api_key = 'demo_key'

    # 创建系统
    system = DeepseekCodeGenerationSystem(api_key=api_key)

    try:
        # 演示任务列表
        demo_tasks = [
            '创建一个计算斐波那契数列的函数',
            '写一个简单的文件读写程序',
            '实现一个基本的计算器类',
            '生成一个数据分析的示例代码',
        ]

        print('\n🎯 演示任务列表:')
        for i, task in enumerate(demo_tasks, 1):
            print(f'   {i}. {task}')

        # 执行第一个演示任务
        print('\n🚀 执行演示任务 1...')
        result = system.generate_and_execute(demo_tasks[0])

        # 显示结果摘要
        print('\n📋 演示结果摘要:')
        print(f'   任务: {result["requirement"]}')
        print(
            f'   代码生成: {"✅ 成功" if result["generation"]["has_code"] else "❌ 失败"}'
        )
        print(
            f'   代码执行: {"✅ 成功" if result["execution"] and result["execution"]["success"] else "❌ 失败"}'
        )
        print(f'   整体状态: {"✅ 成功" if result["success"] else "❌ 失败"}')

        # 询问是否进入交互模式
        print('\n🎮 是否进入交互模式？(y/n): ', end='')
        try:
            choice = input().strip().lower()
            if choice in ['y', 'yes', '是', 'Y']:
                system.interactive_mode()
        except (KeyboardInterrupt, EOFError):
            pass

    finally:
        # 清理资源
        system.cleanup()


def create_minimal_example():
    """创建最小使用示例"""

    example_code = """
# 最小使用示例
from deepseek_code_generator import DeepseekCodeGenerationSystem

# 1. 设置API密钥
api_key = "your_deepseek_api_key_here"

# 2. 创建系统
system = DeepseekCodeGenerationSystem(api_key=api_key)

# 3. 生成并执行代码
result = system.generate_and_execute("创建一个Hello World程序")

# 4. 查看结果
print("生成的代码:", result['generation']['code'])
print("执行结果:", result['execution']['stdout'])

# 5. 清理
system.cleanup()
"""

    with open(
        '/workspace/project/OpenHands/deepseek_minimal_example.py',
        'w',
        encoding='utf-8',
    ) as f:
        f.write(example_code.strip())

    print('📝 已创建最小使用示例: deepseek_minimal_example.py')


# ==================== 7. 主程序入口 ====================

if __name__ == '__main__':
    print('🌟 Deepseek + OpenHands 代码生成系统')
    print('=' * 50)

    # 创建最小示例
    create_minimal_example()

    # 运行演示
    demo_code_generation()

    print('\n📚 使用说明:')
    print("1. 设置环境变量: export DEEPSEEK_API_KEY='your_api_key'")
    print('2. 运行脚本: python deepseek_code_generator.py')
    print(
        '3. 或者导入使用: from deepseek_code_generator import DeepseekCodeGenerationSystem'
    )

    print('\n🎯 核心功能:')
    print('• 使用Deepseek API进行代码生成')
    print('• 自动执行生成的代码')
    print('• 提供交互式代码生成体验')
    print('• 集成LLM、Agent和Runtime模块')

    print('\n✨ 享受AI代码生成的乐趣！')
