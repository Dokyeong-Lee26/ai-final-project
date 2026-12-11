# -*- coding: utf-8 -*-
"""기록 CSV 를 읽어 분류별로 묶어 보는 프로그램.

실행
    python3 main.py

주의
    이 코드는 어딘가 고장나 있습니다. 어디가 왜 고장났는지 찾는 것이
    13주차의 첫 번째 일입니다. 고치기 전에 「명세」부터 복원하세요.
"""
import csv
import re
import argparse

import config


def 읽기(경로):
    """CSV 파일을 읽어 사전 목록으로 돌려준다."""
    행들 = []
    with open(경로, encoding="utf-8") as f:
        for 행 in csv.DictReader(f):
            행들.append(행)
    return 행들


def 정제(행들, 설정):
    """쓸 수 없는 행을 걸러 내고 (날짜, 분류, 수치) 목록으로 바꾼다."""
    남김 = []
    버림 = {"수치가 비어 있음": 0, "숫자가 아님": 0, "범위 밖": 0}

    for 행 in 행들:
        분류 = 행[설정["분류열"]]
        원값 = 행[설정["수치열"]]

        if 원값 is None or 원값.strip() == "":
            버림["수치가 비어 있음"] += 1
            continue

        try:
            if 설정["이름"] == "수면기록" and "~" in 원값:
                원값 = 원값.strip()

                if not re.fullmatch(r"[0-9]{2}:[0-9]{2}~[0-9]{2}:[0-9]{2}", 원값):
                    raise ValueError("잘못된 시간 형식")

                시작, 종료 = 원값.split("~")

                시작시, 시작분 = map(int, 시작.split(":"))
                종료시, 종료분 = map(int, 종료.split(":"))

                if not (0 <= 시작시 < 24 and 0 <= 종료시 < 24
                        and 0 <= 시작분 < 60 and 0 <= 종료분 < 60):
                    raise ValueError("잘못된 시각")

                시작시간 = 시작시 * 60 + 시작분
                종료시간 = 종료시 * 60 + 종료분

                차이 = 종료시간 - 시작시간

                if 차이 < 0:
                    차이 += 1440

                값 = 차이 / 60

                if 값.is_integer():
                    값 = int(값)

            else:
                값 = int(원값)

        except ValueError:
            버림["숫자가 아님"] += 1
            continue

        if 값 < 0 or 값 > 설정["최댓값"]:
            버림["범위 밖"] += 1
            continue

        남김.append((행[설정["날짜열"]], 분류, 값))

    return 남김, 버림


def 묶기(남김):
    """분류별 합계, 건수, 최댓값을 한 번에 계산한다."""
    결과 = {}

    for 날짜, 분류, 값 in 남김:
        if 분류 not in 결과:
            결과[분류] = [0, 0, 값]

        결과[분류][0] = 결과[분류][0] + 값
        결과[분류][1] = 결과[분류][1] + 1

        if 값 > 결과[분류][2]:
            결과[분류][2] = 값

    return 결과


def 표_찍기(제목, 표, 단위):
    """분류별 집계 결과를 큰 값부터 정렬하여 출력한다."""
    print()
    print("[%s]" % 제목)

    for 분류 in sorted(표, key=lambda k: -표[k]):
        print("  %-12s %10s %s" % (분류, format(표[분류], ","), 단위))


def 분석하고_출력하기(남김, 설정):
    """분류별 합계 · 건수 · 최댓값과 전체 평균을 화면에 찍는다."""
    단위 = 설정["단위"]
    묶음 = 묶기(남김)

    표_찍기("분류별 합계", {k: v[0] for k, v in 묶음.items()}, 단위)
    표_찍기("분류별 건수", {k: v[1] for k, v in 묶음.items()}, "건")
    표_찍기("분류별 최댓값", {k: v[2] for k, v in 묶음.items()}, 단위)

    print()
    if len(남김) > 0:
        전체합 = 0
        for 날짜, 분류, 값 in 남김:
            전체합 = 전체합 + 값
        print("전체 평균: %.1f %s" % (전체합 / len(남김), 단위))
    else:
        print("전체 평균: 분석할 행이 없습니다")


def 찾기(남김, 검색어):
    """입력한 분류 이름과 일치하는 기록을 반환한다."""
    검색결과 = []

    for 날짜, 분류, 값 in 남김:
        if 분류 == 검색어:
            검색결과.append((날짜, 분류, 값))

    return 검색결과

def 내보내기(남김, 설정):
    """분류별 분석 결과를 CSV 파일로 저장한다."""
    묶음 = 묶기(남김)
    단위 = 설정["단위"]
    파일명 = "결과.csv"

    with open(파일명, "w", encoding="utf-8-sig", newline="") as f:
        작성기 = csv.writer(f)

        작성기.writerow([
            "분류",
            "합계(%s)" % 단위,
            "건수",
            "최댓값(%s)" % 단위
        ])

        for 분류 in sorted(묶음, key=lambda k: -묶음[k][0]):
            합계, 건수, 최대 = 묶음[분류]
            작성기.writerow([분류, 합계, 건수, 최대])

    print()
    print("분석 결과를 %s 파일에 저장했습니다." % 파일명)

def main():
    파서 = argparse.ArgumentParser(description="기록 CSV 분석 프로그램")

    파서.add_argument(
        "도메인",
        nargs="?",
        default=config.사용할_도메인,
        choices=list(config.DOMAINS.keys()),
        help="분석할 도메인 이름 (기본값: %(default)s)"
    )

    파서.add_argument("--find", metavar="분류", help="특정 분류의 기록만 검색")
    파서.add_argument("--export", action="store_true", help="분석 결과를 CSV 파일로 저장")
    인자 = 파서.parse_args()

    설정 = config.DOMAINS[인자.도메인]
    print("=== %s 분석 ===" % 설정["이름"])

    try:
        행들 = 읽기(설정["파일"])
    except FileNotFoundError:
        파서.exit(
            status=1,
            message="오류: %s 파일이 존재하지 않습니다.\n" % 설정["파일"]
        )

    print("읽은 행 수: %d" % len(행들))

    남김, 버림 = 정제(행들, 설정)
    print("분석할 행 수: %d" % len(남김))
    print("버린 행 수: %d  (%s)" % (
        sum(버림.values()),
        " · ".join("%s %d" % (k, v) for k, v in 버림.items())))

    if 인자.find is not None:
        검색결과 = 찾기(남김, 인자.find)

        print()
        print("=== %s 검색 결과 ===" % 인자.find)
        print("검색된 행 수: %d" % len(검색결과))

        if len(검색결과) == 0:
            print("검색 결과가 없습니다.")
            return

        분석하고_출력하기(검색결과, 설정)

        if 인자.export:
            내보내기(검색결과, 설정)

    else:
        분석하고_출력하기(남김, 설정)

        if 인자.export:
            내보내기(남김, 설정)



if __name__ == "__main__":
    main()
