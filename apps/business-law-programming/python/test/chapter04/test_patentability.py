from datetime import date

from lib.chapter04.patentability import (
    PatentClaim,
    RejectionReason,
    assess_patentability,
    is_novel,
    within_grace_period,
)

FILED = date(2025, 4, 1)


def test_要件をすべて満たせば拒絶の理由はない() -> None:
    assert assess_patentability(PatentClaim("畳める傘", FILED)) is None


def test_産業上利用できない発明は拒絶される() -> None:
    claim = PatentClaim("永久機関", FILED, industrially_applicable=False)
    assert assess_patentability(claim) is RejectionReason.NOT_INDUSTRIAL


def test_出願の前に他人が公開した発明は新規性がない() -> None:
    claim = PatentClaim("畳める傘", FILED, disclosed_on=date(2025, 3, 1))
    assert is_novel(claim) is False
    assert assess_patentability(claim) is RejectionReason.NOT_NOVEL


def test_出願と同じ日の他人の公開は出願の前として扱う() -> None:
    claim = PatentClaim("畳める傘", FILED, disclosed_on=FILED)
    assert is_novel(claim) is False


def test_出願の後の公開は新規性に関係しない() -> None:
    claim = PatentClaim("畳める傘", FILED, disclosed_on=date(2025, 4, 2))
    assert is_novel(claim) is True


def test_自分で公開して1年以内に出願すれば新規性を失わない() -> None:
    claim = PatentClaim(
        "畳める傘", FILED, disclosed_on=date(2024, 4, 1), disclosed_by_applicant=True
    )
    assert is_novel(claim) is True


def test_自分で公開しても1年を過ぎて出願すれば新規性がない() -> None:
    claim = PatentClaim(
        "畳める傘", FILED, disclosed_on=date(2024, 3, 31), disclosed_by_applicant=True
    )
    assert is_novel(claim) is False


def test_例外の期間の最後の日は公開の日の1年後の同じ日() -> None:
    assert within_grace_period(date(2024, 4, 1), date(2025, 4, 1)) is True
    assert within_grace_period(date(2024, 4, 1), date(2025, 4, 2)) is False


def test_新規性があっても容易に発明できれば進歩性がない() -> None:
    claim = PatentClaim("畳める傘", FILED, easily_made=True)
    assert assess_patentability(claim) is RejectionReason.OBVIOUS


def test_先に同じ発明の出願があれば拒絶される() -> None:
    claim = PatentClaim("畳める傘", FILED, earlier_application_exists=True)
    assert assess_patentability(claim) is RejectionReason.NOT_FIRST


def test_公序良俗に反する発明は拒絶される() -> None:
    claim = PatentClaim("偽札の印刷機", FILED, against_public_order=True)
    assert assess_patentability(claim) is RejectionReason.PUBLIC_ORDER


def test_満たさない要件が2つあれば先に調べる要件の理由を返す() -> None:
    claim = PatentClaim(
        "畳める傘", FILED, disclosed_on=date(2025, 3, 1), easily_made=True
    )
    assert assess_patentability(claim) is RejectionReason.NOT_NOVEL
