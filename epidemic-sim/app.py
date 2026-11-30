# ============================================================
# app.py — Streamlit 시연 화면  (실행: streamlit run app.py)
# ============================================================
# [공통] 둘이 함께 쓰는 파일.
#   - 충돌을 막기 위해 화면을 "구역별 함수"로 나누고, 각자 자기 함수만 수정한다.
#   - main()의 배치 순서를 바꿀 때는 상의한다.

import time

import matplotlib.pyplot as plt
import streamlit as st

from src.config import DEFAULT_PARAMS, PRESETS
from src.network import make_network
from src.monte_carlo import run_monte_carlo
from src.analysis import summarize
from src.plot_curves import plot_sird, plot_counts_until
from src.plot_network import compute_layout, draw_day


# ------------------------------------------------------------
# [A] 사이드바: 입력 슬라이더 + 시나리오 프리셋
# ------------------------------------------------------------
def draw_sidebar():
    """
    사용자 입력을 받아 params 딕셔너리로 돌려준다.
    반환: DEFAULT_PARAMS와 같은 키를 가진 딕셔너리
    """
    sb = st.sidebar

    # --- 프리셋: 고르면 그 값이 아래 슬라이더의 시작값이 된다 ---
    sb.header("시나리오")
    name = sb.selectbox("감염병 프리셋", ["직접 설정"] + list(PRESETS.keys()))
    base = dict(DEFAULT_PARAMS)              # 원본을 바꾸지 않도록 복사
    if name != "직접 설정":
        base.update(PRESETS[name])           # 프리셋 값으로 덮어쓰기

    params = dict(base)

    sb.header("네트워크")
    params["population"] = sb.slider("인구 수", 20, 500, base["population"], step=10)
    params["n_superspreaders"] = sb.slider("슈퍼전파자 수", 0, 10, base["n_superspreaders"])

    sb.header("감염병 특성")
    params["beta"] = sb.slider("전염률 (접촉 1번당 하루 감염 확률)", 0.0, 0.5, float(base["beta"]), step=0.01)
    params["recovery_days"] = sb.slider("회복 기간 (일)", 1, 21, base["recovery_days"])
    params["fatality"] = sb.slider("치사율", 0.0, 1.0, float(base["fatality"]), step=0.001, format="%.3f")
    params["initial_infected"] = sb.slider("초기 감염자 수", 1, 20, base["initial_infected"])

    sb.header("방역")
    params["quarantine"] = sb.checkbox("격리 켜기", value=base["quarantine"])
    params["trace_depth"] = sb.radio("추적 깊이", [1, 2], index=base["trace_depth"] - 1, horizontal=True)
    params["confirm_delay"] = sb.slider("감염 후 확진까지 (일)", 1, 10, base["confirm_delay"])

    sb.header("실행 설정")
    params["n_runs"] = sb.slider("반복 횟수", 1, 30, base["n_runs"])
    params["beds"] = sb.slider("병상 수", 0, 200, base["beds"], step=5)
    params["seed"] = sb.number_input("seed", value=base["seed"], step=1)

    return params


# ------------------------------------------------------------
# [A] S·I·R·D 곡선 영역
# ------------------------------------------------------------
def draw_curves(mc_result, beds):
    """몬테카를로 결과로 S·I·R·D 곡선을 보여 준다."""
    fig = plot_sird(mc_result, beds=beds)
    st.pyplot(fig)
    plt.close(fig)


# ------------------------------------------------------------
# [B] 요약 수치 + 의료 과부하 경고
# ------------------------------------------------------------
def draw_summary(summary):
    """summarize() 결과를 숫자 카드로 보여 주고, 병상 초과면 경고한다."""
    # 몬테카를로 평균값이라 소수가 나올 수 있으므로 보기 좋게 반올림한다
    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("감염 정점", f"{summary['peak_day']}일차")
    col2.metric("최대 감염자", f"{round(summary['peak_infected'])}명")
    col3.metric("누적 감염률", f"{summary['attack_rate'] * 100:.1f}%")
    col4.metric("사망자", f"{round(summary['deaths'])}명")
    col5.metric("유행 기간", f"{summary['duration']}일")

    # 감염자가 병상 수를 넘은 적이 있으면 경고
    if summary["overload"]:
        st.warning("의료 과부하! 감염자 수가 병상 수를 넘었습니다.")


# ------------------------------------------------------------
# [B] 노드 확산 탭 — 확산 과정을 동적으로 보여 주는 화면
# ------------------------------------------------------------
# 시뮬레이션은 이미 끝났고 매일의 상태가 result["history"]에 기록되어 있다.
# 이 기록을 하루씩 다시 그려서 "퍼져 나가는 모습"을 보여 준다.
def draw_network_tab(graph, result):
    """
    날짜 슬라이더(멈춰 보기)와 재생 버튼(자동으로 퍼지는 모습)으로 확산 과정을 보여 준다.
    result: simulate() 결과 1개 (예: mc_result["runs"][0])
    """
    history = result["history"]
    last_day = len(history) - 1

    # 1. 노드 위치는 한 번만 계산해서 모든 날짜에 같이 쓴다 (노드가 움직이지 않게)
    pos = compute_layout(graph)

    # 2. 왼쪽은 노드 그림, 오른쪽은 그날까지의 곡선. 각각 빈자리를 만들어 둔다
    left, right = st.columns([3, 2])
    network_spot = left.empty()
    curve_spot = right.empty()

    def show(day):
        """day일의 노드 그림과 곡선을 빈자리에 덮어 그린다."""
        fig = draw_day(graph, pos, history[day], result["sources"], title=f"Day {day}")
        network_spot.pyplot(fig)
        plt.close(fig)

        fig = plot_counts_until(result["counts"], day)
        curve_spot.pyplot(fig)
        plt.close(fig)

    # 3. 날짜 슬라이더 (멈춰 보기) + 재생 버튼 (자동 재생)
    day = st.slider("날짜", 0, last_day, 0)
    play = st.button("재생")

    if play:
        # 0일부터 마지막 날까지 하루씩 다시 그린다
        for d in range(last_day + 1):
            show(d)
            time.sleep(0.3)
    else:
        show(day)




# ------------------------------------------------------------
# [공통] 화면 조립
# ------------------------------------------------------------
def main():
    st.title("전염병 확산 시뮬레이터")

    # 1. 사이드바에서 설정값 받기
    params = draw_sidebar()
    seed = int(params["seed"])

    # 2. 네트워크 만들기 → 몬테카를로로 여러 번 실행
    #    seed를 꼭 넘긴다: 안 넘기면 슬라이더를 움직일 때마다 결과가 제멋대로 바뀐다
    graph = make_network(params["population"], params["n_superspreaders"], seed=seed)
    mc_result = run_monte_carlo(graph, params, params["n_runs"], seed=seed)

    # 3. 곡선(A) + 요약 수치(B)
    draw_curves(mc_result, params["beds"])
    summary = summarize(mc_result["mean"], params["population"], params["beds"])
    draw_summary(summary)

    # 4. 확산 과정 재생(B) — 몬테카를로 실행 중 첫 번째 결과 1개를 보여 준다
    st.subheader("확산 과정")
    st.caption(
        f"몬테카를로 {params['n_runs']}번 실행 중 1번째 결과입니다. "
        "실행마다 끝나는 날이 달라서, 위쪽 그래프(가장 늦게 끝난 실행 기준)와 유행 기간이 다를 수 있습니다."
    )
    draw_network_tab(graph, mc_result["runs"][0])


main()
