# ============================================================
# simulation.py — 시뮬레이션 엔진                     담당: [A]
# ============================================================
# 작업 규칙
#   1. 이 파일은 A만 수정한다. (첫날 최소 버전은 B와 함께 작성하고, 이후는 A가 관리)
#   2. 격리 기능은 B의 tracing.py에 있고, 여기서는 quarantine_step()을 한 줄로 호출만 한다.
#   3. simulate()의 반환 형식과 아래 공용 변수의 의미는 B도 쓰므로, 바꿀 때는 반드시 상의하고
#      CLAUDE.md 10절도 고친다.
#   4. 기능 하나를 끝낼 때마다 main에 병합하고, 작업 전에는 git pull 로 최신 코드를 받는다.
#   5. 병합한 뒤에는 pytest 로 tests/test_basic.py 를 실행해 깨진 곳이 없는지 확인한다.
#
# 함수들이 같이 쓰는 변수 (이름 확정)
#   states       = {사람: S/I/R/D/Q}       현재 각 사람의 상태
#   infected_day = {사람: 감염된 날짜}       회복·확진 시점 계산용
#   infected_by  = {사람: 감염시킨 사람}     감염 경로 (최초 감염자는 None)
#   day          = 오늘 날짜 (0부터 시작)
#   rng          = 난수 생성기 (random.Random(seed)). 난수는 반드시 rng로만 뽑는다 → 같은 seed면 같은 결과
#
# 확정 규칙
#   - S인 사람만 감염된다. I(이미 감염), R(면역), D, Q는 다시 감염되지 않는다.
#   - 격리(Q)는 "전파만 막는다". Q는 감염시키지도, 감염되지도 않는다. (확산 BFS에서 빠짐)
#   - 감염된 채 격리된 Q(= infected_day에 있는 Q)는 병이 계속 진행되어,
#     감염 후 recovery_days가 지나면 I와 똑같이 R 또는 D가 된다. (progress_step)
#   - 감염되지 않은 채 격리된 Q(S 출신)는 해제 없이 끝까지 Q로 남는다.
#   - I가 0명이고, 감염된 Q도 남아 있지 않으면 종료한다.
#
# 주의: BFS는 networkx 함수(bfs_tree 등)를 쓰지 말고 collections.deque 로 직접 구현한다.

import random
from collections import deque

from src.config import S, I, R, D, Q, STATES
from src.tracing import quarantine_step   # [B]가 만든 격리 기능


# ------------------------------------------------------------
# [A] 반복문 뼈대
# ------------------------------------------------------------
def simulate(graph, beta, recovery_days, fatality, initial_infected,
             quarantine=False, trace_depth=1, confirm_delay=3, seed=None):
    """
    감염병 확산을 하루 단위로 시뮬레이션한다.

    반환 (이 모양은 확정, B도 쓰므로 바꿀 때 상의):
    {
      "counts": {S: [...], I: [...], R: [...], D: [...], Q: [...]},  # 날짜별 상태별 인원 수
      "history": [ {사람: 상태, ...}, ... ],                       # 날짜별 모든 사람의 상태
      "infected_by": {사람: 감염시킨 사람, ...},                    # 감염 경로
      "sources": [...],                                            # 최초 감염자 목록
    }
    """
    rng = random.Random(seed)       # 주사위는 여기서 한 번만 만든다

    states = {}
    for person in graph.nodes:
        states[person] = S          # 처음엔 모두 S
    infected_day = {}
    infected_by = {}

    sources = rng.sample(list(graph.nodes), initial_infected)
    for person in sources:
        states[person] = I
        infected_day[person] = 0     # 0일째 감염
        infected_by[person] = None   # 최초 감염자는 감염시킨 사람이 없음

    counts = {}
    for state in STATES:
        counts[state] = []           # {S: [], I: [], R: [], D: [], Q: []} 형태
    history = []

    day = 0
    record_day(states, counts, history)       # 0일째 기록

    # I가 남아 있거나, 아직 회복 또는 사망하지 않은 감염된 Q가 남아 있으면 계속
    while (counts[I][-1] > 0 or has_infected_q(states, infected_day)) and day < 1000:
        day += 1
        spread_step(graph, states, infected_day, infected_by, day, beta, rng)
        progress_step(states, infected_day, day, recovery_days, fatality, rng)
        if quarantine:
            quarantine_step(graph, states, infected_day, day, confirm_delay, trace_depth)
        record_day(states, counts, history)   # 오늘 기록

    return {
    "counts": counts,
    "history": history,
    "infected_by": infected_by,
    "sources": sources,
}


# ------------------------------------------------------------
# [A] 하루 기록
# ------------------------------------------------------------
def record_day(states, counts, history):
    """오늘의 상태별 인원 수를 counts에, 모든 사람 상태의 복사본을 history에 추가한다."""
    for state in STATES:                        # S, I, R, D, Q 차례로
        n = 0
        for person in states:
            if states[person] == state:
                n += 1
        counts[state].append(n)                 # 그 상태 리스트 끝에 오늘 인원 추가

    history.append(states.copy())


# ------------------------------------------------------------
# [A] 확산: S → I  (확산 BFS)
# ------------------------------------------------------------
def spread_step(graph, states, infected_day, infected_by, day, beta, rng):
    """
    오늘의 감염자(I)에서 이웃을 살펴 S인 사람을 beta 확률로 I로 바꾼다.
    반환: 오늘 새로 감염된 사람 목록
    """
    new_infected = []
    # 1. 오늘 아침 기준 감염자만 큐에 넣기 (Q는 states가 Q라서 자동으로 빠짐)
    queue = deque()
    for person in graph.nodes:
        if states[person] == I:      # Q는 감염됐어도 퍼뜨리지 않으므로 넣지 않음
            queue.append(person)

    # 2. 하나씩 꺼내 이웃 확인
    while queue:
        person = queue.popleft()
        for nb in graph.neighbors(person):
            if states[nb] == S:              # S만 감염 가능 (I, R, D, Q는 건너뜀)
                if rng.random() < beta:
                    states[nb] = I
                    infected_day[nb] = day
                    infected_by[nb] = person

                    new_infected.append(nb) # 큐에 넣으면 큰일남(하루 동안 연쇄 감영)

    return new_infected


# ------------------------------------------------------------
# [A] 회복·사망: I(또는 감염된 Q) → R / D
# ------------------------------------------------------------
def progress_step(states, infected_day, day, recovery_days, fatality, rng):
    """
    감염 후 recovery_days가 지난 I를 fatality 확률로 D, 아니면 R로 바꾼다.
    감염된 채 격리된 Q도 똑같이 판정한다. (격리는 전파만 막고, 병은 계속 진행된다)
    """
    for person in states:                      # 모든 사람을 한 명씩
        if states[person] == I or is_infected_q(states, infected_day, person):   # I + 감염된 Q
            if day - infected_day[person] >= recovery_days:   # 회복 기간이 다 찼으면
                if rng.random() < fatality:
                    states[person] = D
                else:
                    states[person] = R


# ------------------------------------------------------------
# [A] 감염된 Q 확인 (progress_step, simulate 종료 조건에서 사용)
# ------------------------------------------------------------
def is_infected_q(states, infected_day, person):
    """person이 '감염된 채 격리된 사람'이면 True. (감염된 적 있으면 infected_day에 있음)"""
    return states[person] == Q and person in infected_day


def has_infected_q(states, infected_day):
    """아직 회복·사망하지 않은 감염된 Q가 한 명이라도 있으면 True."""
    for person in states:
        if is_infected_q(states, infected_day, person):
            return True
    return False
