"""
Code Execution Service: Judge0 primary integration + isolated local subprocess
sandbox fallback (supporting Python 3, NumPy, Pandas, Matplotlib, Seaborn).
"""
import ast
import base64
import os
import subprocess
import sys
import tempfile
import time
import requests
from django.conf import settings

BLOCKED_MODULES = {'subprocess', 'socket', 'shutil', 'ctypes', 'multiprocessing', 'pty'}
BLOCKED_CALLS = {'eval', 'exec', 'compile', '__import__', 'open'}


def _static_safety_check(code: str) -> str | None:
    """Reject obviously dangerous system-level calls in local sandbox mode."""
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        return f'SyntaxError: {exc.msg} (line {exc.lineno})'

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root_mod = alias.name.split('.')[0]
                if root_mod in BLOCKED_MODULES:
                    return f'SecurityError: Module "{root_mod}" is restricted in the sandbox.'
        elif isinstance(node, ast.ImportFrom):
            root_mod = (node.module or '').split('.')[0]
            if root_mod in BLOCKED_MODULES:
                return f'SecurityError: Module "{root_mod}" is restricted in the sandbox.'
        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id in ('eval', 'exec', '__import__'):
                return f'SecurityError: Built-in "{node.func.id}()" is restricted in the sandbox.'
    return None


def _execute_via_judge0(source_code: str, stdin_data: str, time_limit: float) -> dict:
    url = settings.JUDGE0_URL.rstrip('/') + '/submissions/?base64_encoded=true&wait=true'
    headers = {'Content-Type': 'application/json'}
    if getattr(settings, 'JUDGE0_API_KEY', ''):
        headers['X-RapidAPI-Key'] = settings.JUDGE0_API_KEY
        headers['X-Auth-Token'] = settings.JUDGE0_API_KEY

    payload = {
        'language_id': 71,  # Python 3 on Judge0
        'source_code': base64.b64encode(source_code.encode('utf-8')).decode('ascii'),
        'stdin': base64.b64encode((stdin_data or '').encode('utf-8')).decode('ascii'),
        'cpu_time_limit': time_limit,
    }
    resp = requests.post(url, json=payload, headers=headers, timeout=settings.JUDGE0_TIMEOUT + 5)
    resp.raise_for_status()
    data = resp.json()

    def _b64dec(val):
        if not val:
            return ''
        return base64.b64decode(val).decode('utf-8', errors='replace')

    stdout = _b64dec(data.get('stdout'))
    stderr = _b64dec(data.get('stderr')) or _b64dec(data.get('compile_output'))
    status_id = (data.get('status') or {}).get('id', 0)
    timed_out = status_id == 5
    exec_ms = float(data.get('time') or 0) * 1000
    memory_kb = int(data.get('memory') or 0)

    return {
        'stdout': stdout,
        'stderr': stderr,
        'timed_out': timed_out,
        'execution_time_ms': round(exec_ms, 2),
        'memory_kb': memory_kb,
    }


def _execute_local_sandbox(source_code: str, stdin_data: str, time_limit: float) -> dict:
    """Run Python code in an isolated temporary directory subprocess."""
    err = _static_safety_check(source_code)
    if err:
        return {
            'stdout': '',
            'stderr': err,
            'timed_out': False,
            'execution_time_ms': 0.0,
            'memory_kb': 0,
        }

    with tempfile.TemporaryDirectory(prefix='pq_sandbox_') as tmpdir:
        script_path = os.path.join(tmpdir, 'solution.py')
        with open(script_path, 'w', encoding='utf-8') as f:
            f.write(source_code)

        safe_env = {
            'PATH': os.environ.get('PATH', ''),
            'SYSTEMROOT': os.environ.get('SYSTEMROOT', ''),
            'HOME': tmpdir,
            'TEMP': tmpdir,
            'TMP': tmpdir,
            'MPLCONFIGDIR': tmpdir,
            'MPLBACKEND': 'Agg',
            'PYTHONIOENCODING': 'utf-8',
        }

        start = time.perf_counter()
        try:
            proc = subprocess.run(
                [sys.executable, '-I', script_path],
                input=stdin_data or '',
                capture_output=True,
                text=True,
                timeout=time_limit,
                cwd=tmpdir,
                env=safe_env,
            )
            elapsed_ms = (time.perf_counter() - start) * 1000
            return {
                'stdout': proc.stdout[:10000],
                'stderr': proc.stderr[:5000],
                'timed_out': False,
                'execution_time_ms': round(elapsed_ms, 2),
                'memory_kb': 0,
            }
        except subprocess.TimeoutExpired:
            elapsed_ms = (time.perf_counter() - start) * 1000
            return {
                'stdout': '',
                'stderr': f'TimeLimitExceeded: Execution exceeded {time_limit}s.',
                'timed_out': True,
                'execution_time_ms': round(elapsed_ms, 2),
                'memory_kb': 0,
            }


def execute_python_code(source_code: str, stdin_data: str = '', time_limit: float = 5.0) -> dict:
    """Execute Python 3 code via Judge0 if configured, else isolated local sandbox."""
    if getattr(settings, 'JUDGE0_URL', ''):
        try:
            return _execute_via_judge0(source_code, stdin_data, time_limit)
        except Exception:
            # Fallback to local sandbox if Judge0 endpoint is unreachable
            pass
    return _execute_local_sandbox(source_code, stdin_data, time_limit)
