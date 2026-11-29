# 과제2 · 에이전트와 함께 만드는 URL 단축기

2026-2 **고급알고리즘**(SIT2001-01) 과제2의 **시작 저장소**입니다.
채팅창에 묻고 복사·붙여넣기 하던 방식에서 벗어나, Codespace 안의 에이전트가
저장소를 읽고, 파일을 고치고, 테스트를 직접 돌리게 하는 방법을 익힙니다.

- 과제 안내: [lec-algorithm.github.io/lecture/article/hw2-2026](https://lec-algorithm.github.io/lecture/article/hw2-2026/)
- 수업 슬라이드: [lec-algorithm.github.io/lecture/slides/hw2-2026](https://lec-algorithm.github.io/lecture/slides/hw2-2026/)
- 해시 테이블 복습: [주제 08 해시 테이블](https://lec-algorithm.github.io/lecture/course/topic-08-hashing/)

## 시작하기

1. 이 저장소 상단의 **Use this template** → **Create a new repository**
2. 저장소 이름은 `algorithms-hw2`처럼 정합니다. 공개(Public)로 만듭니다.
3. 만들어진 **내 저장소**에서 **Code** → **Codespaces** 탭 → **Create codespace on main**
4. 왼쪽 막대의 Copilot 아이콘을 눌러 채팅 창을 열고, 창 아래쪽에서 **Agent** 모드를 고릅니다.

## 들어 있는 것

| 파일 | 하는 일 |
| --- | --- |
| `SPEC.md` | 명세 틀. 에이전트가 초안을 쓰고 **본인이 고칩니다** |
| `src/` · `tests/` · `experiments/` | 비어 있습니다. 수업에서 채웁니다 |
| `tools/catchup.sh` | 수업 중 놓친 단계를 따라잡는 스크립트 |
| `Makefile` | `make test` · `make serve` · `make experiment` |

정답 코드는 들어 있지 않습니다. 에이전트는 작업 공간의 파일을 읽으므로, 정답이
옆에 있으면 그대로 베껴 와서 연습이 되지 않습니다.

## 명령

컨테이너 안(Codespaces 터미널)에서 실행합니다.

| 하고 싶은 것 | 명령 |
| --- | --- |
| 테스트 | `make test` |
| 웹 서버 (포트 8000) | `make serve` |
| 충돌 실험 | `make experiment` |
| 놓친 단계 따라잡기 | `sh tools/catchup.sh <단계 번호>` |

외부 라이브러리는 쓰지 않습니다. Python 표준 모듈만으로 충분합니다.

## 로컬에서 하기

```sh
git clone https://github.com/<본인 계정>/<내 저장소>.git
cd <내 저장소>
docker compose up -d
docker compose exec lab bash
```

**이후 모든 `docker compose` 명령은 이 폴더에서 칩니다.**

---

## 과제2 결과 (이 저장소)

| 파일 | 내용 |
| --- | --- |
| `SPEC.md` | 에이전트 초안을 직접 고친 명세. 7절에 고친 것 요약 |
| `PLAN.md` | 구현 계획 (초안의 dict, 해시값 코드, 테스트 순서를 고침) |
| `.github/copilot-instructions.md` | 에이전트가 요청마다 읽는 규칙 파일 |
| `src/base62.py` | base62 `encode` / `decode` |
| `src/hash_table.py` | 개별 체이닝 `HashTable` (호너 해시, 연결 리스트, 소수 크기로 늘리기) |
| `src/linear_probing.py` | 과제: 선형 탐지 `LinearProbingTable` (같은 인터페이스, 지운 자리 표시) |
| `src/shortener.py` | 단축기. 코드 = 일련번호의 base62, 테이블은 바꿔 끼울 수 있음 |
| `src/server.py` | `http.server` 웹 서비스. `/`, `/table`, `/linear`, `/linear/table` |
| `tests/` | 110개 테스트. 단축기 테스트는 두 테이블 모두에서 돈다. `test_rules.py` 는 `src/` 의 dict·set·hash() 사용을 잡는다 |
| `experiments/probe_experiment.py` | 6단계: 체이닝, 적재율 0.25~4 → `results.csv`, `probe_chaining.svg` |
| `experiments/compare_experiment.py` | 과제: 체이닝 vs 선형 탐지, 적재율 0.1~0.95 → `results_compare.csv`, `compare.svg` |

```sh
make test         # 전체 테스트
make serve        # http://localhost:8000  (Codespaces: 포트 탭에서 8000)
make experiment   # 두 실험 모두 (약 10초)
```

### 실험 요약 (M = 4093, 무작위 URL)

체이닝은 비교한 노드 수, 선형 탐지는 들여다본 칸 수(멈춘 빈 칸 포함)의 평균입니다.

| 적재율 α | 체이닝 성공 | 체이닝 실패 | 선형 탐지 성공 (이론) | 선형 탐지 실패 (이론) |
| --- | --- | --- | --- | --- |
| 0.5 | 1.25 | 0.50 | 1.50 (1.50) | 2.53 (2.50) |
| 0.7 | 1.35 | 0.70 | 2.18 (2.17) | 6.01 (6.06) |
| 0.8 | 1.40 | 0.81 | 2.98 (3.00) | 12.43 (13.00) |
| 0.9 | 1.45 | 0.91 | 5.37 (5.50) | 45.65 (50.50) |

![비교 그래프](experiments/compare.svg)
