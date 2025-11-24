# Deepseek + OpenHands 代码生成系统

这是一个集成了Deepseek API与OpenHands核心模块（LLM、Agent、Runtime）的完整代码生成系统。

## 🌟 系统特性

### 核心功能
- **智能代码生成**: 使用Deepseek API进行高质量代码生成
- **自动执行**: 生成的代码可以自动在安全环境中执行
- **交互式体验**: 支持对话式的代码生成和调试
- **模块化设计**: 清晰分离LLM、Agent和Runtime职责

### 技术架构
```
用户需求 → Deepseek LLM → Code Agent → Runtime执行 → 结果反馈
    ↑                                                      ↓
    └─────────────── 对话历史和上下文管理 ←──────────────────┘
```

## 📦 文件结构

```
OpenHands/
├── deepseek_code_generator.py     # 主要的代码生成系统
├── deepseek_config.py             # 配置管理和工具函数
├── test_deepseek_system.py        # 测试脚本
├── deepseek_minimal_example.py    # 最小使用示例
├── .env.example                   # 配置文件示例
└── Deepseek_代码生成系统_README.md # 本文档
```

## 🚀 快速开始

### 1. 环境准备

```bash
# 安装依赖
pip install requests

# 设置API密钥
export DEEPSEEK_API_KEY="your_deepseek_api_key_here"
```

### 2. 基本使用

```python
from deepseek_code_generator import DeepseekCodeGenerationSystem

# 创建系统
system = DeepseekCodeGenerationSystem(
    api_key="your_api_key",
    model="deepseek-coder"  # 或 "deepseek-chat"
)

# 生成并执行代码
result = system.generate_and_execute("创建一个计算斐波那契数列的函数")

# 查看结果
print("生成的代码:", result['generation']['code'])
print("执行结果:", result['execution']['stdout'])

# 清理资源
system.cleanup()
```

### 3. 交互模式

```bash
# 运行交互模式
python deepseek_code_generator.py

# 或者通过测试脚本
python test_deepseek_system.py --interactive
```

## 🔧 配置选项

### 环境变量

| 变量名 | 描述 | 默认值 |
|--------|------|--------|
| `DEEPSEEK_API_KEY` | Deepseek API密钥 | 必需 |
| `DEEPSEEK_MODEL` | 使用的模型 | `deepseek-coder` |
| `DEEPSEEK_BASE_URL` | API基础URL | `https://api.deepseek.com/v1` |
| `DEEPSEEK_TEMPERATURE` | 生成温度 | `0.1` |
| `DEEPSEEK_MAX_TOKENS` | 最大令牌数 | `4000` |

### 支持的模型

| 模型名 | 描述 | 适用场景 | 推荐温度 |
|--------|------|----------|----------|
| `deepseek-coder` | 专业代码生成模型 | 代码生成、优化、解释 | 0.1 |
| `deepseek-chat` | 通用对话模型 | 通用对话、文本生成 | 0.7 |

## 🧪 测试系统

### 运行完整测试

```bash
python test_deepseek_system.py
```

测试包括：
- ✅ 基本功能测试
- ✅ 错误处理测试
- ✅ 代码执行测试
- ✅ 环境配置检查

### 检查环境配置

```bash
python deepseek_config.py
```

## 📚 详细使用指南

### 1. 系统组件详解

#### DeepseekLLM
- 负责与Deepseek API通信
- 处理请求重试和错误恢复
- 收集使用统计和指标

#### CodeGeneratorAgent
- 管理对话历史和上下文
- 从LLM响应中提取代码
- 协调代码生成和执行流程

#### SimpleRuntime
- 提供安全的代码执行环境
- 支持Python代码和Bash命令
- 管理工作目录和文件操作

### 2. 高级功能

#### 对话历史管理
```python
# 系统自动维护对话历史
system = DeepseekCodeGenerationSystem(api_key="your_key")

# 多轮对话
result1 = system.generate_and_execute("创建一个排序函数")
result2 = system.generate_and_execute("为上面的函数添加单元测试")
result3 = system.generate_and_execute("优化函数性能")
```

#### 自定义执行环境
```python
from deepseek_code_generator import SimpleRuntime

# 创建自定义工作目录
runtime = SimpleRuntime(work_dir="/path/to/custom/dir")

# 执行代码
result = runtime.execute_python(code, "my_script.py")
```

#### 批量代码生成
```python
tasks = [
    "创建一个数据结构类",
    "实现搜索算法",
    "添加错误处理"
]

results = []
for task in tasks:
    result = system.generate_and_execute(task)
    results.append(result)
```

### 3. 错误处理

系统提供多层错误处理：

1. **API级别**: 自动重试、降级到模拟模式
2. **代码级别**: 语法检查、执行超时保护
3. **系统级别**: 资源清理、异常恢复

```python
try:
    result = system.generate_and_execute("复杂的代码需求")
    if not result['success']:
        print("生成失败:", result.get('error', '未知错误'))
except Exception as e:
    print("系统异常:", e)
finally:
    system.cleanup()  # 确保资源清理
```

## 🎯 使用场景

### 1. 学习编程
```python
# 学习数据结构
system.generate_and_execute("实现一个二叉树类，包含插入和搜索方法")

# 学习算法
system.generate_and_execute("实现快速排序算法并添加详细注释")
```

### 2. 原型开发
```python
# 快速原型
system.generate_and_execute("创建一个简单的Web API服务器")

# 数据处理
system.generate_and_execute("读取CSV文件并生成统计报告")
```

### 3. 代码辅助
```python
# 代码优化
system.generate_and_execute("优化这个函数的性能: [粘贴你的代码]")

# 添加功能
system.generate_and_execute("为现有类添加序列化功能")
```

## 🔍 性能监控

### 查看使用统计
```python
# 获取详细统计
summary = system.agent.get_conversation_summary()

print(f"对话轮数: {summary['total_exchanges']}")
print(f"API请求: {summary['llm_stats']['requests']}")
print(f"总令牌: {summary['llm_stats']['total_tokens']}")
print(f"生成文件: {len(summary['files'])}")
```

### 性能优化建议

1. **合理设置温度**: 代码生成用0.1，创意任务用0.7
2. **控制上下文长度**: 定期清理对话历史
3. **批量处理**: 相关任务一起处理以利用上下文
4. **缓存结果**: 相似需求可以复用之前的结果

## 🛡️ 安全考虑

### 代码执行安全
- 代码在隔离的临时目录中执行
- 设置执行超时限制（30秒）
- 自动清理临时文件和目录

### API安全
- API密钥通过环境变量管理
- 支持请求频率限制
- 错误信息不包含敏感信息

### 最佳实践
```python
# 1. 使用环境变量存储API密钥
os.environ['DEEPSEEK_API_KEY'] = 'your_key'

# 2. 及时清理资源
try:
    # 使用系统
    pass
finally:
    system.cleanup()

# 3. 验证生成的代码
if result['generation']['has_code']:
    print("请检查生成的代码:", result['generation']['code'])
```

## 🐛 故障排除

### 常见问题

1. **API密钥错误**
   ```
   ❌ API调用失败: 401 - Unauthorized
   ```
   解决：检查DEEPSEEK_API_KEY环境变量

2. **网络连接问题**
   ```
   ❌ API调用异常: Connection timeout
   ```
   解决：检查网络连接，系统会自动降级到模拟模式

3. **代码执行失败**
   ```
   ❌ 代码执行失败: SyntaxError
   ```
   解决：检查生成的代码，可能需要调整提示词

4. **依赖缺失**
   ```
   ❌ requests 未安装
   ```
   解决：运行 `pip install requests`

### 调试模式

```python
# 启用详细日志
import logging
logging.basicConfig(level=logging.DEBUG)

# 查看生成的代码
result = system.generate_and_execute("your_requirement", auto_execute=False)
print("生成的代码:")
print(result['generation']['code'])
```

## 🤝 贡献指南

欢迎贡献代码和建议！

### 开发环境设置
```bash
git clone <repository>
cd OpenHands
pip install -r requirements.txt
export DEEPSEEK_API_KEY="your_key"
python test_deepseek_system.py
```

### 提交规范
- 代码需要通过所有测试
- 添加适当的注释和文档
- 遵循现有的代码风格

## 📄 许可证

本项目遵循OpenHands项目的许可证条款。

## 🙏 致谢

- [Deepseek](https://www.deepseek.com/) - 提供强大的代码生成API
- [OpenHands](https://github.com/All-Hands-AI/OpenHands) - 提供核心架构和模块

---

**享受AI辅助编程的乐趣！** 🎉

如果你有任何问题或建议，请随时提出issue或联系我们。
