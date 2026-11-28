"""Check tracked source syntax and prevent accidental publication of local data."""
import ast
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN = {'.pdf', '.png', '.jpg', '.jpeg', '.zip', '.pt', '.pth', '.onnx', '.pem', '.key', '.log'}
SECRET = re.compile(r'gh[pousr]_[A-Za-z0-9]{25,}|github_pat_[A-Za-z0-9_]{40,}|sk-[A-Za-z0-9_-]{30,}|-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----')
PRIVATE_PATH = re.compile(r'wxid_[A-Za-z0-9_]+|xwechat_files|WeChatStorage')


def main():
    result = subprocess.run(['git', 'ls-files', '--stage', '-z'], cwd=ROOT,
                            check=True, capture_output=True)
    errors = []
    checked = 0
    for entry in result.stdout.decode('utf-8').split('\0'):
        if not entry:
            continue
        metadata, name = entry.split('\t', 1)
        if metadata.startswith('160000 '):
            continue
        path = ROOT / name
        if path.suffix.lower() in FORBIDDEN or path.name == '.env' or path.name.startswith('.env.'):
            errors.append(f'Local data/credential file tracked: {name}')
        if path.stat().st_size > 2_000_000:
            errors.append(f'Unexpected large tracked file: {name}')
        try:
            content = path.read_text(encoding='utf-8-sig')
        except UnicodeDecodeError:
            errors.append(f'Unexpected binary file: {name}')
            continue
        if SECRET.search(content):
            errors.append(f'Possible credential in: {name}')
        # The checker itself describes the blocked path patterns.
        if path.resolve() != Path(__file__).resolve() and PRIVATE_PATH.search(content):
            errors.append(f'Private messaging path in: {name}')
        if path.suffix == '.py':
            try:
                ast.parse(content, filename=name)
            except SyntaxError as exc:
                errors.append(f'Syntax error: {name}:{exc.lineno}: {exc.msg}')
            checked += 1
    if errors:
        print('\n'.join(errors))
        return 1
    print(f'Tracked Python syntax and publication checks passed: {checked} Python files')
    return 0


if __name__ == '__main__':
    sys.exit(main())
