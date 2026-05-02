import json
import os
from typing import Dict, List, Any


class ConfigReader:
    def __init__(self, config_path: str = None):
        self.config_path = config_path or os.path.join('tests', 'api_cases.json')
        self.config = None
        self.env_vars = {}

    def load_env_vars(self) -> Dict[str, str]:
        env_file = os.path.join('tests', '.env')
        if os.path.exists(env_file):
            with open(env_file, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#'):
                        key, value = line.split('=', 1)
                        self.env_vars[key.strip()] = value.strip()
        self.env_vars.update(os.environ)
        return self.env_vars

    def substitute_env_vars(self, value: Any) -> Any:
        if isinstance(value, str):
            import re
            pattern = r'\$\{(\w+)\}|\$(\w+)'
            def replace(match):
                var_name = match.group(1) or match.group(2)
                return self.env_vars.get(var_name, match.group(0))
            return re.sub(pattern, replace, value)
        elif isinstance(value, dict):
            return {k: self.substitute_env_vars(v) for k, v in value.items()}
        elif isinstance(value, list):
            return [self.substitute_env_vars(v) for v in value]
        return value

    def read_config(self) -> List[Dict[str, Any]]:
        if not os.path.exists(self.config_path):
            raise FileNotFoundError(f"配置文件不存在: {self.config_path}")
        
        with open(self.config_path, 'r', encoding='utf-8') as f:
            self.config = json.load(f)
        
        self.load_env_vars()
        
        if 'test_cases' in self.config:
            test_cases = self.config['test_cases']
        else:
            test_cases = self.config if isinstance(self.config, list) else [self.config]
        
        return [self.substitute_env_vars(case) for case in test_cases]

    def get_global_config(self) -> Dict[str, Any]:
        if self.config and 'global' in self.config:
            return self.substitute_env_vars(self.config['global'])
        return {}
