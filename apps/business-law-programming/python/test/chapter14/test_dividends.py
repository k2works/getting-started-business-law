from decimal import Decimal

import pytest

from lib.chapter10.organ_design import Violation
from lib.chapter14.dividends import (
    BalanceSheet,
    balance_sheet_on,
    capital_reduction_violations,
    connect_balance_sheets,
    distributable_amount,
    dividend_violations,
    load_balance_sheet_sample,
    pay_dividend,
    reserve_to_set_aside,
)

M = Decimal(1_000_000)
FY2025 = BalanceSheet(300 * M, 50 * M, 20 * M, 10 * M, 180 * M, 15 * M)
FY2026 = BalanceSheet(300 * M, 50 * M, 20 * M, 20 * M, 230 * M, 15 * M)


def test_準備金と剰余金と純資産額を導く() -> None:
    assert FY2025.reserves == 60 * M
    assert FY2025.surplus == 200 * M
    assert FY2025.net_assets == 545 * M


def test_分配可能額は剰余金から自己株式を引いた額() -> None:
    assert distributable_amount(FY2025) == 185 * M
    assert distributable_amount(FY2026) == 235 * M


def test_準備金は配当の10分の1を積み立てる() -> None:
    assert reserve_to_set_aside(FY2025, 100 * M) == 10 * M


def test_準備金は資本金の4分の1に達するまで() -> None:
    assert reserve_to_set_aside(FY2026, 80 * M) == 5 * M


def test_準備金が資本金の4分の1に達していれば積み立てない() -> None:
    full = BalanceSheet(300 * M, 50 * M, 0 * M, 25 * M, 100 * M)
    over = BalanceSheet(300 * M, 60 * M, 0 * M, 25 * M, 100 * M)
    assert reserve_to_set_aside(full, 10 * M) == 0
    assert reserve_to_set_aside(over, 10 * M) == 0


def test_10分の1の円未満は切り上げる() -> None:
    assert reserve_to_set_aside(FY2025, Decimal(12_345_675)) == Decimal(1_234_568)
    assert reserve_to_set_aside(FY2025, Decimal(12_345_670)) == Decimal(1_234_567)


def test_分配可能額までなら配当できる() -> None:
    assert dividend_violations(FY2025, 185 * M) == []
    assert dividend_violations(FY2025, 185 * M + 1) == [
        Violation("第 461 条 第 1 項", "分配可能額を超える")
    ]


def test_純資産額が300万円を下回ると配当できない() -> None:
    small = BalanceSheet(Decimal(1_000_000), 0 * M, 0 * M, 0 * M, Decimal(1_999_999))
    assert small.net_assets == Decimal(2_999_999)
    assert dividend_violations(small, Decimal(1)) == [
        Violation("第 458 条", "純資産額が 300 万円を下回る")
    ]
    enough = BalanceSheet(Decimal(1_000_000), 0 * M, 0 * M, 0 * M, Decimal(2_000_000))
    assert dividend_violations(enough, Decimal(1)) == []


def test_配当の額は0より大きい() -> None:
    with pytest.raises(ValueError, match="0 より大きく"):
        dividend_violations(FY2025, Decimal(0))


def test_配当するとその他利益剰余金が減り利益準備金が増える() -> None:
    after = pay_dividend(FY2025, 100 * M)
    assert after.retained_reserve == 20 * M
    assert after.other_retained_earnings == 70 * M
    assert after.net_assets == FY2025.net_assets - 100 * M


def test_違反する配当はできない() -> None:
    with pytest.raises(ValueError, match="分配可能額を超える"):
        pay_dividend(FY2025, 186 * M)


def test_資本金の減少は資本金の額までで異議の期間は1か月以上() -> None:
    assert capital_reduction_violations(FY2025, 300 * M, objection_months=1) == []
    assert capital_reduction_violations(FY2025, 300 * M + 1, objection_months=0) == [
        Violation("第 447 条 第 2 項", "資本金の額を超えて減らす"),
        Violation("第 449 条 第 2 項", "異議の期間が 1 か月より短い"),
    ]


def test_表から決算日の純資産の部を読み込む() -> None:
    connection = connect_balance_sheets()
    load_balance_sheet_sample(connection)
    assert balance_sheet_on(connection, 1, "2025-03-31") == FY2025
    assert balance_sheet_on(connection, 1, "2026-03-31") == FY2026


def test_ない決算日はエラー() -> None:
    connection = connect_balance_sheets()
    load_balance_sheet_sample(connection)
    with pytest.raises(LookupError, match="会社 1 の 2024-03-31 の決算はない"):
        balance_sheet_on(connection, 1, "2024-03-31")


def test_資本金の4分の1が割り切れなければ準備金の上限を円に切り上げる() -> None:
    odd = BalanceSheet(Decimal(10_000_002), Decimal(2_500_000), 0 * M, 0 * M, 100 * M)
    assert reserve_to_set_aside(odd, 10 * M) == Decimal(1)
