
# ============================================================
# plot_network.py — 노드 확산 그림                    담당: [B]
# ============================================================
# 모든 그림 함수는 matplotlib의 fig를 돌려준다.
#   → app.py에서는 st.pyplot(fig) 또는 재생용 빈자리(st.empty)에 표시
# 확산 과정은 app.py에서 날짜 슬라이더 + 재생 버튼으로 draw_day()를 하루씩 다시 그려서 보여 준다.

import matplotlib.pyplot as plt
import networkx as nx
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from src.config import STATE_COLORS


# ------------------------------------------------------------
# [B] 노드 위치 고정
# ------------------------------------------------------------
def compute_layout(graph, seed=42):
    """
    노드 위치를 한 번만 계산한다. 이후 모든 그림에서 이 위치(pos)를 재사용한다.
    (매번 새로 계산하면 날짜마다 노드가 움직여서 비교가 안 됨)

    반환: pos = {사람: (x, y)}
    """

    # spring_layout으로 노드 사이의 위치 계산
    # seed를 고정하면 같은 그래프에서 항상 같은 위치가 나온다.
    pos = nx.spring_layout(graph, seed=seed)

    return pos


# ------------------------------------------------------------
# [B] 특정 날짜의 노드 그림
# ------------------------------------------------------------
def draw_day(graph, pos, day_states, sources, title=""):
    """
    하루의 상태(history[날짜])로 노드를 색칠해 그린다.
    재생 버튼에서 하루씩 반복해서 부르므로, 그림 한 장만 만들고 돌려준다.

    graph      : 사람들의 친구 관계 그래프
    pos        : compute_layout()에서 계산한 노드 위치
    day_states : 특정 날짜의 사람별 상태 딕셔너리
    sources    : 최초 감염자 목록
    title      : 그래프 제목

    반환: fig
    """

    # --------------------------------------------------------
    # 1. 입력 데이터 확인
    # --------------------------------------------------------

    # 그래프의 모든 노드가 day_states에 존재하는지 확인
    missing_nodes = [
        person for person in graph.nodes
        if person not in day_states
    ]

    if missing_nodes:
        raise ValueError(
            f"day_states에 상태가 없는 노드가 있습니다: {missing_nodes}"
        )

    # 그래프의 모든 노드가 pos에 존재하는지 확인
    missing_positions = [
        person for person in graph.nodes
        if person not in pos
    ]

    if missing_positions:
        raise ValueError(
            f"pos에 위치가 없는 노드가 있습니다: {missing_positions}"
        )

    # --------------------------------------------------------
    # 2. 노드별 시각화 데이터 준비
    # --------------------------------------------------------

    nodes = list(graph.nodes)

    # 각 노드의 현재 상태에 맞는 색상
    node_colors = []

    # 친구 수에 비례하는 노드 크기
    node_sizes = []

    # 최초 감염자는 테두리를 주황색으로 표시
    source_set = set(sources)

    node_edge_colors = []
    node_line_widths = []

    for person in nodes:

        # 현재 상태
        state = day_states[person]

        # 상태에 맞는 색상
        if state not in STATE_COLORS:
            raise ValueError(
                f"알 수 없는 상태입니다: {state}"
            )

        node_colors.append(STATE_COLORS[state])

        # 친구 수가 많을수록 노드를 크게 표시
        degree = graph.degree(person)
        size = 80 + degree * 18

        node_sizes.append(size)

        # 최초 감염자 여부에 따라 테두리 설정
        if person in source_set:
            node_edge_colors.append("orange")
            node_line_widths.append(2.5)

        else:
            node_edge_colors.append("white")
            node_line_widths.append(0.7)

    # --------------------------------------------------------
    # 3. 그림 생성
    # --------------------------------------------------------

    fig, ax = plt.subplots(figsize=(10, 8))

    # --------------------------------------------------------
    # 4. 친구 관계 선 그리기
    # --------------------------------------------------------

    nx.draw_networkx_edges(
        graph,
        pos,
        ax=ax,
        edge_color="gray",
        width=0.7,
        alpha=0.35
    )

    # --------------------------------------------------------
    # 5. 노드 그리기
    # --------------------------------------------------------

    nx.draw_networkx_nodes(
        graph,
        pos,
        ax=ax,
        nodelist=nodes,
        node_color=node_colors,
        node_size=node_sizes,
        edgecolors=node_edge_colors,
        linewidths=node_line_widths
    )

    # --------------------------------------------------------
    # 6. 제목 및 범례
    # --------------------------------------------------------

    if title:
        ax.set_title(title, fontsize=14)
    else:
        ax.set_title("Epidemic Network", fontsize=14)

    # 상태별 색상 범례
    legend_items = []

    for state, color in STATE_COLORS.items():

        legend_items.append(
            Patch(
                facecolor=color,
                edgecolor="gray",
                label=state
            )
        )

    # 최초 감염자 테두리 범례
    legend_items.append(
        Line2D(
            [0],
            [0],
            marker="o",
            color="white",
            markerfacecolor="white",
            markeredgecolor="orange",
            markeredgewidth=2.5,
            markersize=9,
            label="Initial infected"
        )
    )

    ax.legend(
        handles=legend_items,
        loc="upper right",
        fontsize=9
    )

    # 축 제거
    ax.axis("off")

    # 노드 배치의 비율 유지
    ax.set_aspect("equal")

    # 여백 조정
    fig.tight_layout()

    # --------------------------------------------------------
    # 7. 그림 반환
    # --------------------------------------------------------

    # 여기서 plt.close(fig)를 실행하지 않는다.
    # app.py에서 st.pyplot(fig)으로 표시한 뒤 닫는다.

    return fig
