"""6단계: 적재율에 따른 개별 체이닝의 탐색 비용.

    make experiment   (또는 python3 experiments/probe_experiment.py)

- 칸 수 M = 4093 으로 고정한 HashTable(max_load=None) 에 무작위 URL 을 넣는다.
- 적재율 α = n/M 을 0.25 부터 4 까지 바꿔 가며
  성공 탐색: 넣은 키 전부를 찾을 때 비교한 노드 수의 평균
  실패 탐색: 넣지 않은 URL 2000 개를 찾을 때 비교한 노드 수의 평균
- 주제 08 의 이론값: 성공 ≈ 1 + α/2, 실패 ≈ α
- 무작위 키를 바꿔 5 번 되풀이한 평균. 결과는 results.csv 와 probe_chaining.svg
"""

import os

from common import HERE, unique_urls
from hash_table import HashTable
from svgplot import write_svg

M = 4093
ALPHAS = (0.25, 0.5, 0.75, 1, 1.5, 2, 3, 4)
MISSES = 2000
TRIALS = 5


def run():
    n_max = round(ALPHAS[-1] * M)
    sums = [[0.0, 0.0] for _ in ALPHAS]
    for trial in range(TRIALS):
        urls = unique_urls(trial, n_max + MISSES)
        keys, misses = urls[:n_max], urls[n_max:]
        t = HashTable(capacity=M, max_load=None)
        inserted = 0
        for a_i, alpha in enumerate(ALPHAS):
            n = round(alpha * M)
            while inserted < n:
                t.put(keys[inserted], inserted)
                inserted += 1
            succ = sum(t.probe_count(k) for k in keys[:n]) / n
            fail = sum(t.probe_count(k) for k in misses) / MISSES
            sums[a_i][0] += succ
            sums[a_i][1] += fail
    rows = []
    for a_i, alpha in enumerate(ALPHAS):
        rows.append((alpha, round(alpha * M), sums[a_i][0] / TRIALS, 1 + alpha / 2,
                     sums[a_i][1] / TRIALS, alpha))
    return rows


def save(rows):
    with open(os.path.join(HERE, "results.csv"), "w", encoding="utf-8") as f:
        f.write("alpha,n,success_measured,success_theory,fail_measured,fail_theory\n")
        for alpha, n, sm, st, fm, ft in rows:
            f.write("%g,%d,%.4f,%.4f,%.4f,%.4f\n" % (alpha, n, sm, st, fm, ft))

    xs = [r[0] for r in rows]
    curve = [i / 20 for i in range(0, 81)]
    panel = {
        "title": "개별 체이닝 · M = %d" % M,
        "xlabel": "적재율 α = n / M",
        "ylabel": "비교한 노드 수 (평균)",
        "xmax": 4, "ymax": 4.5,
        "xticks": [0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4],
        "yticks": [0, 1, 2, 3, 4],
        "series": [
            {"name": "성공 탐색", "color": "#257de0", "xs": xs,
             "theory": [r[3] for r in rows], "measured": [r[2] for r in rows],
             "theory_curve": [(a, 1 + a / 2) for a in curve], "label_at": 6, "label_dy": 34},
            {"name": "실패 탐색", "color": "#f47230", "xs": xs,
             "theory": [r[5] for r in rows], "measured": [r[4] for r in rows],
             "theory_curve": [(a, a) for a in curve], "label_at": 6, "label_dy": -4},
        ],
    }
    write_svg(os.path.join(HERE, "probe_chaining.svg"), [panel], 640, 440,
              "적재율에 따른 탐색 비용 (개별 체이닝)",
              "선: 이론값 (성공 1 + α/2, 실패 α) · 점: 실험값 (무작위 URL, %d회 평균)" % TRIALS,
              [("성공 탐색", "#257de0"), ("실패 탐색", "#f47230")])


def main():
    rows = run()
    save(rows)
    print("M = %d, 실패 탐색 %d회, %d번 평균" % (M, MISSES, TRIALS))
    print("%6s %7s | %10s %10s | %10s %10s" % ("적재율", "n", "성공(실험)", "성공(이론)", "실패(실험)", "실패(이론)"))
    for alpha, n, sm, st, fm, ft in rows:
        print("%6g %7d | %10.2f %10.2f | %10.2f %10.2f" % (alpha, n, sm, st, fm, ft))
    print("-> experiments/results.csv, experiments/probe_chaining.svg")


if __name__ == "__main__":
    main()
