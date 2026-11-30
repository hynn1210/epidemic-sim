# ============================================================
# test_basic.py — 기본 테스트                         담당: [공통]
# ============================================================
# 실행: 프로젝트 맨 위 폴더에서  pytest
# main에 병합한 뒤에는 꼭 실행해서 깨진 곳이 없는지 확인한다.

import random

import networkx as nx

from src.config import S, I, R, D, Q, STATES
from src.network import make_network
from src.simulation import simulate, spread_step
from src.tracing import trace_contacts


# 테스트에서 같이 쓰는 기본 설정 (인구 200명, 슈퍼전파자 3명)
POPULATION = 200


def make_test_graph():
    return make_network(POPULATION, 3, seed=42)


# ------------------------------------------------------------
# [공통]
# ------------------------------------------------------------
def test_same_seed_same_result():
    """같은 seed로 두 번 실행하면 결과가 똑같아야 한다."""
    graph = make_test_graph()
    r1 = simulate(graph, 0.1, 7, 0.05, 3, quarantine=True, seed=7)
    r2 = simulate(graph, 0.1, 7, 0.05, 3, quarantine=True, seed=7)
    assert r1["counts"] == r2["counts"]
    assert r1["infected_by"] == r2["infected_by"]


def test_low_beta_dies_out():
    """전염률이 아주 낮으면(감염자 1명이 평균 1명 미만 감염) 유행이 금방 사그라들어야 한다."""
    # 0.01 × 친구 4명 × 7일 ≈ 0.3명 → 1명보다 훨씬 적다
    graph = make_test_graph()
    result = simulate(graph, 0.01, 7, 0.05, 3, seed=1)
    total_infected = len(result["infected_by"])   # 감염된 적 있는 모든 사람
    assert total_infected < POPULATION * 0.1      # 인구의 10%도 감염되지 않아야 함
    assert result["counts"][I][-1] == 0           # 끝날 때 감염자 0명


def test_population_conserved():
    """매일 S + I + R + D + Q 합이 인구 수와 같아야 한다."""
    graph = make_test_graph()
    for quarantine in (False, True):
        counts = simulate(graph, 0.2, 7, 0.05, 3, quarantine=quarantine, seed=3)["counts"]
        for day in range(len(counts[I])):
            total = 0
            for s in STATES:
                total += counts[s][day]
            assert total == POPULATION


# ------------------------------------------------------------
# [A]
# ------------------------------------------------------------
def test_spread_beta_zero():
    """전염률이 0이면 아무도 새로 감염되지 않아야 한다."""
    graph = make_test_graph()
    result = simulate(graph, 0.0, 7, 0.05, 3, seed=1)
    assert max(result["counts"][I]) == 3          # 처음 3명에서 늘지 않음
    assert len(result["infected_by"]) == 3        # 감염된 사람도 처음 3명뿐


def test_spread_beta_one():
    """전염률이 1이면 감염자의 이웃(S)이 모두 감염되어야 한다."""
    graph = nx.path_graph(5)                      # 0 - 1 - 2 - 3 - 4
    states = {person: S for person in graph.nodes}
    states[2] = I                                 # 가운데 사람만 감염
    infected_day = {2: 0}
    infected_by = {2: None}

    new = spread_step(graph, states, infected_day, infected_by, 1, 1.0, random.Random(0))

    assert sorted(new) == [1, 3]                  # 바로 옆 두 사람만 감염
    assert states[1] == I and states[3] == I
    assert states[0] == S and states[4] == S      # 같은 날 연쇄 감염은 없어야 함
    assert infected_by[1] == 2 and infected_day[1] == 1


# ------------------------------------------------------------
# [B]
# ------------------------------------------------------------
def test_trace_depth():
    """일렬로 연결된 5명(nx.path_graph(5))에서 깊이 1, 2일 때 찾는 사람이 맞아야 한다."""
    graph = nx.path_graph(5)                      # 0 - 1 - 2 - 3 - 4
    # 결과에는 확진자 본인도 들어 있다 (본인은 이미 Q라서 다시 바뀌지 않음)
    assert trace_contacts(graph, [0], 1) == {0, 1}
    assert trace_contacts(graph, [0], 2) == {0, 1, 2}
    assert trace_contacts(graph, [2], 1) == {1, 2, 3}
    assert trace_contacts(graph, [0, 4], 1) == {0, 1, 3, 4}
