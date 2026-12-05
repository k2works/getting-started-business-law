import pytest

from lib.chapter06.patent import (
    License,
    LicenseKind,
    Patent,
    employee_invention_owner,
)

EXCLUSIVE = LicenseKind.EXCLUSIVE
NON_EXCLUSIVE = LicenseKind.NON_EXCLUSIVE


def umbrella(owners: list[str] | None = None) -> Patent:
    return Patent("特許第 1 号", "畳める傘", owners or ["架空技研"])


def test_番号が同じなら同じ特許権() -> None:
    renamed = Patent("特許第 1 号", "折り畳み傘", ["架空技研"])
    assert umbrella() == renamed
    assert len({umbrella(), renamed}) == 1


def test_番号が違えば中身が同じでも別の特許権() -> None:
    assert umbrella() != Patent("特許第 2 号", "畳める傘", ["架空技研"])
    assert umbrella() != "特許第 1 号"


def test_実施権は値なので中身が同じなら等しい() -> None:
    assert License("A 社", NON_EXCLUSIVE) == License("A 社", NON_EXCLUSIVE)


def test_通常実施権は登録しなくても効力がある() -> None:
    assert License("A 社", NON_EXCLUSIVE).is_effective() is True


def test_専用実施権は登録しなければ効力がない() -> None:
    assert License("A 社", EXCLUSIVE).is_effective() is False
    assert License("A 社", EXCLUSIVE, registered=True).is_effective() is True


def test_特許権者は自分で実施できる() -> None:
    assert umbrella().can_practice("架空技研") is True
    assert umbrella().can_practice("A 社") is False


def test_通常実施権者も実施できる() -> None:
    patent = umbrella()
    patent.grant_license(License("A 社", NON_EXCLUSIVE), consents={"架空技研"})
    assert patent.can_practice("A 社") is True
    assert patent.can_practice("架空技研") is True


def test_専用実施権を設定すると特許権者も実施できない() -> None:
    patent = umbrella()
    patent.grant_license(License("A 社", EXCLUSIVE, registered=True), {"架空技研"})
    assert patent.can_practice("A 社") is True
    assert patent.can_practice("架空技研") is False


def test_登録前の専用実施権では特許権者の実施は止まらない() -> None:
    patent = umbrella()
    patent.grant_license(License("A 社", EXCLUSIVE), {"架空技研"})
    assert patent.exclusive_licensee() is None
    assert patent.can_practice("架空技研") is True
    assert patent.can_practice("A 社") is False


def test_専用実施権は1つまで() -> None:
    patent = umbrella()
    patent.grant_license(License("A 社", EXCLUSIVE, registered=True), {"架空技研"})
    with pytest.raises(ValueError, match="専用実施権は 1 つまで"):
        patent.grant_license(License("B 社", EXCLUSIVE), {"架空技研"})


def test_共有の特許権は共有者が各自で実施できる() -> None:
    patent = umbrella(["架空技研", "B 大学"])
    assert patent.can_practice("B 大学") is True


def test_共有の特許権の実施権には全員の同意が要る() -> None:
    patent = umbrella(["架空技研", "B 大学"])
    assert patent.can_grant_license({"架空技研"}) is False
    with pytest.raises(ValueError, match="共有者全員の同意がない"):
        patent.grant_license(License("A 社", NON_EXCLUSIVE), {"架空技研"})
    assert patent.licenses == []


def test_全員が同意すれば共有の特許権に実施権を許諾できる() -> None:
    patent = umbrella(["架空技研", "B 大学"])
    patent.grant_license(License("A 社", NON_EXCLUSIVE), {"架空技研", "B 大学"})
    assert patent.can_practice("A 社") is True


def test_職務発明は定めがなければ従業者のもの() -> None:
    assert employee_invention_owner("従業者 E1", "架空技研", False) == "従業者 E1"


def test_職務発明は定めがあれば初めから会社のもの() -> None:
    assert employee_invention_owner("従業者 E1", "架空技研", True) == "架空技研"
