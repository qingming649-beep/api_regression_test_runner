import os
import sys
import json
import time
from datetime import datetime


MOCK_HOST = 'localhost'
MOCK_PORT = 8080


class TestFailedError(Exception):
    pass


def run_test_suite(config_path: str, mock_server_url: str, output_dir: str) -> dict:
    os.environ['MOCK_SERVER_URL'] = mock_server_url
    
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    
    from main import APIRegressionTestRunner
    
    runner = APIRegressionTestRunner(
        config_path=config_path,
        output_dir=output_dir,
        timeout=30
    )
    
    start_time = datetime.now()
    test_cases = runner.config_reader.read_config()
    
    test_results = []
    global_config = runner.config_reader.get_global_config()
    
    for index, test_case in enumerate(test_cases):
        result = runner._run_single_test(test_case, global_config, index + 1)
        test_results.append(result)
    
    end_time = datetime.now()
    report_paths = runner.report_generator.generate(test_results, start_time, end_time)
    
    with open(report_paths['json'], 'r', encoding='utf-8') as f:
        report = json.load(f)
    
    return report


def assert_equal(actual, expected, message: str = ""):
    if actual != expected:
        raise TestFailedError(f"{message}\n  期望: {expected}\n  实际: {actual}")


def assert_greater_than(actual, expected, message: str = ""):
    if not actual > expected:
        raise TestFailedError(f"{message}\n  期望: > {expected}\n  实际: {actual}")


def assert_in(item, container, message: str = ""):
    if item not in container:
        raise TestFailedError(f"{message}\n  期望 '{item}' 在以下内容中: {container}")


def test_all_pass_cases(mock_server_url: str):
    print("\n" + "=" * 60)
    print("测试1: 全部应该通过的用例")
    print("=" * 60)
    
    config_path = os.path.join('tests', 'local_api_cases.json')
    output_dir = os.path.join('reports', 'test_pass')
    
    report = run_test_suite(config_path, mock_server_url, output_dir)
    
    summary = report['summary']
    test_results = report['test_results']
    
    print(f"\n报告摘要:")
    print(f"  总用例数: {summary['total_tests']}")
    print(f"  通过: {summary['passed_tests']}")
    print(f"  失败: {summary['failed_tests']}")
    print(f"  成功率: {summary['success_rate']}%")
    
    print("\n执行验证...")
    
    failed_results = [r for r in test_results if not r['passed']]
    if failed_results:
        print(f"\n⚠ 发现 {len(failed_results)} 个失败的测试用例:")
        for r in failed_results:
            print(f"\n  - {r['test_case']['name']}")
            print(f"    响应时间: {r.get('response_time', 'N/A')}ms")
            print(f"    状态码: {r.get('status_code', 'N/A')}")
            if 'error' in r:
                print(f"    错误: {r['error']}")
            print(f"    断言详情:")
            for a in r['assertions']:
                status = "✓" if a['passed'] else "✗"
                print(f"      {status} {a['message']}")
                if not a['passed']:
                    print(f"         期望: {a.get('expected')}")
                    print(f"         实际: {a.get('actual')}")
    
    assert_equal(summary['total_tests'], 14, "总用例数应为14")
    assert_equal(summary['passed_tests'], 14, "全部14个用例应该通过")
    assert_equal(summary['failed_tests'], 0, "不应该有失败的用例")
    assert_equal(summary['success_rate'], 100.0, "成功率应为100%")
    
    for result in test_results:
        test_name = result['test_case']['name']
        assert_equal(result['passed'], True, f"测试用例 '{test_name}' 应该通过")
    
    print("\n验证断言结果详情...")
    
    get_users_result = next(r for r in test_results if r['test_case']['name'] == '获取所有用户列表')
    assertions = get_users_result['assertions']
    
    status_check = next(a for a in assertions if '状态码' in a['message'])
    assert_equal(status_check['passed'], True, "状态码断言应该通过")
    assert_equal(status_check['actual'], 200, "实际状态码应该是200")
    
    type_check = next(a for a in assertions if '类型' in a['message'] or 'array' in str(a.get('expected', '')))
    
    health_result = next(r for r in test_results if r['test_case']['name'] == '健康检查接口')
    assert_equal(health_result['response_body']['status'], 'healthy', "健康检查应该返回 healthy")
    
    print("\n✓ 全部通过测试验证成功!")
    return True


def test_mixed_pass_fail_cases(mock_server_url: str):
    print("\n" + "=" * 60)
    print("测试2: 混合通过/失败的用例 (验证失败检测)")
    print("=" * 60)
    
    config_path = os.path.join('tests', 'validation_cases.json')
    output_dir = os.path.join('reports', 'test_validation')
    
    report = run_test_suite(config_path, mock_server_url, output_dir)
    
    summary = report['summary']
    test_results = report['test_results']
    
    print(f"\n报告摘要:")
    print(f"  总用例数: {summary['total_tests']}")
    print(f"  通过: {summary['passed_tests']}")
    print(f"  失败: {summary['failed_tests']}")
    print(f"  成功率: {summary['success_rate']}%")
    
    print("\n执行验证...")
    
    assert_equal(summary['total_tests'], 8, "总用例数应为8")
    assert_equal(summary['passed_tests'], 2, "应该有2个通过的用例")
    assert_equal(summary['failed_tests'], 6, "应该有6个失败的用例")
    
    expected_passes = ["应该通过的测试1", "应该通过的测试2"]
    expected_fails = [
        "状态码断言失败 - 期望200实际404",
        "字段值断言失败 - 用户名错误",
        "字段存在断言失败 - 不存在的字段",
        "类型断言失败 - 期望数组实际对象",
        "包含断言失败 - 字符串不包含",
        "响应时间断言失败 - 实际超过限制"
    ]
    
    for test_name in expected_passes:
        result = next(r for r in test_results if r['test_case']['name'] == test_name)
        assert_equal(result['passed'], True, f"测试用例 '{test_name}' 应该通过")
    
    for test_name in expected_fails:
        result = next(r for r in test_results if r['test_case']['name'] == test_name)
        assert_equal(result['passed'], False, f"测试用例 '{test_name}' 应该失败")
    
    print("\n验证具体失败原因...")
    
    status_fail = next(r for r in test_results if '状态码断言失败' in r['test_case']['name'])
    assertions = status_fail['assertions']
    status_check = next(a for a in assertions if '状态码' in a['message'])
    assert_equal(status_check['actual'], 404, "实际状态码应该是404")
    assert_equal(status_check['expected'], 200, "期望状态码是200")
    
    field_fail = next(r for r in test_results if '字段值断言失败' in r['test_case']['name'])
    assertions = field_fail['assertions']
    name_check = next((a for a in assertions if 'name' in a.get('message', '') or 
                        a.get('actual') == 'Alice Chen'), None)
    if name_check:
        assert_equal(name_check['actual'], 'Alice Chen', "实际用户名是Alice Chen")
        assert_equal(name_check['expected'], 'Wrong Name', "期望的错误用户名是Wrong Name")
    
    type_fail = next(r for r in test_results if '类型断言失败' in r['test_case']['name'])
    assertions = type_fail['assertions']
    for a in assertions:
        if '类型' in a.get('message', ''):
            assert_equal(a['expected'], 'array', "期望类型是array")
            assert_equal(a['passed'], False, "类型断言应该失败")
    
    response_time_fail = next(r for r in test_results if '响应时间断言失败' in r['test_case']['name'])
    assert_greater_than(response_time_fail['response_time'], 10, "响应时间应该大于10ms")
    
    print("\n✓ 混合通过/失败测试验证成功!")
    print("  - 正确识别了所有通过的测试用例")
    print("  - 正确识别了所有失败的测试用例")
    print("  - 失败原因记录正确")
    
    return True


def test_report_structure(mock_server_url: str):
    print("\n" + "=" * 60)
    print("测试3: 报告结构验证")
    print("=" * 60)
    
    config_path = os.path.join('tests', 'local_api_cases.json')
    output_dir = os.path.join('reports', 'test_report')
    
    report = run_test_suite(config_path, mock_server_url, output_dir)
    
    print("\n验证报告字段结构...")
    
    required_summary_fields = [
        'total_tests', 'passed_tests', 'failed_tests',
        'success_rate', 'execution_time_seconds',
        'avg_response_time_ms', 'max_response_time_ms', 'min_response_time_ms'
    ]
    
    for field in required_summary_fields:
        assert_in(field, report['summary'], f"summary 应该包含字段 '{field}'")
    
    required_meta_fields = ['start_time', 'end_time', 'generated_at']
    for field in required_meta_fields:
        assert_in(field, report, f"报告应该包含字段 '{field}'")
    
    first_result = report['test_results'][0]
    required_result_fields = [
        'test_number', 'test_case', 'passed', 'response_time',
        'status_code', 'assertions', 'response_headers',
        'response_body', 'raw_response'
    ]
    
    for field in required_result_fields:
        assert_in(field, first_result, f"test_result 应该包含字段 '{field}'")
    
    first_assertion = first_result['assertions'][0]
    required_assertion_fields = ['passed', 'message', 'actual', 'expected']
    for field in required_assertion_fields:
        assert_in(field, first_assertion, f"assertion 应该包含字段 '{field}'")
    
    print("\n验证数据类型...")
    
    assert isinstance(report['summary']['total_tests'], int), "total_tests 应该是整数"
    assert isinstance(report['summary']['success_rate'], float), "success_rate 应该是浮点数"
    assert isinstance(report['summary']['execution_time_seconds'], float), "execution_time_seconds 应该是浮点数"
    
    assert isinstance(report['test_results'], list), "test_results 应该是数组"
    assert isinstance(report['test_results'][0]['assertions'], list), "assertions 应该是数组"
    
    print("\n✓ 报告结构验证成功!")
    print("  - 所有必需字段存在")
    print("  - 数据类型正确")
    
    return True


def main():
    print("=" * 60)
    print("本地 Mock API 测试验证器")
    print("=" * 60)
    
    print("\n正在启动 Mock 服务器...")
    
    from mock_server import MockServer
    
    server = MockServer(host=MOCK_HOST, port=MOCK_PORT)
    mock_server_url = server.start()
    
    print(f"Mock 服务器已启动: {mock_server_url}")
    
    time.sleep(0.5)
    
    try:
        all_passed = True
        
        test_all_pass_cases(mock_server_url)
        test_mixed_pass_fail_cases(mock_server_url)
        test_report_structure(mock_server_url)
        
    except TestFailedError as e:
        print(f"\n✗ 测试失败: {e}")
        all_passed = False
    except Exception as e:
        print(f"\n✗ 执行错误: {e}")
        import traceback
        traceback.print_exc()
        all_passed = False
    finally:
        print("\n正在停止 Mock 服务器...")
        server.stop()
    
    print("\n" + "=" * 60)
    if all_passed:
        print("✓ 所有测试验证通过!")
        print("=" * 60)
        print("""
测试验证摘要:
  1. 全部通过测试 - 14个用例全部正确通过
  2. 混合通过/失败测试 - 正确识别了2个通过和6个失败
  3. 报告结构测试 - JSON报告结构完整且正确

报告已生成在 reports/ 目录下:
  - reports/test_pass/ - 全部通过测试的报告
  - reports/test_validation/ - 混合测试的报告
  - reports/test_report/ - 结构测试的报告
""")
        sys.exit(0)
    else:
        print("✗ 部分测试验证失败!")
        print("=" * 60)
        sys.exit(1)


if __name__ == '__main__':
    main()
