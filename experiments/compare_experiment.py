"""과제: 개별 체이닝과 선형 탐지의 탐색 비용 비교.

    make compare   (또는 python3 experiments/compare_experiment.py)

- 같은 키, 같은 크기: 두 테이블 모두 M = 4093, 크기 조정 끔 (max_load=None)
- 적재율 α = 0.1, 0.2, ..., 0.9 (1 근처를 보려고 0.95 도 잰다)
- 체이닝은 비교한 노드 수, 선형 탐지는 들여다본 칸 수 (멈춘 빈 칸 포함)
- 성공 탐색: 넣은 키 전부, 실패 탐색: 넣지 않은 URL 2000 개, 무작위 키를 바꿔 10번 평균
- 이론값 (주제 08)
    체이닝     성공 1 + α/2                 실패 α
    선형 탐지  성공 (1/α)·ln(1/(1-α))       실패 1/(1-α)
- 선형 탐지는 차 있는 칸이 이어진 덩어리(1차 군집)의 최대 길이와 평균 길이도 잰다.
- 결과는 results_compare.csv 와 compare.svg
"""

import math
import os

from common import HERE, unique_urls
from hash_table import HashTable
from linear_probing import LinearProbingTable
from svgplot import write_svg

M = 4093
ALPHAS = (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95)
MISSES = 2000
TRIALS = 10


def theory_chaining(a):
    return 1 + a / 2, a


def theory_linear(a):
    if a == 0:
        return 1.0, 1.0
    return (1 / a) * math.log(1 / (1 - a)), 1 / (1 - a)


def run():
    n_max = round(ALPHAS[-1] * M)
    # [체이닝 성공, 체이닝 실패, 선형 성공, 선형 실패, 최대 덩어리, 평균 덩어리]
    sums = [[0.0] * 6 for _ in ALPHAS]
    for trial in range(TRIALS):
        urls = unique_urls(1000 + trial, n_max + MISSES)
        keys, misses = urls[:n_max], urls[n_max:]
        ch = HashTable(capacity=M, max_load=None)
        lp = LinearProbingTable(capacity=M, max_load=None)
        inserted = 0
        for a_i, alpha in enumerate(ALPHAS):
            n = round(alpha * M)
            while inserted < n:          # 같은 키를 같은 순서로 두 테이블에 넣는다
                ch.put(keys[inserted], inserted)
                lp.put(keys[inserted], inserted)
                inserted += 1
            s = sums[a_i]
            s[0] += sum(ch.probe_count(k) for k in keys[:n]) / n
            s[1] += sum(ch.probe_count(k) for k in misses) / MISSES
            s[2] += sum(lp.probe_count(k) for k in keys[:n]) / n
            s[3] += sum(lp.probe_count(k) for k in misses) / MISSES
            cl = lp.clusters()
            s[4] += max(cl)
            s[5] += sum(cl) / len(cl)
    rows = []
    for a_i, alpha in enumerate(ALPHAS):
        avg = [v / TRIALS for v in sums[a_i]]
        rows.append((alpha, round(alpha * M), avg, theory_chaining(alpha), theory_linear(alpha)))
    return rows


def save(rows):
    path = os.path.join(HERE, "results_compare.csv")
    with open(path, "w", encoding="utf-8") as f:
        f.write("alpha,n,method,success_measured,success_theory,fail_measured,fail_theory,"
                "max_cluster,mean_cluster\n")
        for alpha, n, avg, tc, tl in rows:
            f.write("%g,%d,chaining,%.4f,%.4f,%.4f,%.4f,,\n" % (alpha, n, avg[0], tc[0], avg[1], tc[1]))
            f.write("%g,%d,linear,%.4f,%.4f,%.4f,%.4f,%.1f,%.2f\n"
                    % (alpha, n, avg[2], tl[0], avg[3], tl[1], avg[4], avg[5]))

    xs = [r[0] for r in rows]
    curve = [i / 200 for i in range(0, 191)] + [0.955, 0.96]
    blue, orange = "#257de0", "#f47230"
    succ = {
        "title": "성공 탐색", "xlabel": "적재율 α", "ylabel": "평균 비교 횟수",
        "xmax": 1, "ymax": 12, "xticks": [0, 0.2, 0.4, 0.6, 0.8, 1], "yticks": [0, 2, 4, 6, 8, 10, 12],
        "series": [
            {"name": "체이닝", "color": blue, "xs": xs, "measured": [r[2][0] for r in rows],
             "theory": [r[3][0] for r in rows], "theory_curve": [(a, theory_chaining(a)[0]) for a in curve],
             "label_at": 9, "label_dy": 26},
            {"name": "선형 탐지", "color": orange, "xs": xs, "measured": [r[2][2] for r in rows],
             "theory": [r[4][0] for r in rows], "theory_curve": [(a, theory_linear(a)[0]) for a in curve],
             "label_at": 8, "label_dy": -4},
        ],
    }
    fail = {
        "title": "실패 탐색", "xlabel": "적재율 α", "ylabel": "평균 비교 횟수",
        "xmax": 1, "ymax": 60, "xticks": [0, 0.2, 0.4, 0.6, 0.8, 1], "yticks": [0, 10, 20, 30, 40, 50, 60],
        "series": [
            {"name": "체이닝", "color": blue, "xs": xs, "measured": [r[2][1] for r in rows],
             "theory": [r[3][1] for r in rows], "theory_curve": [(a, theory_chaining(a)[1]) for a in curve],
             "label_at": 9, "label_dy": 0},
            {"name": "선형 탐지", "color": orange, "xs": xs, "measured": [r[2][3] for r in rows],
             "theory": [r[4][1] for r in rows], "theory_curve": [(a, theory_linear(a)[1]) for a in curve],
             "label_at": 8, "label_dy": -4},
        ],
    }
    write_svg(os.path.join(HERE, "compare.svg"), [succ, fail], 900, 440,
              "개별 체이닝과 선형 탐지 비교 (같은 키, M = %d)" % M,
              "선: 이론값 · 점: 실험값 (%d번 평균). 체이닝은 비교한 노드 수, 선형 탐지는 들여다본 칸 수. "
              "그래프 위로 넘친 점은 표 참고" % TRIALS,
              [("개별 체이닝", blue), ("선형 탐지", orange)])


def main():
    rows = run()
    save(rows)
    print("M = %d, 실패 탐색 %d회, %d번 평균" % (M, MISSES, TRIALS))
    print("%5s | %-23s | %-23s | %-23s | %-23s | %s"
          % ("α", "체이닝 성공 (실험/이론)", "체이닝 실패 (실험/이론)",
             "선형 성공 (실험/이론)", "선형 실패 (실험/이론)", "최대 덩어리"))
    for alpha, n, avg, tc, tl in rows:
        print("%5g | %10.2f %10.2f | %10.2f %10.2f | %10.2f %10.2f | %10.2f %10.2f | %8.0f"
              % (alpha, avg[0], tc[0], avg[1], tc[1], avg[2], tl[0], avg[3], tl[1], avg[4]))
    print("-> experiments/results_compare.csv, experiments/compare.svg")


if __name__ == "__main__":
    main()
