# 외부 데이터 출처와 호출 한도

확인일은 2026-11-20(한국 시간)입니다. 아래 한도는 현재 코드의 호출 상한입니다. 제공자 공식 쿼터를 찾지 못한 인터페이스는 미공개 또는 미확인으로 표시합니다.

|출처|사용 인터페이스|제공자 문서와 조건|NEXTUP 호출 상한|
|---|---|---|---|
|Devpost|[공개 목록 JSON](https://devpost.com/api/hackathons)|[공개 서비스 약관](https://info.devpost.com/legal/devpost/terms-of-service). 이 목록의 문서화된 개발자 쿼터와 별도 이용 허용 범위는 미확인.|갱신당 20페이지, 페이지 간 1초|
|HackerEarth|[공개 행사 피드](https://www.hackerearth.com/chrome-extension/events/)|[공식 서비스 약관](https://www.hackerearth.com/terms-of-service). 해당 공개 피드의 쿼터와 별도 API 계약은 미확인.|갱신당 1회|
|K-Startup|[공식 모집 중 RSS](https://www.k-startup.go.kr/web/contents/rss/bizpbanc-ongoing.do)|[K-Startup](https://www.k-startup.go.kr). 공개 RSS 목록을 사용하며 별도 개발자 쿼터와 대량 재배포 조건은 미확인.|갱신당 1회|
|위비티|[공개 IT 분야 목록](https://www.wevity.com/)|공개 목록 HTML을 사용. 자동 조회·재배포 이용 허용 범위와 공식 쿼터는 미확인.|갱신당 5페이지, 페이지 간 3초|
|SSAFY GMS|환경변수에 지정된 교육용 모델 엔드포인트|배정된 키의 교육용 범위와 계정별 한도를 적용. 키와 계정 할당량은 제출물에 포함하지 않음.|대화당 모델 6회, 재계획 3회. 429는 화면에 안내하고 해당 요청을 중단.|

- 공개 HTTP 목록 갱신은 프로세스별 최소 60초 간격으로 제한합니다. 정기 갱신은 한국 시간 하루 한 번이며 전체 출처 실패 시 시도 횟수를 제한합니다. 401·403·406·429를 받은 출처의 페이지 조회는 중단합니다.
- 저장 카탈로그에는 대회명·주최사·일정 등 필요한 항목과 원문 링크를 보관합니다. 화면에 출처와 확인 시각을 제공합니다.
- 개발자 키 발급 및 예제 호출이 완료된 공식 외부 대회 API 3종은 확보되지 않았습니다. 현재 공개 JSON·RSS·HTML 연결과 키가 있는 GMS는 별도로 기록합니다.
