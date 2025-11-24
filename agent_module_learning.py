"""
OpenHands Agent模块学习代码

这个文件帮助你理解OpenHands中Agent模块的核心功能和职责。
Agent模块是OpenHands执行任务和与环境交互的核心组件。

主要职责：
1. 任务执行和决策制定
2. 与环境的交互（文件系统、命令行、浏览器等）
3. 工具使用和管理
4. 状态管理和记忆
5. 事件处理（Action和Observation）
6. 插件系统集成
7. 提示管理和对话
8. 多模态交互支持
"""

import time
from abc import ABC, abstractmethod
from collections import deque
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional

# ==================== 1. 事件系统 ====================


class EventSource(Enum):
    """事件源枚举"""

    AGENT = 'agent'
    USER = 'user'
    ENVIRONMENT = 'environment'


@dataclass
class Event:
    """事件基类 - OpenHands中所有事件的基础"""

    timestamp: float = field(default_factory=time.time)
    source: EventSource = EventSource.AGENT

    def __post_init__(self):
        print(f'📅 事件创建: {self.__class__.__name__} from {self.source.value}')


class ActionConfirmationStatus(Enum):
    """动作确认状态"""

    CONFIRMED = 'confirmed'
    REJECTED = 'rejected'
    AWAITING_CONFIRMATION = 'awaiting_confirmation'


class ActionSecurityRisk(Enum):
    """动作安全风险等级"""

    LOW = 0
    MEDIUM = 1
    HIGH = 2


@dataclass
class Action(Event):
    """
    动作类 - Agent执行的所有操作的基类

    Action代表Agent想要执行的操作，比如：
    - 运行命令
    - 编辑文件
    - 浏览网页
    - 发送消息
    """

    confirmation_status: ActionConfirmationStatus = ActionConfirmationStatus.CONFIRMED
    security_risk: ActionSecurityRisk = ActionSecurityRisk.LOW
    thought: Optional[str] = None  # Agent的思考过程

    def __post_init__(self):
        super().__post_init__()
        if self.thought:
            print(f'💭 Agent思考: {self.thought}')


@dataclass
class Observation(Event):
    """
    观察类 - 环境对Agent动作的响应

    Observation代表环境执行Action后的结果，比如：
    - 命令执行结果
    - 文件内容
    - 网页内容
    - 错误信息
    """

    content: str = ''

    def __post_init__(self):
        super().__post_init__()
        print(f'👁️  环境观察: {self.content[:100]}...')


# ==================== 2. 具体的Action类型 ====================


@dataclass
class MessageAction(Action):
    """消息动作 - Agent与用户的对话"""

    content: str = ''

    def __post_init__(self):
        super().__post_init__()
        print(f'💬 Agent消息: {self.content}')


@dataclass
class CmdRunAction(Action):
    """命令执行动作 - 在终端中运行命令"""

    command: str = ''

    def __post_init__(self):
        super().__post_init__()
        print(f'⚡ 执行命令: {self.command}')


@dataclass
class FileEditAction(Action):
    """文件编辑动作 - 编辑文件内容"""

    path: str = ''
    content: str = ''

    def __post_init__(self):
        super().__post_init__()
        print(f'📝 编辑文件: {self.path}')


@dataclass
class BrowseAction(Action):
    """浏览动作 - 浏览网页"""

    url: str = ''

    def __post_init__(self):
        super().__post_init__()
        print(f'🌐 浏览网页: {self.url}')


@dataclass
class AgentFinishAction(Action):
    """Agent完成动作 - 表示任务完成"""

    outputs: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        super().__post_init__()
        print(f'✅ 任务完成: {self.outputs}')


# ==================== 3. 状态管理 ====================


@dataclass
class State:
    """
    状态类 - 维护Agent的执行状态和历史

    State包含：
    - 事件历史（Action和Observation的序列）
    - 当前任务状态
    - 用户意图
    - 执行上下文
    """

    history: list[Event] = field(default_factory=list)
    max_iterations: int = 100
    iteration: int = 0

    def add_event(self, event: Event):
        """添加事件到历史"""
        self.history.append(event)
        print(
            f'📚 状态更新: 添加{event.__class__.__name__}, 历史长度: {len(self.history)}'
        )

    def get_current_user_intent(self) -> str:
        """获取当前用户意图"""
        # 从历史中找到最近的用户消息
        for event in reversed(self.history):
            if isinstance(event, MessageAction) and event.source == EventSource.USER:
                return event.content
        return '未知意图'

    def get_last_action(self) -> Optional[Action]:
        """获取最后一个动作"""
        for event in reversed(self.history):
            if isinstance(event, Action):
                return event
        return None

    def get_last_observation(self) -> Optional[Observation]:
        """获取最后一个观察"""
        for event in reversed(self.history):
            if isinstance(event, Observation):
                return event
        return None


# ==================== 4. 工具系统 ====================


class Tool(ABC):
    """工具基类 - Agent可以使用的各种工具"""

    def __init__(self, name: str, description: str):
        self.name = name
        self.description = description

    @abstractmethod
    def execute(self, **kwargs) -> str:
        """执行工具"""
        pass

    def get_schema(self) -> dict[str, Any]:
        """获取工具的JSON Schema"""
        return {
            'name': self.name,
            'description': self.description,
            'parameters': self.get_parameters(),
        }

    @abstractmethod
    def get_parameters(self) -> dict[str, Any]:
        """获取工具参数定义"""
        pass


class BashTool(Tool):
    """Bash命令工具"""

    def __init__(self):
        super().__init__(name='bash', description='执行bash命令并返回结果')

    def execute(self, command: str) -> str:
        """执行bash命令（模拟）"""
        print(f'🔧 [BashTool] 执行: {command}')

        # 模拟一些常见命令的输出
        if command.startswith('ls'):
            return 'file1.py\nfile2.txt\nfolder1/\n'
        elif command.startswith('pwd'):
            return '/workspace/project\n'
        elif command.startswith('echo'):
            return command.replace('echo ', '') + '\n'
        else:
            return f'模拟执行命令: {command}\n执行成功\n'

    def get_parameters(self) -> dict[str, Any]:
        return {
            'type': 'object',
            'properties': {
                'command': {'type': 'string', 'description': '要执行的bash命令'}
            },
            'required': ['command'],
        }


class FileEditTool(Tool):
    """文件编辑工具"""

    def __init__(self):
        super().__init__(
            name='str_replace_editor',
            description='编辑文件内容，支持查看、创建、修改文件',
        )

    def execute(self, command: str, path: str, **kwargs) -> str:
        """执行文件操作（模拟）"""
        print(f'🔧 [FileEditTool] {command}: {path}')

        if command == 'view':
            return f'文件内容: {path}\n这是文件的模拟内容...\n'
        elif command == 'create':
            return f'文件已创建: {path}\n'
        elif command == 'str_replace':
            return f'文件已修改: {path}\n替换完成\n'
        else:
            return f'未知命令: {command}\n'

    def get_parameters(self) -> dict[str, Any]:
        return {
            'type': 'object',
            'properties': {
                'command': {
                    'type': 'string',
                    'enum': ['view', 'create', 'str_replace'],
                    'description': '文件操作类型',
                },
                'path': {'type': 'string', 'description': '文件路径'},
            },
            'required': ['command', 'path'],
        }


class BrowserTool(Tool):
    """浏览器工具"""

    def __init__(self):
        super().__init__(
            name='browser', description='浏览网页，支持导航、点击、填表等操作'
        )

    def execute(self, action: str, **kwargs) -> str:
        """执行浏览器操作（模拟）"""
        print(f'🔧 [BrowserTool] {action}: {kwargs}')

        if action == 'goto':
            url = kwargs.get('url', '')
            return f'已导航到: {url}\n页面加载完成\n'
        elif action == 'click':
            element = kwargs.get('element', '')
            return f'已点击元素: {element}\n'
        else:
            return f'浏览器操作: {action} 执行完成\n'

    def get_parameters(self) -> dict[str, Any]:
        return {
            'type': 'object',
            'properties': {
                'action': {'type': 'string', 'description': '浏览器操作类型'}
            },
            'required': ['action'],
        }


# ==================== 5. 插件系统 ====================


class PluginRequirement(ABC):
    """插件需求基类"""

    @abstractmethod
    def get_name(self) -> str:
        """获取插件名称"""
        pass

    @abstractmethod
    def install(self) -> bool:
        """安装插件"""
        pass


class JupyterRequirement(PluginRequirement):
    """Jupyter插件需求 - 提供Python代码执行能力"""

    def get_name(self) -> str:
        return 'jupyter'

    def install(self) -> bool:
        print('🔌 安装Jupyter插件...')
        return True


class AgentSkillsRequirement(PluginRequirement):
    """Agent技能插件需求 - 提供预定义的技能函数"""

    def get_name(self) -> str:
        return 'agent_skills'

    def install(self) -> bool:
        print('🔌 安装Agent技能插件...')
        return True


# ==================== 6. 记忆系统 ====================


class ConversationMemory:
    """
    对话记忆系统 - 管理Agent的记忆和上下文

    主要功能：
    1. 存储对话历史
    2. 管理上下文窗口
    3. 压缩长对话
    4. 检索相关信息
    """

    def __init__(self, max_tokens: int = 8000):
        self.max_tokens = max_tokens
        self.conversations: list[dict[str, Any]] = []
        self.compressed_history: list[str] = []

    def add_conversation(self, role: str, content: str):
        """添加对话"""
        conversation = {'role': role, 'content': content, 'timestamp': time.time()}
        self.conversations.append(conversation)
        print(f'🧠 记忆更新: {role} - {content[:50]}...')

    def get_recent_conversations(self, count: int = 10) -> list[dict[str, Any]]:
        """获取最近的对话"""
        return self.conversations[-count:]

    def compress_history(self):
        """压缩历史记录"""
        if len(self.conversations) > 20:
            # 简化的压缩逻辑
            old_conversations = self.conversations[:-10]
            summary = f'历史对话摘要: 共{len(old_conversations)}条对话'
            self.compressed_history.append(summary)
            self.conversations = self.conversations[-10:]
            print('🗜️  记忆压缩: 保留最近10条对话')


# ==================== 7. 提示管理 ====================


class PromptManager:
    """
    提示管理器 - 管理Agent的系统提示和用户提示

    主要功能：
    1. 加载系统提示模板
    2. 动态生成提示
    3. 管理工具描述
    4. 处理多模态内容
    """

    def __init__(self, system_prompt: str = ''):
        self.system_prompt = system_prompt or self._get_default_system_prompt()
        self.tool_descriptions: list[str] = []

    def _get_default_system_prompt(self) -> str:
        """获取默认系统提示"""
        return """你是OpenHands，一个强大的AI助手，能够：

1. 执行bash命令来操作文件系统
2. 编辑和创建文件
3. 浏览网页获取信息
4. 运行Python代码解决问题
5. 与用户进行自然对话

请根据用户的需求，选择合适的工具来完成任务。
在执行操作前，请先思考并说明你的计划。"""

    def get_system_message(self) -> str:
        """获取完整的系统消息"""
        message = self.system_prompt

        if self.tool_descriptions:
            message += '\n\n可用工具:\n' + '\n'.join(self.tool_descriptions)

        return message

    def add_tool_description(self, tool: Tool):
        """添加工具描述"""
        desc = f'- {tool.name}: {tool.description}'
        self.tool_descriptions.append(desc)
        print(f'📋 添加工具描述: {tool.name}')


# ==================== 8. Agent基类 ====================


class Agent(ABC):
    """
    Agent基类 - 所有Agent的抽象基类

    定义了Agent的基本接口和生命周期：
    1. 初始化配置和工具
    2. 接收任务和状态
    3. 制定决策和执行动作
    4. 处理观察和更新状态
    5. 管理记忆和上下文
    """

    # 类级别的注册表
    _registry: dict[str, type['Agent']] = {}

    def __init__(self, config: dict[str, Any]):
        self.config = config
        self.tools: list[Tool] = []
        self.memory = ConversationMemory()
        self.prompt_manager = PromptManager()
        self._complete = False

        # 初始化工具
        self._initialize_tools()

        print(f'🤖 Agent初始化完成: {self.__class__.__name__}')

    def _initialize_tools(self):
        """初始化工具集"""
        self.tools = [BashTool(), FileEditTool(), BrowserTool()]

        # 添加工具描述到提示管理器
        for tool in self.tools:
            self.prompt_manager.add_tool_description(tool)

    @abstractmethod
    def step(self, state: State) -> Action:
        """
        执行一步决策 - Agent的核心方法

        根据当前状态决定下一步要执行的动作
        """
        pass

    def is_complete(self) -> bool:
        """检查Agent是否完成任务"""
        return self._complete

    def reset(self):
        """重置Agent状态"""
        self._complete = False
        self.memory = ConversationMemory()
        print(f'🔄 Agent重置: {self.__class__.__name__}')

    @classmethod
    def register(cls, name: str, agent_class: type['Agent']):
        """注册Agent类"""
        cls._registry[name] = agent_class
        print(f'📝 注册Agent: {name} -> {agent_class.__name__}')

    @classmethod
    def get_agent_class(cls, name: str) -> type['Agent']:
        """获取Agent类"""
        if name not in cls._registry:
            raise ValueError(f"Agent '{name}' 未注册")
        return cls._registry[name]

    @classmethod
    def list_agents(cls) -> list[str]:
        """列出所有注册的Agent"""
        return list(cls._registry.keys())


# ==================== 9. 具体Agent实现 ====================


class DummyAgent(Agent):
    """
    虚拟Agent - 用于测试和演示

    这个Agent会立即完成任务，主要用于：
    1. 系统测试
    2. 接口验证
    3. 学习演示
    """

    def step(self, state: State) -> Action:
        """简单地返回完成动作"""
        print('🎭 DummyAgent: 立即完成任务')
        self._complete = True
        return AgentFinishAction(outputs={'message': '任务已完成'})


class CodeActAgent(Agent):
    """
    CodeAct Agent - OpenHands的核心Agent实现

    基于CodeAct理念，通过代码执行来完成任务：
    1. 分析用户需求
    2. 制定执行计划
    3. 选择合适的工具
    4. 执行代码或命令
    5. 处理结果和反馈
    """

    def __init__(self, config: dict[str, Any]):
        super().__init__(config)
        self.pending_actions: deque[Action] = deque()
        self.max_iterations = config.get('max_iterations', 50)

        print('🎯 CodeActAgent初始化完成')

    def step(self, state: State) -> Action:
        """
        CodeAct Agent的核心决策逻辑

        步骤：
        1. 分析当前状态
        2. 理解用户意图
        3. 选择合适的动作
        4. 生成具体的执行计划
        """

        # 检查是否超过最大迭代次数
        if state.iteration >= self.max_iterations:
            print('⏰ 达到最大迭代次数，结束任务')
            self._complete = True
            return AgentFinishAction(outputs={'reason': '达到最大迭代次数'})

        # 获取用户意图
        user_intent = state.get_current_user_intent()
        print(f'🎯 分析用户意图: {user_intent}')

        # 获取最后的观察结果
        last_observation = state.get_last_observation()

        # 简化的决策逻辑
        action = self._make_decision(user_intent, last_observation, state)

        # 更新记忆
        self.memory.add_conversation(
            'assistant', f'执行动作: {action.__class__.__name__}'
        )

        return action

    def _make_decision(
        self, user_intent: str, last_observation: Optional[Observation], state: State
    ) -> Action:
        """制定决策"""

        # 简化的决策树
        if '文件' in user_intent or '代码' in user_intent:
            return self._handle_file_task(user_intent)
        elif '命令' in user_intent or '运行' in user_intent:
            return self._handle_command_task(user_intent)
        elif '网页' in user_intent or '浏览' in user_intent:
            return self._handle_browse_task(user_intent)
        elif '完成' in user_intent or '结束' in user_intent:
            self._complete = True
            return AgentFinishAction(outputs={'message': '任务完成'})
        else:
            return MessageAction(
                content=f'我理解您想要: {user_intent}。让我来帮您处理这个任务。',
                thought='分析用户需求并准备执行',
            )

    def _handle_file_task(self, intent: str) -> Action:
        """处理文件相关任务"""
        if '查看' in intent:
            return FileEditAction(
                path='example.py', content='', thought='用户想查看文件，我来帮助查看'
            )
        elif '创建' in intent:
            return FileEditAction(
                path='new_file.py',
                content="# 新创建的文件\nprint('Hello, World!')",
                thought='用户想创建文件，我来创建一个示例文件',
            )
        else:
            return MessageAction(content='请告诉我您想对文件进行什么操作？')

    def _handle_command_task(self, intent: str) -> Action:
        """处理命令相关任务"""
        return CmdRunAction(
            command='ls -la', thought='用户想执行命令，我先查看当前目录'
        )

    def _handle_browse_task(self, intent: str) -> Action:
        """处理浏览相关任务"""
        return BrowseAction(
            url='https://example.com', thought='用户想浏览网页，我来帮助访问'
        )


# ==================== 10. Agent控制器 ====================


class AgentController:
    """
    Agent控制器 - 管理Agent的生命周期和执行流程

    主要功能：
    1. 创建和管理Agent实例
    2. 控制执行循环
    3. 处理事件流
    4. 管理状态转换
    5. 错误处理和恢复
    """

    def __init__(self, agent: Agent):
        self.agent = agent
        self.state = State()
        self.running = False

    def start_task(self, user_message: str) -> list[Event]:
        """开始执行任务"""
        print(f'🚀 开始任务: {user_message}')

        # 添加用户消息到状态
        user_action = MessageAction(content=user_message, source=EventSource.USER)
        self.state.add_event(user_action)

        # 执行主循环
        return self._run_loop()

    def _run_loop(self) -> list[Event]:
        """主执行循环"""
        self.running = True
        events = []

        while self.running and not self.agent.is_complete():
            try:
                # Agent决策
                action = self.agent.step(self.state)
                self.state.add_event(action)
                events.append(action)

                # 模拟环境执行
                observation = self._execute_action(action)
                if observation:
                    self.state.add_event(observation)
                    events.append(observation)

                # 更新迭代计数
                self.state.iteration += 1

                # 检查完成条件
                if isinstance(action, AgentFinishAction):
                    print('✅ 任务完成')
                    break

                # 防止无限循环
                if self.state.iteration > 100:
                    print('⚠️  达到最大迭代次数，强制停止')
                    break

                # 短暂延迟
                time.sleep(0.1)

            except Exception as e:
                print(f'❌ 执行错误: {e}')
                error_obs = Observation(
                    content=f'错误: {e}', source=EventSource.ENVIRONMENT
                )
                self.state.add_event(error_obs)
                events.append(error_obs)
                break

        self.running = False
        return events

    def _execute_action(self, action: Action) -> Optional[Observation]:
        """执行动作并返回观察结果"""

        if isinstance(action, MessageAction):
            # 消息动作不需要环境执行
            return None

        elif isinstance(action, CmdRunAction):
            # 执行命令
            bash_tool = BashTool()
            result = bash_tool.execute(action.command)
            return Observation(content=result, source=EventSource.ENVIRONMENT)

        elif isinstance(action, FileEditAction):
            # 执行文件操作
            file_tool = FileEditTool()
            result = file_tool.execute('view', action.path)
            return Observation(content=result, source=EventSource.ENVIRONMENT)

        elif isinstance(action, BrowseAction):
            # 执行浏览操作
            browser_tool = BrowserTool()
            result = browser_tool.execute('goto', url=action.url)
            return Observation(content=result, source=EventSource.ENVIRONMENT)

        elif isinstance(action, AgentFinishAction):
            # 完成动作
            return Observation(content='任务已完成', source=EventSource.ENVIRONMENT)

        else:
            return Observation(
                content=f'未知动作类型: {type(action)}', source=EventSource.ENVIRONMENT
            )


# ==================== 11. 学习演示函数 ====================


def demonstrate_agent_module():
    """演示Agent模块的核心功能"""

    print('=' * 60)
    print('🤖 OpenHands Agent模块学习演示')
    print('=' * 60)

    # 1. 事件系统演示
    print('\n1️⃣  事件系统演示')
    print('-' * 30)

    # 创建各种事件
    message_action = MessageAction(content='你好，我需要帮助', source=EventSource.USER)
    cmd_action = CmdRunAction(command='ls -la', thought='查看当前目录')
    observation = Observation(content='命令执行成功', source=EventSource.ENVIRONMENT)

    # 2. 状态管理演示
    print('\n2️⃣  状态管理演示')
    print('-' * 30)

    state = State()
    state.add_event(message_action)
    state.add_event(cmd_action)
    state.add_event(observation)

    print(f'当前用户意图: {state.get_current_user_intent()}')
    print(f'最后动作: {state.get_last_action().__class__.__name__}')
    print(f'最后观察: {state.get_last_observation().content}')

    # 3. 工具系统演示
    print('\n3️⃣  工具系统演示')
    print('-' * 30)

    bash_tool = BashTool()
    file_tool = FileEditTool()
    BrowserTool()

    print('执行bash命令:')
    result = bash_tool.execute('ls -la')
    print(f'结果: {result}')

    print('执行文件操作:')
    result = file_tool.execute('view', 'example.py')
    print(f'结果: {result}')

    # 4. Agent注册演示
    print('\n4️⃣  Agent注册演示')
    print('-' * 30)

    Agent.register('dummy', DummyAgent)
    Agent.register('codeact', CodeActAgent)

    print(f'已注册的Agent: {Agent.list_agents()}')

    # 5. DummyAgent演示
    print('\n5️⃣  DummyAgent演示')
    print('-' * 30)

    dummy_config = {'name': 'dummy_test'}
    dummy_agent = DummyAgent(dummy_config)

    test_state = State()
    action = dummy_agent.step(test_state)
    print(f'DummyAgent动作: {action.__class__.__name__}')
    print(f'是否完成: {dummy_agent.is_complete()}')

    # 6. CodeActAgent演示
    print('\n6️⃣  CodeActAgent演示')
    print('-' * 30)

    codeact_config = {'max_iterations': 10}
    codeact_agent = CodeActAgent(codeact_config)

    # 创建测试状态
    test_state = State()
    user_msg = MessageAction(
        content='请帮我查看当前目录的文件', source=EventSource.USER
    )
    test_state.add_event(user_msg)

    # 执行几步
    for i in range(3):
        action = codeact_agent.step(test_state)
        test_state.add_event(action)
        print(f'第{i + 1}步动作: {action.__class__.__name__}')

        if isinstance(action, AgentFinishAction):
            break

    # 7. Agent控制器演示
    print('\n7️⃣  Agent控制器演示')
    print('-' * 30)

    # 创建新的CodeActAgent用于完整演示
    demo_agent = CodeActAgent({'max_iterations': 5})
    controller = AgentController(demo_agent)

    # 执行完整任务
    events = controller.start_task('请帮我创建一个Python文件')

    print(f'任务执行完成，共产生{len(events)}个事件:')
    for i, event in enumerate(events):
        print(
            f'  {i + 1}. {event.__class__.__name__}: {getattr(event, "content", getattr(event, "command", ""))[:50]}...'
        )

    # 8. 记忆系统演示
    print('\n8️⃣  记忆系统演示')
    print('-' * 30)

    memory = ConversationMemory()
    memory.add_conversation('user', '你好，我需要帮助')
    memory.add_conversation('assistant', '我很乐意帮助您')
    memory.add_conversation('user', '请帮我创建一个文件')
    memory.add_conversation('assistant', '好的，我来帮您创建文件')

    recent = memory.get_recent_conversations(2)
    print(f'最近2条对话: {[conv["content"] for conv in recent]}')

    # 9. 提示管理演示
    print('\n9️⃣  提示管理演示')
    print('-' * 30)

    prompt_manager = PromptManager()
    prompt_manager.add_tool_description(bash_tool)
    prompt_manager.add_tool_description(file_tool)

    system_message = prompt_manager.get_system_message()
    print(f'系统消息长度: {len(system_message)} 字符')
    print(f'系统消息预览: {system_message[:200]}...')

    print('\n' + '=' * 60)
    print('✅ Agent模块学习演示完成！')
    print('=' * 60)

    print('\n🤖 Agent模块核心职责总结:')
    print('1. 任务执行 - 根据用户需求制定和执行计划')
    print('2. 环境交互 - 通过工具与文件系统、网络等交互')
    print('3. 决策制定 - 基于当前状态选择最佳行动方案')
    print('4. 状态管理 - 维护执行历史和上下文信息')
    print('5. 事件处理 - 处理Action和Observation的事件流')
    print('6. 工具使用 - 集成和管理各种功能工具')
    print('7. 记忆管理 - 维护对话历史和长期记忆')
    print('8. 插件系统 - 支持功能扩展和模块化')


if __name__ == '__main__':
    demonstrate_agent_module()
