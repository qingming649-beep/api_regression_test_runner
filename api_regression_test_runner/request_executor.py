import requests
import time
from typing import Dict, Any, Optional


class RequestExecutor:
    def __init__(self, timeout: int = 30, verify_ssl: bool = True):
        self.timeout = timeout
        self.verify_ssl = verify_ssl
        self.session = requests.Session()

    def execute(self, test_case: Dict[str, Any], global_config: Dict[str, Any] = None) -> Dict[str, Any]:
        global_config = global_config or {}
        
        method = test_case.get('method', 'GET').upper()
        url = test_case.get('url', '')
        headers = self._merge_headers(global_config.get('headers', {}), test_case.get('headers', {}))
        body = test_case.get('body', {})
        params = test_case.get('params', {})
        
        start_time = time.time()
        
        try:
            response = self._send_request(method, url, headers, body, params)
            elapsed_time = time.time() - start_time
            
            return {
                'success': True,
                'status_code': response.status_code,
                'response_time': round(elapsed_time * 1000, 2),
                'headers': dict(response.headers),
                'body': self._parse_response(response),
                'raw_body': response.text
            }
        except requests.exceptions.RequestException as e:
            elapsed_time = time.time() - start_time
            return {
                'success': False,
                'error': str(e),
                'response_time': round(elapsed_time * 1000, 2)
            }

    def _merge_headers(self, global_headers: Dict, case_headers: Dict) -> Dict:
        merged = global_headers.copy()
        merged.update(case_headers)
        return merged

    def _send_request(self, method: str, url: str, headers: Dict, body: Dict, params: Dict):
        request_kwargs = {
            'url': url,
            'headers': headers,
            'params': params,
            'timeout': self.timeout,
            'verify': self.verify_ssl
        }

        if method == 'GET':
            return self.session.get(**request_kwargs)
        elif method == 'POST':
            request_kwargs['json'] = body
            return self.session.post(**request_kwargs)
        elif method == 'PUT':
            request_kwargs['json'] = body
            return self.session.put(**request_kwargs)
        elif method == 'PATCH':
            request_kwargs['json'] = body
            return self.session.patch(**request_kwargs)
        elif method == 'DELETE':
            return self.session.delete(**request_kwargs)
        else:
            raise ValueError(f"不支持的HTTP方法: {method}")

    def _parse_response(self, response) -> Any:
        try:
            return response.json()
        except ValueError:
            return response.text

    def close(self):
        if self.session:
            self.session.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
