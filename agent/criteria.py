"""Explicit Korean search criteria and scoped follow-up edits."""
import re

from domain import Filters, narrow_filters

FOLLOW_UP = re.compile(r'이전|아까|방금|그대로|나머지|조건.*(?:바꿔|변경|유지)|(?:만|으로|로)\s*(?:바꿔|변경)')
SEARCH_INTENT = re.compile(r'찾아|검색|추천|보여|대회|공모전|해커톤')
ENUM_FIELDS = {
    'mode': {'온라인': 'online', '오프라인': 'offline'},
    'country': {'국내': 'kr', '해외': 'global'},
    'kind': {'해커톤': 'hackathon', '공모전': 'contest'},
    'field': {'AI': 'AI', 'IT': 'IT'},
}


def explicit_criteria(message):
    patch = {}
    for key, terms in ENUM_FIELDS.items():
        for label, value in terms.items():
            if re.search(rf'(?<![A-Za-z가-힣]){label}\s*(?:만(?!\s*(?:빼|제외|말고))|(?:으)?로\s*(?:바꿔|변경))', message, re.I):
                patch[key] = value
    if 'field' not in patch:
        field = re.search(r'(?<![A-Za-z가-힣])(AI|IT)\s+(?:대회|공모전|해커톤)', message, re.I)
        if field:
            patch['field'] = field[1].upper()
    if re.search(r'(?:생성형\s*)?AI\s*(?:사용|활용)?\s*(?:허용|가능)\s*(?:대회|공모전|해커톤|인\s*곳|만)', message, re.I):
        patch['ai_only'] = True
    rules = {
        'remaining_gt': r'(?:마감|접수\s*마감)(?:까지|이|은)?\s*(\d{1,3})\s*일\s*(초과|이상)',
        'duration_gt': r'(?:진행\s*기간|대회\s*기간)(?:이|은)?\s*(\d{1,3})\s*일\s*(초과|이상)',
    }
    for key, pattern in rules.items():
        match = re.search(pattern, message)
        if match:
            value = int(match[1]) - (match[2] == '이상')
            if 0 <= value <= 365:
                patch[key] = value
    seats = re.search(r'(?:팀\s*인원(?:은|을)?\s*(\d{1,2})\s*명|(\d{1,2})\s*명\s*(?:이\s*참가|팀(?:으로)?))', message)
    if seats and 1 <= (size := int(seats[1] or seats[2])) <= 30:
        patch['team_size'] = size
    return patch


def resolve_criteria(message, saved, screen_filters):
    follow_up = bool(FOLLOW_UP.search(message))
    patch = explicit_criteria(message)
    conversation = dict(saved) if follow_up and isinstance(saved, dict) else {}
    if patch:
        conversation.update(patch)
    try:
        effective = narrow_filters(screen_filters, conversation)
    except ValueError:
        # The explicit controls on the current screen win on conflict.
        effective = dict(screen_filters)
        compatible = {}
        for key, value in conversation.items():
            try:
                effective = narrow_filters(effective, {key: value})
                compatible[key] = value
            except ValueError:
                continue
        conversation = compatible
    is_search = follow_up or bool(patch) or bool(SEARCH_INTENT.search(message))
    return effective, conversation, patch, follow_up, is_search
