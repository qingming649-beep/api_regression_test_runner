import argparse
import sys
import os
from datetime import datetime
from typing import List, Dict, Any

from config_reader import ConfigReader
from request_executor import RequestExecutor
from assertion_checker import AssertionChecker
from report_generator import ReportGenerator


class APIRegressionTestRunner:
    def __init__(self, config_path: str = None, output_dir: str = 'reports', timeout: int = 30):
        self.config_path = config_path
        self.output_dir = output_dir
        self.timeout = timeout
        
        self.config_reader = ConfigReader(config_path)
        self.request_executor = RequestExecutor(timeout=timeout)
        self.assertion_checker = AssertionChecker()
        self.report_generator = ReportGenerator(output_dir=output_dir)

    def run(self, test_names: List[str] = None) -> int:
        print('=' * 60)
        print('API 回归测试运行器')
        print('=' * 60)
        
        start_time = datetime.now()
        print(f'\n开始执行测试: {start_time.strftime("%Y-%m-%d %H:%M:%S")}')
        
        try:
            print('读取配置文件...')
            test_cases = self.config_reader.read_config()
            global_config = self.config_reader.get_global_config()
            print(f'共加载 {len(test_cases)} 个测试用例')
            
            if test_names:
                test_cases = [tc for tc in test_cases if tc.get('name', '') in test_names]
                if not test_cases:
                    print(f'错误: 未找到指定的测试用例: {test_names}')
                    return 1
                print(f'筛选后执行 {len(test_cases)} 个测试用例')
            
            test_results = []
            passed_count = 0
            failed_count = 0
            
            for index, test_case in enumerate(test_cases):
                test_name = test_case.get('name', f'测试用例 {index + 1}')
                print(f'\n[{index + 1}/{len(test_cases)}] 执行: {test_name}')
                
                result = self._run_single_test(test_case, global_config, index + 1)
                test_results.append(result)
                
                if result.get('passed'):
                    passed_count += 1
                    print(f'  [PASS] 测试通过')
                else:
                    failed_count += 1
                    print(f'  [FAIL] 测试失败')
                    for assertion in result.get('assertions', []):
                        if not assertion.get('passed'):
                            print(f'         - {assertion.get("message")}')
            
            end_time = datetime.now()
            execution_time = (end_time - start_time).total_seconds()
            
            print('\n' + '=' * 60)
            print('测试执行完成')
            print('=' * 60)
            print(f'  总用例数: {len(test_cases)}')
            print(f'  通过: {passed_count}')
            print(f'  失败: {failed_count}')
            print(f'  成功率: {passed_count/len(test_cases)*100:.2f}%' if test_cases else '  成功率: 0%')
            print(f'  执行时间: {execution_time:.2f} 秒')
            
            print('\n生成报告...')
            report_paths = self.report_generator.generate(test_results, start_time, end_time)
            print(f'  JSON报告: {report_paths["json"]}')
            print(f'  HTML报告: {report_paths["html"]}')
            
            return 0 if failed_count == 0 else 1
            
        except Exception as e:
            print(f'\n错误: {e}')
            import traceback
            traceback.print_exc()
            return 1

    def _run_single_test(self, test_case: Dict[str, Any], global_config: Dict[str, Any], test_number: int) -> Dict[str, Any]:
        method = test_case.get('method', 'GET')
        url = test_case.get('url', '')
        
        response = self.request_executor.execute(test_case, global_config)
        
        all_passed, assertions = self.assertion_checker.check(test_case, response)
        
        assertion_dicts = []
        for assertion in assertions:
            assertion_dicts.append({
                'passed': assertion.passed,
                'message': assertion.message,
                'actual': assertion.actual,
                'expected': assertion.expected
            })
        
        result = {
            'test_number': test_number,
            'test_case': test_case,
            'passed': all_passed,
            'response_time': response.get('response_time', 0),
            'status_code': response.get('status_code'),
            'assertions': assertion_dicts,
            'response_headers': response.get('headers'),
            'response_body': response.get('body'),
            'raw_response': response.get('raw_body')
        }
        
        if not response.get('success'):
            result['error'] = response.get('error')
        
        return result

    def list_tests(self):
        try:
            test_cases = self.config_reader.read_config()
            print('可用的测试用例:')
            print('-' * 60)
            for index, test_case in enumerate(test_cases):
                name = test_case.get('name', f'未命名-{index}')
                method = test_case.get('method', 'GET')
                url = test_case.get('url', '')
                desc = test_case.get('description', '')
                print(f'  [{index + 1}] {name}')
                print(f'      {method} {url}')
                if desc:
                    print(f'      描述: {desc}')
                print()
        except Exception as e:
            print(f'错误: {e}')


def main():
    parser = argparse.ArgumentParser(
        description='API 回归测试运行器 - 批量执行接口测试并生成报告',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
示例:
  python main.py                    # 执行所有测试用例
  python main.py -c tests/my.json   # 使用指定配置文件
  python main.py -n "获取用户列表"   # 执行指定测试用例
  python main.py --list              # 列出所有可用测试用例
  python main.py -t 60               # 设置超时时间为60秒
  python main.py -o ./output         # 指定报告输出目录
        '''
    )
    
    parser.add_argument('-c', '--config', 
                        help='配置文件路径 (默认: tests/api_cases.json)')
    parser.add_argument('-o', '--output', default='reports',
                        help='报告输出目录 (默认: reports)')
    parser.add_argument('-t', '--timeout', type=int, default=30,
                        help='请求超时时间(秒) (默认: 30)')
    parser.add_argument('-n', '--names', nargs='+',
                        help='指定要执行的测试用例名称')
    parser.add_argument('--list', action='store_true',
                        help='列出所有可用的测试用例')
    
    args = parser.parse_args()
    
    runner = APIRegressionTestRunner(
        config_path=args.config,
        output_dir=args.output,
        timeout=args.timeout
    )
    
    if args.list:
        runner.list_tests()
        sys.exit(0)
    
    exit_code = runner.run(test_names=args.names)
    sys.exit(exit_code)


if __name__ == '__main__':
    main()
