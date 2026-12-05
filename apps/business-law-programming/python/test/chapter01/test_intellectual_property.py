import pytest

from lib.chapter01.intellectual_property import (
    IntellectualProperty,
    is_industrial_property,
    protection_purpose,
)


def test_特許権は産業財産権() -> None:
    assert is_industrial_property("特許権")


def test_実用新案権と意匠権と商標権も産業財産権() -> None:
    assert is_industrial_property("実用新案権")
    assert is_industrial_property("意匠権")
    assert is_industrial_property("商標権")


def test_著作権は産業財産権ではない() -> None:
    assert is_industrial_property("著作権") is False


def test_この連載で扱わない権利の名前はエラーになる() -> None:
    with pytest.raises(ValueError, match="扱わない権利: 営業秘密"):
        is_industrial_property("営業秘密")


def test_産業財産権の目的は産業の発達() -> None:
    assert protection_purpose("特許権") == "産業の発達"


def test_著作権の目的は文化の発展() -> None:
    assert protection_purpose("著作権") == "文化の発展"


def test_権利は名前と種類と権利者を持つ() -> None:
    right = IntellectualProperty(name="畳める傘", kind="特許権", holder="架空技研")
    assert right.name == "畳める傘"
    assert right.kind == "特許権"
    assert right.holder == "架空技研"


def test_権利の分類と目的は関数と同じ値になる() -> None:
    right = IntellectualProperty(name="取扱説明書", kind="著作権", holder="架空技研")
    assert not right.is_industrial_property()
    assert right.purpose() == "文化の発展"


def test_産業財産権は登録で生まれる() -> None:
    right = IntellectualProperty(name="ロゴ", kind="商標権", holder="架空技研")
    assert right.arises_by() == "登録"


def test_著作権は創作した時に生まれる() -> None:
    right = IntellectualProperty(name="取扱説明書", kind="著作権", holder="架空技研")
    assert right.arises_by() == "創作"
