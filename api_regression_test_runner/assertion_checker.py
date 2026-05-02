import re
from typing import Dict, Any, List, Tuple
from dataclasses import dataclass


@dataclass
class AssertionResult:
    passed: bool
    message: str
    actual: Any = None
    expected: Any = None


class AssertionChecker:
    def check(self, test_case: Dict[str, Any], response: Dict[str, Any]) -> Tuple[bool, List[AssertionResult]]:
        results = []
        
        if not response.get('success'):
            results.append(AssertionResult(
                passed=False,
                message=f"请求失败: {response.get('error', '未知错误')}",
                actual=None,
                expected=None
            ))
            return False, results
        
        expected_status = test_case.get('expected_status')
        if expected_status is not None:
            result = self._check_status_code(response['status_code'], expected_status)
            results.append(result)
        
        expected_fields = test_case.get('expected_fields', {})
        for field_path, expected_value in expected_fields.items():
            result = self._check_field(response['body'], field_path, expected_value)
            results.append(result)
        
        assertions = test_case.get('assertions', [])
        for assertion in assertions:
            result = self._run_assertion(response, assertion)
            results.append(result)
        
        all_passed = all(r.passed for r in results)
        return all_passed, results

    def _check_status_code(self, actual: int, expected: Any) -> AssertionResult:
        if isinstance(expected, list):
            passed = actual in expected
            expected_str = f"{' 或 '.join(map(str, expected))}"
        else:
            passed = actual == expected
            expected_str = str(expected)
        
        return AssertionResult(
            passed=passed,
            message=f"状态码校验: {'通过' if passed else '失败'}",
            actual=actual,
            expected=expected
        )

    def _check_field(self, response_body: Any, field_path: str, expected_value: Any) -> AssertionResult:
        actual_value = self._get_value_by_path(response_body, field_path)
        
        if isinstance(expected_value, dict):
            return self._check_complex_field(actual_value, field_path, expected_value)
        else:
            passed = self._compare_values(actual_value, expected_value)
            return AssertionResult(
                passed=passed,
                message=f"字段 '{field_path}' 校验: {'通过' if passed else '失败'}",
                actual=actual_value,
                expected=expected_value
            )

    def _check_complex_field(self, actual_value: Any, field_path: str, expected_spec: Dict) -> AssertionResult:
        check_type = expected_spec.get('type', 'equals')
        expected_value = expected_spec.get('value')
        
        if check_type == 'equals':
            passed = self._compare_values(actual_value, expected_value)
            message = f"字段 '{field_path}' 等于校验: {'通过' if passed else '失败'}"
        elif check_type == 'contains':
            passed = self._check_contains(actual_value, expected_value)
            message = f"字段 '{field_path}' 包含校验: {'通过' if passed else '失败'}"
        elif check_type == 'regex':
            passed = self._check_regex(actual_value, expected_value)
            message = f"字段 '{field_path}' 正则校验: {'通过' if passed else '失败'}"
        elif check_type == 'exists':
            passed = actual_value is not None
            message = f"字段 '{field_path}' 存在校验: {'通过' if passed else '失败'}"
        elif check_type == 'type':
            passed = self._check_type(actual_value, expected_value)
            message = f"字段 '{field_path}' 类型校验: {'通过' if passed else '失败'}"
        else:
            passed = False
            message = f"未知的校验类型: {check_type}"
        
        return AssertionResult(
            passed=passed,
            message=message,
            actual=actual_value,
            expected=expected_value
        )

    def _get_value_by_path(self, data: Any, path: str) -> Any:
        if path == '' or path is None:
            return data
        
        keys = path.split('.')
        current = data
        
        for key in keys:
            if isinstance(current, dict):
                if key in current:
                    current = current[key]
                else:
                    return None
            elif isinstance(current, list):
                try:
                    index = int(key)
                    if 0 <= index < len(current):
                        current = current[index]
                    else:
                        return None
                except ValueError:
                    return None
            else:
                return None
        
        return current

    def _compare_values(self, actual: Any, expected: Any) -> bool:
        if isinstance(expected, str) and expected.startswith('$'):
            return self._compare_dynamic(actual, expected)
        return actual == expected

    def _compare_dynamic(self, actual: Any, expected: str) -> bool:
        if expected == '$not_null':
            return actual is not None
        elif expected == '$null':
            return actual is None
        elif expected == '$not_empty':
            return actual not in [None, '', [], {}]
        elif expected == '$number':
            return isinstance(actual, (int, float))
        elif expected == '$string':
            return isinstance(actual, str)
        elif expected == '$boolean':
            return isinstance(actual, bool)
        elif expected == '$array':
            return isinstance(actual, list)
        elif expected == '$object':
            return isinstance(actual, dict)
        return False

    def _check_contains(self, actual: Any, expected: Any) -> bool:
        if isinstance(actual, str) and isinstance(expected, str):
            return expected in actual
        elif isinstance(actual, list):
            return expected in actual
        elif isinstance(actual, dict):
            return expected in actual
        return False

    def _check_regex(self, actual: Any, pattern: str) -> bool:
        if not isinstance(actual, str):
            return False
        try:
            return bool(re.search(pattern, actual))
        except re.error:
            return False

    def _check_type(self, actual: Any, expected_type: str) -> bool:
        type_map = {
            'string': str,
            'number': (int, float),
            'integer': int,
            'float': float,
            'boolean': bool,
            'array': list,
            'object': dict,
            'null': type(None)
        }
        expected = type_map.get(expected_type.lower())
        if expected:
            return isinstance(actual, expected)
        return False

    def _run_assertion(self, response: Dict, assertion: Dict) -> AssertionResult:
        assert_type = assertion.get('type')
        field = assertion.get('field')
        expected = assertion.get('expected')
        
        actual_value = self._get_value_by_path(response['body'], field)
        
        if assert_type == 'equals':
            passed = self._compare_values(actual_value, expected)
            message = f"断言 '{field}' 等于 '{expected}': {'通过' if passed else '失败'}"
        elif assert_type == 'not_equals':
            passed = not self._compare_values(actual_value, expected)
            message = f"断言 '{field}' 不等于 '{expected}': {'通过' if passed else '失败'}"
        elif assert_type == 'contains':
            passed = self._check_contains(actual_value, expected)
            message = f"断言 '{field}' 包含 '{expected}': {'通过' if passed else '失败'}"
        elif assert_type == 'regex':
            passed = self._check_regex(actual_value, expected)
            message = f"断言 '{field}' 匹配正则 '{expected}': {'通过' if passed else '失败'}"
        elif assert_type == 'greater_than':
            passed = isinstance(actual_value, (int, float)) and actual_value > expected
            message = f"断言 '{field}' 大于 {expected}: {'通过' if passed else '失败'}"
        elif assert_type == 'less_than':
            passed = isinstance(actual_value, (int, float)) and actual_value < expected
            message = f"断言 '{field}' 小于 {expected}: {'通过' if passed else '失败'}"
        elif assert_type == 'response_time_less_than':
            actual_response_time = response.get('response_time', 0)
            passed = actual_response_time < expected
            message = f"断言响应时间小于 {expected}ms: {'通过' if passed else '失败'}"
            actual_value = actual_response_time
        elif assert_type == 'type':
            passed = self._check_type(actual_value, expected)
            message = f"断言 '{field}' 类型为 '{expected}': {'通过' if passed else '失败'}"
        else:
            passed = False
            message = f"未知的断言类型: {assert_type}"
        
        return AssertionResult(
            passed=passed,
            message=message,
            actual=actual_value,
            expected=expected
        )
