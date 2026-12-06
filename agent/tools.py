"""Local contest evidence lookup used by the main agent."""
from sources import catalog_snapshot


def search_contest_evidence(query):
    if not isinstance(query, str) or not 1 <= len(query.strip()) <= 100:
        raise ValueError('공고 검색어를 입력해 주세요.')
    keyword = query.strip().casefold()
    results = []
    for row in catalog_snapshot()['items']:
        fields = ' '.join(str(row.get(key) or '') for key in ('title', 'summary', 'organizer'))
        if keyword not in fields.casefold():
            continue
        results.append({key: row.get(key) for key in (
            'id', 'title', 'organizer', 'url', 'mode', 'source', 'summary', 'evidence',
        )})
        if len(results) == 8:
            break
    if not results:
        return {'ok': False, 'error': {'code': 'NO_RESULTS', 'message': '일치하는 공고 근거가 없어요.'}}
    return {'ok': True, 'data': {'items': results}}
