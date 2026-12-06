# NEXTUP 제출물과 검증 위치

| 범위 | 구현 및 증빙 |
|---|---|
| F3001~F3004 도구 | docs/tools.md, agent/engine.py, agent/tools.py, sources.py, briefs.py |
| F3005~F3011 대화 | agent/criteria.py, agent/engine.py, tests/test_followup.py, verification/checklist-runs.json |
| F3012~F3014 로그 | agent/events.py, agent/storage.py, verification/checklist-runs.json |
| F3015~F3019 계획과 화면 | app/planning.py, plans.py, static, docs/openapi.json, screenshots |
| NF3001~NF3007 | .gitignore, 환경변수 예제, docs/provider-usage.md, 검증 로그 및 화면 |
| 셀프 점검 결과 | NEXTUP_Self_Checklist.xlsx |

`python -m pytest -q`로 자동 테스트를 실행합니다. `python verification/run_checklist.py`는 실제 Agent·도구·저장소와 테스트용 모델을 사용해 재현 가능한 이벤트를 남깁니다. `python verification/check_gms.py`는 유효한 GMS 환경 설정으로 실제 모델 응답, 실행 시간 및 도구 이력을 기록합니다. 두 실행 결과의 시간을 섞어서 비교하지 않습니다.

초기 제출 조건 중 공식 외부 API 3종의 키 발급 및 실호출은 아직 확인되지 않았습니다. 공개 피드 이용 조건과 제출 충족 여부는 docs/provider-usage.md와 셀프체크리스트에 기록했습니다.

공식 인증 API 세 종의 구현과 환경 설정은 `docs/official-apis.md`에 추가했습니다. 실호출 증빙은 `verification/official-api-live.json`의 세 항목이 모두 `LIVE_DATA`인지 확인합니다.
