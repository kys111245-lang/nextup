"""Add empty provider settings without replacing any configured keys."""
import re
from pathlib import Path

path = Path(__file__).resolve().parents[1] / '.env'
text = path.read_text(encoding='utf-8-sig') if path.exists() else ''
names = ('KSTARTUP_SERVICE_KEY', 'MSIT_SERVICE_KEY', 'KAKAO_REST_API_KEY')
# Remove a literal escaped placeholder block from older one-line setup commands.
escaped = r'\n' + ''.join(name + r'=\n' for name in names)
if text.endswith(escaped):
    text = text.removesuffix(escaped)
    path.write_text(text, encoding='utf-8')
missing = [name for name in names if not re.search(r'(?m)^\s*' + name + r'\s*=', text)]
if missing:
    with path.open('a', encoding='utf-8') as out:
        out.write('\n' + ''.join(name + '=\n' for name in missing))
print('Official API environment entries are ready.')
