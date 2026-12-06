# 공식 외부 API 3종 연결

| 구분 | 제공자 | 인증 | 공식 문서 |
|---|---|---|---|
| 후보 조회 | 창업진흥원 K-Startup의 모집 중인 AI·IT 창업 공고 | 공공데이터포털 인증키, `KSTARTUP_SERVICE_KEY` | [활용 신청·명세](https://www.data.go.kr/data/15125364/openapi.do) |
| 공고 상세 정보 | 과학기술정보통신부 사업공고의 원문 URL, 담당부서, 첨부 | 공공데이터포털 인증키, `MSIT_SERVICE_KEY` | [활용 신청·명세](https://www.data.go.kr/data/15074634/openapi.do) |
| 장소 보조 정보 | 카카오맵 키워드 검색의 행사장 주소와 지도 링크 | 카카오 앱 REST API 키, `KAKAO_REST_API_KEY` | [로컬 API 명세](https://developers.kakao.com/docs/ko/local/dev-guide#search-by-keyword) |

1. 공공데이터포털에 로그인한 뒤 두 서비스에서 각각 **활용신청**을 합니다. 승인 후 개발계정의 **일반 인증키(Decoding)**를 해당 환경변수에 입력합니다. 포털에서 같은 키를 부여했다면 두 변수에 같은 값을 넣을 수 있으며, 활용 신청은 서비스별로 해야 합니다.
2. [카카오 앱 설정](https://developers.kakao.com/docs/ko/app-setting/app)에서 앱을 등록하고 [카카오맵 사용 설정](https://developers.kakao.com/docs/ko/kakaomap/common)을 확인합니다. **앱 → 플랫폼 키 → REST API 키** 값을 환경변수에 입력합니다.
3. 프로젝트의 `.env`에 값만 저장하고 서버를 다시 시작합니다. `python verification/check_official_apis.py`는 세 API에 실제 요청을 보내 성공 여부와 수신 건수만 `verification/official-api-live.json`에 기록합니다. 실제 데이터 수신 전에는 실호출 통과로 표시하지 않습니다.

앱의 **공식 API 조회** 또는 Agent 대화로 사용할 수 있습니다. 예시는 “K-Startup 공식 API로 AI 창업 공고 검색”, “과기정통부 공식 API에서 최근 공고 첨부 조회”, “카카오맵에서 코엑스 주소 검색”입니다. 과기정통부의 공식 오퍼레이션은 목록이 제공하는 상세 링크·첨부를 사용하고 키워드는 해당 페이지에만 적용합니다. 장소 결과는 주소 확인 후보로 표시합니다.

호출당 최대 한 페이지를 사용하고, 페이지 선택은 1~5로 제한합니다. 과기정통부 포털은 개발계정 신청 가능 트래픽 10,000을 표시합니다. K-Startup은 서비스 활용신청 화면의 배정 트래픽을 확인합니다. 카카오맵은 앱별 합산 한도가 있으므로 [공식 쿼터](https://developers.kakao.com/docs/ko/getting-started/quota)와 앱 관리 화면을 확인합니다. API 키는 응답과 검증 기록에 쓰지 않으며, 카카오 장소 결과 목록은 실행 로그에 보관하지 않습니다.
