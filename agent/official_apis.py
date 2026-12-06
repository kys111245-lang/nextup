"""Authenticated provider clients. Keys stay server-side and never enter tool results."""
import os
import re
from urllib.parse import unquote, urlsplit

import requests

from sources import clean, tech_fields

KSTARTUP = 'https://apis.data.go.kr/B552735/kisedKstartupService01/getAnnouncementInformation01'
MSIT = 'https://apis.data.go.kr/1721000/msitannouncementinfo/businessAnnouncMentList'
KAKAO = 'https://dapi.kakao.com/v2/local/search/keyword.json'
ERRORS = {
    'MISSING_KEY': '서버 환경설정에 이 API의 키를 입력해 주세요.',
    'AUTH_DENIED': 'API 키와 해당 서비스 활용 승인 상태를 확인해 주세요.',
    'RATE_LIMITED': '제공기관의 호출 한도에 도달했어요.',
    'UPSTREAM_ERROR': '외부 API에 연결하지 못했어요. 잠시 후 다시 시도해 주세요.',
    'BAD_RESPONSE': '외부 API의 응답 형식을 확인할 수 없어요.',
    'NO_RESULTS': '조건에 맞는 결과가 없어요.',
    'BAD_ARGUMENT': '검색어 또는 페이지 번호를 확인해 주세요.',
}


class ProviderError(Exception):
    def __init__(self, code):
        self.code = code
        super().__init__(code)


def fetch(url, params, key_name, *, kakao=False, service_key_name='serviceKey'):
    key = (os.getenv(key_name) or '').strip()
    if not key:
        raise ProviderError('MISSING_KEY')
    headers = {'Accept': 'application/json'}
    params = dict(params)
    if kakao:
        headers['Authorization'] = 'KakaoAK ' + key
    else:
        params[service_key_name] = unquote(key)
    try:
        response = requests.get(url, params=params, headers=headers, timeout=(4, 12), allow_redirects=False)
    except requests.RequestException:
        raise ProviderError('UPSTREAM_ERROR') from None
    if response.status_code in (400, 401, 403):
        raise ProviderError('AUTH_DENIED')
    if response.status_code == 429:
        raise ProviderError('RATE_LIMITED')
    if response.status_code != 200:
        raise ProviderError('UPSTREAM_ERROR')
    if len(response.content) > 2_000_000:
        raise ProviderError('BAD_RESPONSE')
    try:
        payload = response.json()
    except ValueError:
        code = re.search(r'<returnReasonCode>\s*(\d+)\s*</returnReasonCode>', response.text)
        if code:
            check_provider_code(code[1])
        raise ProviderError('BAD_RESPONSE') from None
    if not isinstance(payload, dict):
        raise ProviderError('BAD_RESPONSE')
    gateway = payload.get('OpenAPI_ServiceResponse')
    if isinstance(gateway, dict):
        header = gateway.get('cmmMsgHeader', {})
        check_provider_code(header.get('returnReasonCode'))
        raise ProviderError('BAD_RESPONSE')
    if payload.get('code') not in (None, '00', '0', 0, 200, '200'):
        check_provider_code(payload['code'])
    return payload


def check_provider_code(code):
    if str(code) in {'20', '21', '30', '31', '32', '33', '401', '403'}:
        raise ProviderError('AUTH_DENIED')
    if str(code) in {'22', '429'}:
        raise ProviderError('RATE_LIMITED')
    if code not in (None, 0, '0', '00'):
        raise ProviderError('UPSTREAM_ERROR')


def public_link(value, domains):
    if isinstance(value, str):
        try:
            parts = urlsplit(value.strip())
            if parts.scheme in ('http', 'https') and parts.port in (None, 443) and not parts.username and not parts.password:
                if any(parts.hostname == domain or (parts.hostname or '').endswith('.' + domain) for domain in domains):
                    return parts._replace(scheme='https').geturl()
        except ValueError:
            pass
    return None


def plain(row, key, limit=180):
    return clean(row.get(key))[:limit] or None


def kstartup(query, page):
    params = {'page': page, 'perPage': 20, 'returnType': 'json', 'cond[rcrt_prgs_yn::EQ]': 'Y'}
    if query:
        params['cond[biz_pbanc_nm::LIKE]'] = query
    payload = fetch(KSTARTUP, params, 'KSTARTUP_SERVICE_KEY')
    rows = payload.get('data')
    if not isinstance(rows, list):
        raise ProviderError('BAD_RESPONSE')
    items = []
    for row in rows:
        if not isinstance(row, dict):
            raise ProviderError('BAD_RESPONSE')
        title = plain(row, 'biz_pbanc_nm')
        fields = tech_fields(title or '')
        if not title or not fields:
            continue
        items.append({'title': title, 'fields': fields, 'id': plain(row, 'pbanc_sn', 64),
                      'organizer': plain(row, 'pbanc_ntrp_nm'), 'target': plain(row, 'aply_trgt_ctnt', 400),
                      'opens_on': plain(row, 'pbanc_rcpt_bgng_dt', 20), 'closes_on': plain(row, 'pbanc_rcpt_end_dt', 20),
                      'url': public_link(row.get('detl_pg_url') or row.get('biz_aply_url'), ('k-startup.go.kr',))})
    return items, len(rows), payload.get('matchCount', payload.get('totalCount'))


def msit(query, page):
    payload = fetch(MSIT, {'pageNo': page, 'numOfRows': 20, 'returnType': 'json'},
                    'MSIT_SERVICE_KEY', service_key_name='ServiceKey')
    envelope = payload.get('response', payload)
    if not isinstance(envelope, dict):
        raise ProviderError('BAD_RESPONSE')
    header = envelope.get('header') or {}
    check_provider_code(header.get('resultCode', envelope.get('resultCode')))
    body = envelope.get('body', envelope)
    if not isinstance(body, dict) or 'items' not in body:
        raise ProviderError('BAD_RESPONSE')
    entries = body['items']
    rows = entries.get('item', []) if isinstance(entries, dict) else entries
    if isinstance(rows, dict):
        rows = [rows]
    if rows in (None, ''):
        rows = []
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise ProviderError('BAD_RESPONSE')
    items = []
    for row in rows:
        title = plain(row, 'subject')
        if not title or (query and query.casefold() not in title.casefold()):
            continue
        items.append({'title': title, 'organizer': '과학기술정보통신부', 'department': plain(row, 'deptName'),
                      'posted_on': plain(row, 'pressDt', 20), 'url': public_link(row.get('viewUrl'), ('msit.go.kr',)),
                      'attachment_name': plain(row, 'fileName', 240),
                      'attachment_url': public_link(row.get('fileUrl'), ('msit.go.kr',))})
    return items, len(rows), body.get('totalCount')


def kakao_places(query, page):
    data = fetch(KAKAO, {'query': query, 'page': page, 'size': 5}, 'KAKAO_REST_API_KEY', kakao=True)
    rows = data.get('documents')
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise ProviderError('BAD_RESPONSE')
    items = [{'title': plain(row, 'place_name'), 'address': plain(row, 'road_address_name') or plain(row, 'address_name'),
              'url': public_link(row.get('place_url'), ('place.map.kakao.com',))}
             for row in rows if row.get('place_name')]
    return items, len(rows), data.get('meta', {}).get('total_count')


PROVIDERS = {
    'official_kstartup_announcements': ('K-Startup', kstartup),
    'official_msit_announcements': ('과학기술정보통신부', msit),
    'official_kakao_venues': ('카카오맵', kakao_places),
}


def run_official(tool, query, page=1, *, probe=False):
    source, handler = PROVIDERS[tool]
    try:
        if not isinstance(query, str) or len(query.strip()) > 100 or type(page) is not int or not 1 <= page <= 5:
            raise ProviderError('BAD_ARGUMENT')
        if not query.strip() and handler is kakao_places:
            raise ProviderError('BAD_ARGUMENT')
        items, received, total = handler(query.strip(), page)
        data = {'source': source, 'page': page, 'received_count': received, 'total': total, 'items': items}
        if not items and not probe:
            return {'ok': False, 'error': {'code': 'NO_RESULTS', 'message': ERRORS['NO_RESULTS']}, 'data': data}
        return {'ok': True, 'data': data}
    except ProviderError as error:
        return {'ok': False, 'error': {'code': error.code, 'message': ERRORS[error.code]}, 'source': source}
    except (ValueError, TypeError, AttributeError):
        return {'ok': False, 'error': {'code': 'BAD_RESPONSE', 'message': ERRORS['BAD_RESPONSE']}, 'source': source}
