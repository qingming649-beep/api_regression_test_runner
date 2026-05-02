import json
import os
from datetime import datetime
from typing import Dict, Any, List


class ReportGenerator:
    def __init__(self, output_dir: str = 'reports'):
        self.output_dir = output_dir
        self._ensure_output_dir()

    def _ensure_output_dir(self):
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)

    def generate(self, test_results: List[Dict[str, Any]], start_time: datetime, end_time: datetime) -> Dict[str, str]:
        report_data = self._build_report_data(test_results, start_time, end_time)
        
        json_path = self._generate_json_report(report_data)
        html_path = self._generate_html_report(report_data)
        
        return {
            'json': json_path,
            'html': html_path
        }

    def _build_report_data(self, test_results: List[Dict[str, Any]], start_time: datetime, end_time: datetime) -> Dict[str, Any]:
        total_tests = len(test_results)
        passed_tests = sum(1 for r in test_results if r.get('passed', False))
        failed_tests = total_tests - passed_tests
        
        total_response_time = sum(r.get('response_time', 0) for r in test_results if r.get('response_time'))
        avg_response_time = round(total_response_time / total_tests, 2) if total_tests > 0 else 0
        
        max_response_time = max((r.get('response_time', 0) for r in test_results), default=0)
        min_response_time = min((r.get('response_time', 0) for r in test_results), default=0)
        
        success_rate = round((passed_tests / total_tests) * 100, 2) if total_tests > 0 else 0
        
        execution_time = (end_time - start_time).total_seconds()
        
        return {
            'summary': {
                'total_tests': total_tests,
                'passed_tests': passed_tests,
                'failed_tests': failed_tests,
                'success_rate': success_rate,
                'execution_time_seconds': round(execution_time, 2),
                'avg_response_time_ms': avg_response_time,
                'max_response_time_ms': max_response_time,
                'min_response_time_ms': min_response_time
            },
            'start_time': start_time.isoformat(),
            'end_time': end_time.isoformat(),
            'generated_at': datetime.now().isoformat(),
            'test_results': test_results
        }

    def _generate_json_report(self, report_data: Dict[str, Any]) -> str:
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'report_{timestamp}.json'
        filepath = os.path.join(self.output_dir, filename)
        
        latest_path = os.path.join(self.output_dir, 'report.json')
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(report_data, f, ensure_ascii=False, indent=2)
        
        with open(latest_path, 'w', encoding='utf-8') as f:
            json.dump(report_data, f, ensure_ascii=False, indent=2)
        
        return filepath

    def _generate_html_report(self, report_data: Dict[str, Any]) -> str:
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'report_{timestamp}.html'
        filepath = os.path.join(self.output_dir, filename)
        latest_path = os.path.join(self.output_dir, 'report.html')
        
        html_content = self._render_html(report_data)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        with open(latest_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        return filepath

    def _render_html(self, report_data: Dict[str, Any]) -> str:
        summary = report_data['summary']
        test_results = report_data['test_results']
        
        status_color = '#28a745' if summary['success_rate'] == 100 else '#dc3545'
        status_text = '全部通过' if summary['success_rate'] == 100 else '存在失败'
        
        return f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>API 回归测试报告</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif; background: #f5f7fa; padding: 20px; }}
        .container {{ max-width: 1400px; margin: 0 auto; }}
        .header {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 30px; border-radius: 10px; margin-bottom: 20px; }}
        .header h1 {{ font-size: 28px; margin-bottom: 10px; }}
        .header-info {{ display: flex; gap: 30px; font-size: 14px; opacity: 0.9; }}
        .summary-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 20px; margin-bottom: 20px; }}
        .summary-card {{ background: white; border-radius: 10px; padding: 20px; box-shadow: 0 2px 10px rgba(0,0,0,0.05); }}
        .summary-card .label {{ font-size: 14px; color: #666; margin-bottom: 8px; }}
        .summary-card .value {{ font-size: 28px; font-weight: bold; }}
        .value.passed {{ color: #28a745; }}
        .value.failed {{ color: #dc3545; }}
        .value.total {{ color: #667eea; }}
        .status-badge {{ display: inline-block; padding: 6px 16px; border-radius: 20px; font-weight: bold; font-size: 14px; }}
        .status-badge.success {{ background: #d4edda; color: #155724; }}
        .status-badge.failed {{ background: #f8d7da; color: #721c24; }}
        .test-results {{ background: white; border-radius: 10px; padding: 20px; box-shadow: 0 2px 10px rgba(0,0,0,0.05); }}
        .test-results h2 {{ font-size: 20px; margin-bottom: 20px; color: #333; }}
        .test-item {{ border: 1px solid #e9ecef; border-radius: 8px; margin-bottom: 15px; overflow: hidden; }}
        .test-item.passed {{ border-left: 4px solid #28a745; }}
        .test-item.failed {{ border-left: 4px solid #dc3545; }}
        .test-header {{ padding: 15px 20px; background: #f8f9fa; cursor: pointer; display: flex; justify-content: space-between; align-items: center; }}
        .test-header:hover {{ background: #e9ecef; }}
        .test-title {{ display: flex; align-items: center; gap: 15px; }}
        .test-name {{ font-weight: 600; font-size: 15px; }}
        .test-meta {{ font-size: 12px; color: #666; margin-top: 5px; }}
        .test-status {{ display: flex; align-items: center; gap: 15px; }}
        .method-badge {{ display: inline-block; padding: 4px 10px; border-radius: 4px; font-size: 12px; font-weight: bold; color: white; }}
        .method-GET {{ background: #17a2b8; }}
        .method-POST {{ background: #28a745; }}
        .method-PUT {{ background: #ffc107; color: #333; }}
        .method-DELETE {{ background: #dc3545; }}
        .method-PATCH {{ background: #6f42c1; }}
        .test-body {{ padding: 20px; display: none; }}
        .test-body.expanded {{ display: block; }}
        .section {{ margin-bottom: 20px; }}
        .section h4 {{ font-size: 14px; color: #333; margin-bottom: 10px; padding-bottom: 5px; border-bottom: 1px solid #e9ecef; }}
        .assertion-list {{ list-style: none; }}
        .assertion-item {{ padding: 10px 15px; border-radius: 4px; margin-bottom: 8px; display: flex; align-items: center; gap: 10px; }}
        .assertion-item.passed {{ background: #d4edda; color: #155724; }}
        .assertion-item.failed {{ background: #f8d7da; color: #721c24; }}
        .icon {{ width: 20px; height: 20px; display: flex; align-items: center; justify-content: center; font-weight: bold; border-radius: 50%; }}
        .icon.passed {{ background: #28a745; color: white; }}
        .icon.failed {{ background: #dc3545; color: white; }}
        .code-block {{ background: #f8f9fa; border: 1px solid #e9ecef; border-radius: 4px; padding: 15px; font-family: 'Consolas', 'Monaco', monospace; font-size: 13px; overflow-x: auto; white-space: pre-wrap; word-break: break-all; }}
        .toggle-icon {{ transition: transform 0.3s; }}
        .toggle-icon.rotated {{ transform: rotate(180deg); }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>API 回归测试报告</h1>
            <div class="header-info">
                <span>生成时间: {report_data['generated_at']}</span>
                <span>执行耗时: {summary['execution_time_seconds']}s</span>
                <span class="status-badge {'success' if status_text == '全部通过' else 'failed'}">{status_text}</span>
            </div>
        </div>
        
        <div class="summary-grid">
            <div class="summary-card">
                <div class="label">总用例数</div>
                <div class="value total">{summary['total_tests']}</div>
            </div>
            <div class="summary-card">
                <div class="label">通过用例</div>
                <div class="value passed">{summary['passed_tests']}</div>
            </div>
            <div class="summary-card">
                <div class="label">失败用例</div>
                <div class="value failed">{summary['failed_tests']}</div>
            </div>
            <div class="summary-card">
                <div class="label">成功率</div>
                <div class="value" style="color: {status_color}">{summary['success_rate']}%</div>
            </div>
            <div class="summary-card">
                <div class="label">平均响应时间</div>
                <div class="value total">{summary['avg_response_time_ms']}ms</div>
            </div>
            <div class="summary-card">
                <div class="label">最大/最小响应时间</div>
                <div class="value total">{summary['max_response_time_ms']}ms / {summary['min_response_time_ms']}ms</div>
            </div>
        </div>
        
        <div class="test-results">
            <h2>测试详情</h2>
            {self._render_test_items(test_results)}
        </div>
    </div>
    
    <script>
        document.querySelectorAll('.test-header').forEach(header => {{
            header.addEventListener('click', function() {{
                const body = this.nextElementSibling;
                const icon = this.querySelector('.toggle-icon');
                body.classList.toggle('expanded');
                icon.classList.toggle('rotated');
            }});
        }});
    </script>
</body>
</html>'''

    def _render_test_items(self, test_results: List[Dict[str, Any]]) -> str:
        items_html = []
        for index, result in enumerate(test_results):
            test_case = result.get('test_case', {})
            passed = result.get('passed', False)
            method = test_case.get('method', 'GET')
            name = test_case.get('name', f'测试用例 {index + 1}')
            url = test_case.get('url', '')
            response_time = result.get('response_time', 0)
            status_code = result.get('status_code', '-')
            
            assertions_html = self._render_assertions(result.get('assertions', []))
            request_html = self._render_request_info(test_case)
            response_html = self._render_response_info(result)
            
            item_html = f'''
            <div class="test-item {'passed' if passed else 'failed'}">
                <div class="test-header">
                    <div class="test-title">
                        <span class="method-badge method-{method}">{method}</span>
                        <div>
                            <div class="test-name">{name}</div>
                            <div class="test-meta">{url} | 状态码: {status_code} | 响应时间: {response_time}ms</div>
                        </div>
                    </div>
                    <div class="test-status">
                        <span class="status-badge {'success' if passed else 'failed'}">{'通过' if passed else '失败'}</span>
                        <span class="toggle-icon">▼</span>
                    </div>
                </div>
                <div class="test-body">
                    {assertions_html}
                    {request_html}
                    {response_html}
                </div>
            </div>'''
            items_html.append(item_html)
        
        return '\n'.join(items_html)

    def _render_assertions(self, assertions: List[Dict[str, Any]]) -> str:
        if not assertions:
            return ''
        
        items_html = []
        for assertion in assertions:
            passed = assertion.get('passed', False)
            message = assertion.get('message', '')
            actual = assertion.get('actual')
            expected = assertion.get('expected')
            
            detail = ''
            if not passed and (actual is not None or expected is not None):
                detail = f' (期望: {repr(expected)}, 实际: {repr(actual)})'
            
            item_html = f'''
                <li class="assertion-item {'passed' if passed else 'failed'}">
                    <span class="icon {'passed' if passed else 'failed'}">{'✓' if passed else '✗'}</span>
                    <span>{message}{detail}</span>
                </li>'''
            items_html.append(item_html)
        
        return f'''
        <div class="section">
            <h4>断言结果</h4>
            <ul class="assertion-list">
                {''.join(items_html)}
            </ul>
        </div>'''

    def _render_request_info(self, test_case: Dict[str, Any]) -> str:
        method = test_case.get('method', 'GET')
        url = test_case.get('url', '')
        headers = test_case.get('headers', {})
        body = test_case.get('body', {})
        params = test_case.get('params', {})
        
        request_info = {
            'Method': method,
            'URL': url
        }
        if params:
            request_info['Params'] = params
        if headers:
            request_info['Headers'] = headers
        if body:
            request_info['Body'] = body
        
        json_str = json.dumps(request_info, ensure_ascii=False, indent=2)
        
        return f'''
        <div class="section">
            <h4>请求信息</h4>
            <div class="code-block">{json_str}</div>
        </div>'''

    def _render_response_info(self, result: Dict[str, Any]) -> str:
        status_code = result.get('status_code')
        response_time = result.get('response_time')
        headers = result.get('response_headers', {})
        body = result.get('response_body')
        
        response_info = {}
        if status_code:
            response_info['Status Code'] = status_code
        if response_time:
            response_info['Response Time'] = f'{response_time}ms'
        if headers:
            response_info['Headers'] = headers
        if body:
            response_info['Body'] = body
        
        json_str = json.dumps(response_info, ensure_ascii=False, indent=2)
        
        return f'''
        <div class="section">
            <h4>响应信息</h4>
            <div class="code-block">{json_str}</div>
        </div>'''
