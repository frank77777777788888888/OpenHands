"""
OpenHands LLM与Agent模块集成学习示例

这个文件展示了LLM模块和Agent模块如何协作工作，
帮助你理解OpenHands中这两个核心模块的交互关系。

集成关系：
1. Agent使用LLM进行决策和推理
2. LLM为Agent提供自然语言理解和生成能力
3. Agent将LLM的输出转换为具体的行动
4. 两个模块共同实现智能任务执行
"""

import asyncio
import json
import time
from typing import Any, Optional

from agent_module_learning import (
    Action,
    Agent,
    AgentFinishAction,
    BashTool,
    CmdRunAction,
    EventSource,
    FileEditAction,
    FileEditTool,
    MessageAction,
    Observation,
    State,
)

# 导入我们之前创建的模块
from llm_module_learning import (
    LLM,
    AsyncLLM,
    LLMConfig,
)

# ==================== 1. LLM增强的Agent ====================


class LLMEnhancedAgent(Agent):
    """
    LLM增强的Agent - 展示LLM与Agent的深度集成

    这个Agent展示了如何：
    1. 使用LLM进行自然语言理解
    2. 通过LLM生成执行计划
    3. 利用LLM进行代码生成
    4. 使用LLM进行结果分析
    """

    def __init__(self, config: dict[str, Any], llm: LLM):
        super().__init__(config)
        self.llm = llm
        self.conversation_history: list[dict[str, str]] = []

        # 设置系统提示
        self.system_prompt = """你是OpenHands AI助手，能够执行各种任务。

你有以下能力：
1. 执行bash命令 (使用bash工具)
2. 编辑和查看文件 (使用file_edit工具)
3. 与用户对话

请根据用户需求，选择合适的工具来完成任务。
在执行前，请说明你的计划。

可用工具：
- bash: 执行bash命令
- file_edit: 编辑文件
- message: 与用户对话

请以JSON格式回复，包含：
{
    "thought": "你的思考过程",
    "action": "要执行的动作类型",
    "parameters": "动作参数"
}"""

        print(f'🧠 LLM增强Agent初始化完成，使用模型: {llm.config.model}')

    def step(self, state: State) -> Action:
        """使用LLM进行决策的step方法"""

        # 准备对话历史
        messages = self._prepare_messages(state)

        # 使用LLM生成决策
        try:
            response = self.llm.completion(messages)
            decision = self._parse_llm_response(response)

            # 根据LLM的决策创建Action
            action = self._create_action_from_decision(decision)

            # 更新对话历史
            self._update_conversation_history(messages, response)

            return action

        except Exception as e:
            print(f'❌ LLM调用失败: {e}')
            return MessageAction(
                content=f'抱歉，我遇到了一些问题: {e}',
                thought='LLM调用失败，返回错误消息',
            )

    def _prepare_messages(self, state: State) -> list[dict[str, str]]:
        """准备发送给LLM的消息"""
        messages = [{'role': 'system', 'content': self.system_prompt}]

        # 添加最近的对话历史
        messages.extend(self.conversation_history[-10:])  # 保留最近10条

        # 添加当前状态信息
        user_intent = state.get_current_user_intent()
        last_observation = state.get_last_observation()

        current_context = f'用户需求: {user_intent}\n'
        if last_observation:
            current_context += f'上次执行结果: {last_observation.content[:200]}...\n'

        current_context += f'当前迭代: {state.iteration}\n'
        current_context += '请决定下一步行动。'

        messages.append({'role': 'user', 'content': current_context})

        return messages

    def _parse_llm_response(self, response: dict[str, Any]) -> dict[str, Any]:
        """解析LLM响应"""
        content = response['choices'][0]['message']['content']

        try:
            # 尝试解析JSON响应
            if '{' in content and '}' in content:
                start = content.find('{')
                end = content.rfind('}') + 1
                json_str = content[start:end]
                return json.loads(json_str)
            else:
                # 如果不是JSON格式，创建默认决策
                return {
                    'thought': content,
                    'action': 'message',
                    'parameters': {'content': content},
                }
        except json.JSONDecodeError:
            # JSON解析失败，返回消息动作
            return {
                'thought': 'JSON解析失败',
                'action': 'message',
                'parameters': {'content': content},
            }

    def _create_action_from_decision(self, decision: dict[str, Any]) -> Action:
        """根据LLM决策创建Action"""
        action_type = decision.get('action', 'message')
        parameters = decision.get('parameters', {})
        thought = decision.get('thought', '')

        if action_type == 'bash':
            command = parameters.get('command', "echo 'No command specified'")
            return CmdRunAction(command=command, thought=thought)

        elif action_type == 'file_edit':
            path = parameters.get('path', 'example.txt')
            content = parameters.get('content', '')
            return FileEditAction(path=path, content=content, thought=thought)

        elif action_type == 'finish':
            outputs = parameters.get('outputs', {'message': '任务完成'})
            self._complete = True
            return AgentFinishAction(outputs=outputs, thought=thought)

        else:  # 默认为message
            content = parameters.get('content', '我正在处理您的请求...')
            return MessageAction(content=content, thought=thought)

    def _update_conversation_history(
        self, messages: list[dict[str, str]], response: dict[str, Any]
    ):
        """更新对话历史"""
        # 添加最后的用户消息
        if messages and messages[-1]['role'] == 'user':
            self.conversation_history.append(messages[-1])

        # 添加助手响应
        assistant_message = {
            'role': 'assistant',
            'content': response['choices'][0]['message']['content'],
        }
        self.conversation_history.append(assistant_message)

        # 保持历史长度在合理范围内
        if len(self.conversation_history) > 20:
            self.conversation_history = self.conversation_history[-20:]


# ==================== 2. 智能任务执行器 ====================


class IntelligentTaskExecutor:
    """
    智能任务执行器 - 展示LLM和Agent的完整协作流程

    这个类展示了：
    1. 如何配置和初始化LLM和Agent
    2. 如何处理复杂的多步骤任务
    3. 如何管理执行状态和错误处理
    4. 如何收集和分析执行指标
    """

    def __init__(self, llm_config: LLMConfig):
        # 初始化LLM
        self.llm = LLM(llm_config, service_id='task-executor')

        # 初始化Agent
        agent_config = {'max_iterations': 20, 'enable_planning': True}
        self.agent = LLMEnhancedAgent(agent_config, self.llm)

        # 初始化状态和指标
        self.state = State()
        self.execution_metrics = {
            'tasks_completed': 0,
            'actions_executed': 0,
            'llm_calls': 0,
            'errors': 0,
            'start_time': None,
            'end_time': None,
        }

        print('🎯 智能任务执行器初始化完成')

    def execute_task(self, task_description: str) -> dict[str, Any]:
        """执行智能任务"""
        print(f'\n🚀 开始执行任务: {task_description}')
        print('=' * 50)

        self.execution_metrics['start_time'] = time.time()

        # 添加用户任务到状态
        user_message = MessageAction(content=task_description, source=EventSource.USER)
        self.state.add_event(user_message)

        # 执行主循环
        results = self._execute_main_loop()

        self.execution_metrics['end_time'] = time.time()

        # 生成执行报告
        report = self._generate_execution_report(results)

        print('\n' + '=' * 50)
        print('✅ 任务执行完成')

        return report

    def _execute_main_loop(self) -> list[dict[str, Any]]:
        """执行主循环"""
        results = []

        while not self.agent.is_complete() and self.state.iteration < 20:
            try:
                print(f'\n--- 第 {self.state.iteration + 1} 轮执行 ---')

                # Agent决策
                action = self.agent.step(self.state)
                self.state.add_event(action)
                self.execution_metrics['actions_executed'] += 1

                print(f'🤖 Agent动作: {action.__class__.__name__}')
                if hasattr(action, 'thought') and action.thought:
                    print(f'💭 思考: {action.thought}')

                # 记录动作
                action_result = {
                    'iteration': self.state.iteration,
                    'action_type': action.__class__.__name__,
                    'action_data': self._serialize_action(action),
                    'timestamp': time.time(),
                }

                # 模拟环境执行
                observation = self._simulate_environment_execution(action)
                if observation:
                    self.state.add_event(observation)
                    action_result['observation'] = observation.content
                    print(f'👁️  环境反馈: {observation.content[:100]}...')

                results.append(action_result)

                # 更新迭代
                self.state.iteration += 1

                # 检查完成条件
                if isinstance(action, AgentFinishAction):
                    self.execution_metrics['tasks_completed'] += 1
                    break

                # 短暂延迟
                time.sleep(0.1)

            except Exception as e:
                print(f'❌ 执行错误: {e}')
                self.execution_metrics['errors'] += 1

                error_obs = Observation(
                    content=f'执行错误: {e}', source=EventSource.ENVIRONMENT
                )
                self.state.add_event(error_obs)

                results.append(
                    {
                        'iteration': self.state.iteration,
                        'error': str(e),
                        'timestamp': time.time(),
                    }
                )
                break

        return results

    def _serialize_action(self, action: Action) -> dict[str, Any]:
        """序列化动作数据"""
        data = {'type': action.__class__.__name__}

        if isinstance(action, MessageAction):
            data['content'] = action.content
        elif isinstance(action, CmdRunAction):
            data['command'] = action.command
        elif isinstance(action, FileEditAction):
            data['path'] = action.path
            data['content'] = (
                action.content[:100] + '...'
                if len(action.content) > 100
                else action.content
            )
        elif isinstance(action, AgentFinishAction):
            data['outputs'] = action.outputs

        return data

    def _simulate_environment_execution(self, action: Action) -> Optional[Observation]:
        """模拟环境执行（简化版本）"""

        if isinstance(action, MessageAction):
            return None  # 消息不需要环境执行

        elif isinstance(action, CmdRunAction):
            # 模拟命令执行
            bash_tool = BashTool()
            result = bash_tool.execute(action.command)
            return Observation(content=result, source=EventSource.ENVIRONMENT)

        elif isinstance(action, FileEditAction):
            # 模拟文件操作
            file_tool = FileEditTool()
            result = file_tool.execute('create', action.path, content=action.content)
            return Observation(content=result, source=EventSource.ENVIRONMENT)

        elif isinstance(action, AgentFinishAction):
            return Observation(content='任务执行完成', source=EventSource.ENVIRONMENT)

        else:
            return Observation(
                content=f'未知动作: {action.__class__.__name__}',
                source=EventSource.ENVIRONMENT,
            )

    def _generate_execution_report(
        self, results: list[dict[str, Any]]
    ) -> dict[str, Any]:
        """生成执行报告"""
        duration = (
            self.execution_metrics['end_time'] - self.execution_metrics['start_time']
        )

        # 统计动作类型
        action_types = {}
        for result in results:
            if 'action_type' in result:
                action_type = result['action_type']
                action_types[action_type] = action_types.get(action_type, 0) + 1

        # 获取LLM指标
        llm_metrics = self.llm.metrics.get_summary()

        report = {
            'execution_summary': {
                'duration_seconds': round(duration, 2),
                'total_iterations': self.state.iteration,
                'tasks_completed': self.execution_metrics['tasks_completed'],
                'actions_executed': self.execution_metrics['actions_executed'],
                'errors': self.execution_metrics['errors'],
                'success_rate': (
                    self.execution_metrics['actions_executed']
                    - self.execution_metrics['errors']
                )
                / max(self.execution_metrics['actions_executed'], 1),
            },
            'action_breakdown': action_types,
            'llm_metrics': llm_metrics,
            'detailed_results': results,
        }

        return report


# ==================== 3. 多模态任务处理器 ====================


class MultiModalTaskProcessor:
    """
    多模态任务处理器 - 展示处理复杂任务的能力

    这个类展示了如何：
    1. 处理不同类型的任务
    2. 动态选择合适的工具
    3. 管理复杂的执行流程
    4. 提供详细的执行反馈
    """

    def __init__(self):
        # 配置不同的LLM用于不同任务
        self.llm_configs = {
            'general': LLMConfig(model='gpt-4o', temperature=0.7),
            'code': LLMConfig(model='gpt-4o', temperature=0.1),
            'creative': LLMConfig(model='gpt-4o', temperature=0.9),
        }

        self.llms = {
            name: LLM(config, service_id=f'multimodal-{name}')
            for name, config in self.llm_configs.items()
        }

        self.task_processors = {}

        print('🎨 多模态任务处理器初始化完成')

    def process_task(self, task_type: str, task_description: str) -> dict[str, Any]:
        """处理不同类型的任务"""

        print(f'\n🎯 处理{task_type}任务: {task_description}')

        # 选择合适的LLM
        llm = self._select_llm_for_task(task_type)

        # 创建任务执行器
        executor = IntelligentTaskExecutor(llm.config)

        # 执行任务
        result = executor.execute_task(task_description)

        # 添加任务类型信息
        result['task_type'] = task_type
        result['llm_used'] = llm.config.model

        return result

    def _select_llm_for_task(self, task_type: str) -> LLM:
        """根据任务类型选择合适的LLM"""

        if '代码' in task_type or '编程' in task_type:
            return self.llms['code']
        elif '创意' in task_type or '写作' in task_type:
            return self.llms['creative']
        else:
            return self.llms['general']

    def batch_process_tasks(self, tasks: list[dict[str, str]]) -> list[dict[str, Any]]:
        """批量处理任务"""

        print(f'\n📦 开始批量处理 {len(tasks)} 个任务')
        results = []

        for i, task in enumerate(tasks):
            print(f'\n--- 处理任务 {i + 1}/{len(tasks)} ---')

            try:
                result = self.process_task(
                    task.get('type', 'general'), task.get('description', '')
                )
                result['task_index'] = i
                results.append(result)

            except Exception as e:
                print(f'❌ 任务 {i + 1} 处理失败: {e}')
                results.append(
                    {
                        'task_index': i,
                        'error': str(e),
                        'task_type': task.get('type', 'unknown'),
                        'task_description': task.get('description', ''),
                    }
                )

        print(
            f'\n✅ 批量处理完成，成功: {len([r for r in results if "error" not in r])}/{len(tasks)}'
        )

        return results


# ==================== 4. 学习演示函数 ====================


def demonstrate_llm_agent_integration():
    """演示LLM与Agent模块的集成"""

    print('=' * 60)
    print('🔗 OpenHands LLM与Agent模块集成学习演示')
    print('=' * 60)

    # 1. 基本集成演示
    print('\n1️⃣  基本集成演示')
    print('-' * 30)

    # 创建LLM配置
    llm_config = LLMConfig(model='gpt-4o', temperature=0.7, max_output_tokens=1000)

    # 创建智能任务执行器
    executor = IntelligentTaskExecutor(llm_config)

    # 执行简单任务
    simple_task = '请帮我查看当前目录的文件列表'
    result = executor.execute_task(simple_task)

    print('任务执行结果:')
    print(f'  持续时间: {result["execution_summary"]["duration_seconds"]}秒')
    print(f'  执行迭代: {result["execution_summary"]["total_iterations"]}次')
    print(f'  动作执行: {result["execution_summary"]["actions_executed"]}个')
    print(f'  成功率: {result["execution_summary"]["success_rate"]:.2%}')

    # 2. 复杂任务演示
    print('\n2️⃣  复杂任务演示')
    print('-' * 30)

    complex_task = (
        '请创建一个Python脚本，计算斐波那契数列的前10项，并将结果保存到文件中'
    )
    result = executor.execute_task(complex_task)

    print('复杂任务执行结果:')
    print(f'  动作类型分布: {result["action_breakdown"]}')
    print(f'  LLM调用统计: {result["llm_metrics"]["requests"]}次')
    print(
        f'  令牌使用: {result["llm_metrics"]["prompt_tokens"] + result["llm_metrics"]["completion_tokens"]}'
    )

    # 3. 多模态任务处理演示
    print('\n3️⃣  多模态任务处理演示')
    print('-' * 30)

    processor = MultiModalTaskProcessor()

    # 定义不同类型的任务
    tasks = [
        {'type': '代码', 'description': '编写一个简单的计算器程序'},
        {'type': '文件操作', 'description': '创建一个配置文件并写入一些设置'},
        {'type': '系统管理', 'description': '检查系统资源使用情况'},
    ]

    # 批量处理任务
    batch_results = processor.batch_process_tasks(tasks)

    print('批量处理结果:')
    for i, result in enumerate(batch_results):
        if 'error' not in result:
            print(
                f'  任务{i + 1}: ✅ 成功 ({result["execution_summary"]["actions_executed"]}个动作)'
            )
        else:
            print(f'  任务{i + 1}: ❌ 失败 ({result["error"]})')

    # 4. 异步处理演示
    print('\n4️⃣  异步处理演示')
    print('-' * 30)

    async def async_task_demo():
        """异步任务处理演示"""

        # 创建异步LLM
        async_llm = AsyncLLM(llm_config, service_id='async-demo')

        # 模拟并发任务
        tasks = ['检查Python版本', '列出当前目录文件', '显示系统时间']

        print('开始并发执行任务...')
        start_time = time.time()

        # 并发执行（这里简化为顺序执行，实际可以真正并发）
        results = []
        for task in tasks:
            messages = [{'role': 'user', 'content': f'请执行: {task}'}]
            try:
                response = await async_llm.acompletion(messages)
                results.append(
                    {
                        'task': task,
                        'response': response['choices'][0]['message']['content'][:100]
                        + '...',
                    }
                )
            except Exception as e:
                results.append({'task': task, 'error': str(e)})

        duration = time.time() - start_time
        print(f'并发执行完成，耗时: {duration:.2f}秒')

        for result in results:
            if 'error' not in result:
                print(f'  ✅ {result["task"]}: {result["response"]}')
            else:
                print(f'  ❌ {result["task"]}: {result["error"]}')

    # 运行异步演示
    asyncio.run(async_task_demo())

    # 5. 性能分析演示
    print('\n5️⃣  性能分析演示')
    print('-' * 30)

    # 收集所有LLM的指标
    all_metrics = {}
    for name, llm in processor.llms.items():
        all_metrics[name] = llm.metrics.get_summary()

    print('LLM使用统计:')
    for name, metrics in all_metrics.items():
        print(f'  {name}模型:')
        print(f'    请求次数: {metrics["requests"]}')
        print(f'    成功率: {metrics["success_rate"]:.2%}')
        print(f'    总成本: ${metrics["total_cost"]:.4f}')

    # 6. 错误处理和恢复演示
    print('\n6️⃣  错误处理和恢复演示')
    print('-' * 30)

    # 创建一个会出错的任务
    error_task = '执行一个不存在的命令: nonexistent_command_xyz'

    try:
        error_result = executor.execute_task(error_task)
        print('错误处理结果:')
        print(f'  错误数量: {error_result["execution_summary"]["errors"]}')
        print(
            f'  是否完成: {"是" if error_result["execution_summary"]["tasks_completed"] > 0 else "否"}'
        )

    except Exception as e:
        print(f'任务执行异常: {e}')

    print('\n' + '=' * 60)
    print('✅ LLM与Agent模块集成演示完成！')
    print('=' * 60)

    print('\n🔗 LLM与Agent集成的核心价值:')
    print('1. 智能决策 - LLM为Agent提供自然语言理解和推理能力')
    print('2. 灵活执行 - Agent将LLM的决策转换为具体的环境操作')
    print('3. 上下文管理 - 两个模块协作维护任务执行的上下文')
    print('4. 错误恢复 - 结合LLM的理解能力和Agent的执行能力处理异常')
    print('5. 性能优化 - 通过指标收集和分析优化整体性能')
    print('6. 可扩展性 - 模块化设计支持功能扩展和定制')

    print('\n📚 学习要点总结:')
    print('• LLM模块负责语言理解、推理和生成')
    print('• Agent模块负责任务执行、环境交互和状态管理')
    print('• 两个模块通过标准化接口进行通信')
    print('• 集成后的系统具备了完整的智能任务执行能力')
    print('• 通过配置和扩展可以适应不同的应用场景')


if __name__ == '__main__':
    demonstrate_llm_agent_integration()
