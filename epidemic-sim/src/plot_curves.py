import os

import matplotlib.pyplot as plt

from src.config import STATES, STATE_COLORS, I, RESULTS_DIR


# ------------------------------------------------------------
# [A] S·I·R·D 곡선
# ------------------------------------------------------------
def plot_sird(mc_result, beds=None, title=""):
    """
    run_monte_carlo() 결과로 날짜별 상태별 평균 곡선을 그린다.
    반환: fig
    """
    fig, ax = plt.subplots(figsize=(8, 4))      # 그림판 하나 만들기
    days = range(len(mc_result["mean"][I]))     # x축: 0일 ~ 마지막 날

    for s in STATES:
        # 1. 평균 곡선 (진한 선)
        ax.plot(days, mc_result["mean"][s], color=STATE_COLORS[s], label=s)
        # 2. 최소~최대 범위 (옅은 띠)
        ax.fill_between(days, mc_result["min"][s], mc_result["max"][s],
                        color=STATE_COLORS[s], alpha=0.2)

    # 3. 병상 수 가로 점선
    if beds is not None:
        ax.axhline(beds, color="orange", linestyle="--", label="beds")

    # 4. 디자인
    ax.set_xlabel("day"); ax.set_ylabel("people"); ax.set_title(title)
    ax.legend()
    return fig



# ------------------------------------------------------------
# [A] 날짜까지만 그린 곡선 — 재생 화면에서 노드 그림과 함께 움직이는 용도
# ------------------------------------------------------------
def plot_counts_until(counts, day):
    """
    simulate() 결과 1개의 counts를 0일부터 day일까지만 그린다.
    (app.py의 재생 버튼에서 하루씩 다시 불러, 곡선이 그려지는 모습을 보여 준다)
    반환: fig
    """
    fig, ax = plt.subplots(figsize=(6, 4))
    total_days = len(counts[I])                  # 전체 날짜 수 (축 고정용)
    days = range(day + 1)                        # 0일 ~ day일

    for s in STATES:
        ax.plot(days, counts[s][:day + 1], color=STATE_COLORS[s], label=s)

    # 축을 전체 기간, 전체 인원으로 고정 -> 재생 중에 그래프 틀이 흔들리지 않음
    population = sum(counts[s][0] for s in STATES)
    ax.set_xlim(0, total_days - 1)
    ax.set_ylim(0, population)

    ax.set_xlabel("day"); ax.set_ylabel("people"); ax.set_title(f"day {day}")
    ax.legend(loc="upper right")
    return fig


# ------------------------------------------------------------
# [A] 그림 저장 (그냥 나중에 발표자료로 쓰기 위해)
# ------------------------------------------------------------
def save_figure(fig, filename):
    """fig를 results/filename 으로 저장한다."""
    # 프로젝트 폴더(epidemic-sim) 기준의 results 폴더 경로
    project_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    folder = os.path.join(project_dir, RESULTS_DIR)

    os.makedirs(folder, exist_ok=True)               # 폴더가 없으면 만들기
    fig.savefig(os.path.join(folder, filename), dpi=150, bbox_inches="tight")


