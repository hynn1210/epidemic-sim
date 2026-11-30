# ============================================================
# analysis.py — 결과 분석과 판단                      담당: [B]
# ============================================================
# 계획서의 "판단" 항목을 담당한다.
# counts는 simulate()의 "counts" 또는 run_monte_carlo()의 "mean"을 넣으면 된다. (모양이 같음)

from src.config import S, I, R, D, Q


# ------------------------------------------------------------
# [B] 핵심 지표 요약
# ------------------------------------------------------------
def summarize(counts, population, beds=None):
    """
    날짜별 상태별 인원 수로 핵심 지표를 계산한다.
    반환 (키 이름 확정):
    {
      "peak_day": 감염 정점 날짜,
      "peak_infected": 최대 감염자 수,
      "attack_rate": 최종 누적 감염률 (0~1),
      "deaths": 사망자 수,
      "duration": 유행 종료까지 걸린 기간(일),
      "overload": 병상 초과 여부 (beds가 None이면 None),
    }
    """
    result={
      "peak_day": 0,
      "peak_infected": 0,
      "attack_rate": 0,
      "deaths": 0,
      "duration": 0,
      "overload": None,
    }
    # TODO [B] 정점: counts[I]에서 최댓값과 그 날짜
    result["peak_infected"]=max(counts[I])
    result["peak_day"]=counts[I].index(result["peak_infected"])
    # TODO [B] 누적 감염률: 마지막 날의 (R + D) / population
    #          ※ 감염된 채 격리된 사람(Q)도 회복 기간이 지나면 R/D가 되므로, 마지막 날의 R + D가
    #            곧 "감염된 적 있는 모든 사람"이다. (격리를 켜도 끄도 같은 기준으로 비교 가능)
    #            (참고: simulate() 결과의 len(infected_by)도 같은 값이 된다)
    result["attack_rate"]=(counts[R][-1]+counts[D][-1])/population
    result["deaths"]=counts[D][-1]
    result["duration"]=len(counts[I])-1
    # TODO [B] 병상 초과: peak_infected > beds
    if beds==None:
        result["overload"]=None
    else:    
        result["overload"]=result["peak_infected"] > beds

    return result


# ------------------------------------------------------------
# [B] 의료 과부하 일수
# ------------------------------------------------------------
def overload_days(counts, beds):
    """감염자 수가 병상 수를 넘은 날이 며칠인지 센다. (A의 의료 자원 계획에서도 사용)"""
    # TODO [B]
    days=0
    for i in counts[I]:
        if i>beds:
            days+=1
    return days


# ------------------------------------------------------------
# [B] 조건별 비교 표
# ------------------------------------------------------------
def compare_summary(results, population, beds=None):
    """
    compare_conditions() 결과를 받아 조건마다 summarize()를 적용한다.
    반환: {조건 이름: summarize() 결과}  (보고서 표·화면용)
    """
    # TODO [B] 조건마다 results[조건]["mean"]으로 summarize() 호출
#    for i in results:
#        summarize(results[i]['mean'],)
