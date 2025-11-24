"""
Deepseek代码生成系统测试脚本

这个脚本用于测试Deepseek + OpenHands的集成系统
"""

import os
import sys
import time

from deepseek_code_generator import DeepseekCodeGenerationSystem
from deepseek_config import setup_environment


def test_basic_functionality():
    """测试基本功能"""

    print('🧪 基本功能测试')
    print('-' * 30)

    # 获取API密钥
    api_key = os.getenv('DEEPSEEK_API_KEY', 'test_key')

    # 创建系统
    system = DeepseekCodeGenerationSystem(api_key=api_key, model='deepseek-coder')

    try:
        # 测试简单的代码生成
        test_requirements = [
            '创建一个打印Hello World的函数',
            '写一个计算两个数字相加的函数',
            '实现一个简单的列表排序函数',
        ]

        results = []

        for i, requirement in enumerate(test_requirements, 1):
            print(f'\n测试 {i}: {requirement}')
            print(f'{"=" * 50}')

            start_time = time.time()
            result = system.generate_and_execute(requirement, auto_execute=True)
            end_time = time.time()

            results.append(
                {
                    'requirement': requirement,
                    'success': result['success'],
                    'has_code': result['generation']['has_code'],
                    'execution_success': result['execution']['success']
                    if result['execution']
                    else False,
                    'duration': end_time - start_time,
                }
            )

            print(f'⏱️  耗时: {end_time - start_time:.2f}秒')
            print('✅ 测试完成\n')

        # 显示测试摘要
        print('\n📊 测试摘要')
        print('=' * 50)

        total_tests = len(results)
        successful_generations = sum(1 for r in results if r['has_code'])
        successful_executions = sum(1 for r in results if r['execution_success'])
        avg_duration = sum(r['duration'] for r in results) / total_tests

        print(f'总测试数: {total_tests}')
        print(f'代码生成成功: {successful_generations}/{total_tests}')
        print(f'代码执行成功: {successful_executions}/{total_tests}')
        print(f'平均耗时: {avg_duration:.2f}秒')

        # 显示LLM统计
        llm_stats = system.agent.get_conversation_summary()['llm_stats']
        print('\nLLM统计:')
        print(f'  请求次数: {llm_stats["requests"]}')
        print(f'  总令牌数: {llm_stats["total_tokens"]}')
        print(f'  使用模型: {llm_stats["model"]}')

        return (
            successful_generations == total_tests
            and successful_executions >= total_tests // 2
        )

    finally:
        system.cleanup()


def test_error_handling():
    """测试错误处理"""

    print('\n🛡️  错误处理测试')
    print('-' * 30)

    # 使用无效API密钥测试
    system = DeepseekCodeGenerationSystem(api_key='invalid_key', model='deepseek-coder')

    try:
        # 测试API错误处理
        result = system.generate_and_execute('创建一个测试函数', auto_execute=False)

        if result['generation']['has_code']:
            print('✅ 错误处理正常 - 使用了模拟响应')
            return True
        else:
            print('❌ 错误处理失败')
            return False

    except Exception as e:
        print(f'❌ 异常处理失败: {e}')
        return False
    finally:
        system.cleanup()


def test_code_execution():
    """测试代码执行功能"""

    print('\n⚡ 代码执行测试')
    print('-' * 30)

    api_key = os.getenv('DEEPSEEK_API_KEY', 'test_key')
    system = DeepseekCodeGenerationSystem(api_key=api_key)

    try:
        # 测试直接代码执行
        test_code = '''
def test_function():
    """测试函数"""
    result = 2 + 2
    print(f"计算结果: {result}")
    return result

if __name__ == "__main__":
    result = test_function()
    print(f"函数返回值: {result}")
'''

        execution_result = system.runtime.execute_python(test_code, 'test_execution.py')

        if execution_result['success']:
            print('✅ 代码执行成功')
            print(f'输出: {execution_result["stdout"]}')
            return True
        else:
            print('❌ 代码执行失败')
            print(f'错误: {execution_result["stderr"]}')
            return False

    finally:
        system.cleanup()


def run_comprehensive_test():
    """运行综合测试"""

    print('🚀 Deepseek代码生成系统 - 综合测试')
    print('=' * 60)

    # 环境检查
    print('\n1️⃣  环境检查')
    env_ok = setup_environment()

    if not env_ok:
        print('⚠️  环境检查失败，某些功能可能不可用')

    # 运行测试
    test_results = {}

    try:
        # 基本功能测试
        print('\n2️⃣  基本功能测试')
        test_results['basic'] = test_basic_functionality()

        # 错误处理测试
        print('\n3️⃣  错误处理测试')
        test_results['error_handling'] = test_error_handling()

        # 代码执行测试
        print('\n4️⃣  代码执行测试')
        test_results['execution'] = test_code_execution()

    except Exception as e:
        print(f'❌ 测试过程中发生异常: {e}')
        test_results['exception'] = str(e)

    # 显示最终结果
    print('\n📋 最终测试结果')
    print('=' * 60)

    passed_tests = sum(1 for result in test_results.values() if result is True)
    total_tests = len([k for k in test_results.keys() if k != 'exception'])

    for test_name, result in test_results.items():
        if test_name == 'exception':
            continue
        status = '✅ 通过' if result else '❌ 失败'
        print(f'{test_name.replace("_", " ").title()}: {status}')

    if 'exception' in test_results:
        print(f'异常信息: {test_results["exception"]}')

    print(f'\n总体结果: {passed_tests}/{total_tests} 测试通过')

    if passed_tests == total_tests:
        print('🎉 所有测试通过！系统运行正常')
        return True
    else:
        print('⚠️  部分测试失败，请检查配置和环境')
        return False


def interactive_test():
    """交互式测试"""

    print('\n🎮 交互式测试模式')
    print('你可以输入任何代码需求来测试系统')

    api_key = os.getenv('DEEPSEEK_API_KEY', 'test_key')
    system = DeepseekCodeGenerationSystem(api_key=api_key)

    try:
        system.interactive_mode()
    finally:
        system.cleanup()


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--interactive':
        interactive_test()
    else:
        success = run_comprehensive_test()

        if success:
            print('\n🎯 测试完成！你可以开始使用Deepseek代码生成系统了')
            print('💡 运行交互模式: python test_deepseek_system.py --interactive')
        else:
            print('\n🔧 请根据测试结果修复问题后重新测试')
            sys.exit(1)
