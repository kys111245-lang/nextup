# NEXTUP 도구 정의서

성공 응답은 `ok: true`와 `data`, 실패는 `ok: false`와 `error.code` 및 `error.message`를 반환합니다. 조회 기준일은 서버의 한국 시간입니다.

## 등록 도구

### search_contest_evidence

로컬 카탈로그 또는 팀 설정 조회

대회명·주최기관 키워드로 공개 공고의 주최사·링크·진행 방식과 저장된 근거를 찾는다.

```json
{
  "type": "object",
  "properties": {
    "query": {
      "type": "string",
      "maxLength": 100
    }
  },
  "required": [
    "query"
  ],
  "additionalProperties": false
}
```

### search_contests

로컬 카탈로그 또는 팀 설정 조회

현재 필터를 유지하며 실제 AI·IT 대회 후보 목록을 검색한다. 인사·도움말에는 호출하지 않는다.

```json
{
  "type": "object",
  "properties": {
    "query": {
      "type": "string",
      "maxLength": 100
    },
    "sort": {
      "type": "string",
      "enum": [
        "recommended",
        "deadline",
        "latest"
      ]
    },
    "as_of": {
      "type": "string",
      "description": "사용자가 지정한 조회 기준일(YYYY-MM-DD). 지정하지 않았으면 생략."
    },
    "constraints": {
      "type": "object",
      "properties": {
        "kind": {
          "default": "all",
          "enum": [
            "all",
            "contest",
            "hackathon"
          ],
          "title": "Kind",
          "type": "string"
        },
        "field": {
          "default": "all",
          "enum": [
            "all",
            "AI",
            "IT"
          ],
          "title": "Field",
          "type": "string"
        },
        "country": {
          "default": "all",
          "enum": [
            "all",
            "kr",
            "global"
          ],
          "title": "Country",
          "type": "string"
        },
        "mode": {
          "default": "all",
          "enum": [
            "all",
            "online",
            "offline",
            "hybrid"
          ],
          "title": "Mode",
          "type": "string"
        },
        "ai_only": {
          "default": false,
          "title": "Ai Only",
          "type": "boolean"
        },
        "remaining_gt": {
          "anyOf": [
            {
              "maximum": 365,
              "minimum": 0,
              "type": "integer"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Remaining Gt"
        },
        "duration_gt": {
          "anyOf": [
            {
              "maximum": 365,
              "minimum": 0,
              "type": "integer"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Duration Gt"
        },
        "team_size": {
          "anyOf": [
            {
              "maximum": 30,
              "minimum": 1,
              "type": "integer"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Team Size"
        },
        "include_unknown": {
          "default": false,
          "title": "Include Unknown",
          "type": "boolean"
        },
        "sort": {
          "default": "recommended",
          "enum": [
            "recommended",
            "deadline",
            "latest"
          ],
          "title": "Sort",
          "type": "string"
        }
      },
      "required": [],
      "additionalProperties": false
    }
  },
  "required": [],
  "additionalProperties": false
}
```

### summarize_contest

외부 공고·GMS 호출

선택한 대회 공고 원문을 읽고 요약·제출물·규격·일정·평가·준비 체크리스트를 근거와 함께 분석한다. 요약이나 제출물을 물으면 사용한다.

```json
{
  "type": "object",
  "properties": {
    "contest_id": {
      "type": "string"
    }
  },
  "required": [
    "contest_id"
  ],
  "additionalProperties": false
}
```

### get_contest_detail

로컬 카탈로그 또는 팀 설정 조회

검색 결과의 ID로 공고 상세와 확인된 근거를 조회한다. 규정 없는 값을 생성하지 않는다.

```json
{
  "type": "object",
  "properties": {
    "contest_id": {
      "type": "string"
    }
  },
  "required": [
    "contest_id"
  ],
  "additionalProperties": false
}
```

### check_team_fit

로컬 카탈로그 또는 팀 설정 조회

저장된 팀 환경으로 후보들의 인원·마감·AI 규정·자격을 코드로 판정한다. 맞춤 추천 전에 필요하다.

```json
{
  "type": "object",
  "properties": {
    "contest_ids": {
      "type": "array",
      "items": {
        "type": "string"
      },
      "minItems": 1,
      "maxItems": 12
    }
  },
  "required": [
    "contest_ids"
  ],
  "additionalProperties": false
}
```

### compare_contests

로컬 카탈로그 또는 팀 설정 조회

둘 이상 후보의 일정·참가조건을 비교할 때 사용한다.

```json
{
  "type": "object",
  "properties": {
    "contest_ids": {
      "type": "array",
      "items": {
        "type": "string"
      },
      "minItems": 1,
      "maxItems": 12
    }
  },
  "required": [
    "contest_ids"
  ],
  "additionalProperties": false
}
```

### refresh_contests

외부 공개 피드 조회

사용자가 최신 목록 갱신을 요청한 경우에만 공개 출처를 조회한다. 목록 확인용 검색과 다르다.

```json
{
  "type": "object",
  "properties": {},
  "required": [],
  "additionalProperties": false
}
```

## 공식 인증 API 도구

### official_kstartup_announcements

외부 API · K-Startup

공식 K-Startup API에서 모집 중인 AI·IT 창업 공고를 검색한다. 창업 지원·공모를 명시적으로 요청할 때 사용한다.

```json
{
  "type": "object",
  "properties": {
    "query": {
      "type": "string",
      "maxLength": 100
    },
    "page": {
      "type": "integer",
      "minimum": 1,
      "maximum": 5
    }
  },
  "required": [
    "query"
  ],
  "additionalProperties": false
}
```

### official_msit_announcements

외부 API · 과학기술정보통신부

과기정통부 공식 사업공고에서 원문·담당부서·첨부를 조회한다. 제목 키워드는 조회한 페이지 안에서 적용한다.

```json
{
  "type": "object",
  "properties": {
    "query": {
      "type": "string",
      "maxLength": 100
    },
    "page": {
      "type": "integer",
      "minimum": 1,
      "maximum": 5
    }
  },
  "required": [
    "query"
  ],
  "additionalProperties": false
}
```

### official_kakao_venues

외부 API · 카카오맵

카카오 로컬 공식 API로 명시된 국내 행사장 이름을 검색해 주소와 지도 링크를 제공한다. 장소 후보를 대회의 확정 장소로 단정하지 않는다.

```json
{
  "type": "object",
  "properties": {
    "query": {
      "type": "string",
      "maxLength": 100
    },
    "page": {
      "type": "integer",
      "minimum": 1,
      "maximum": 5
    }
  },
  "required": [
    "query"
  ],
  "additionalProperties": false
}
```
