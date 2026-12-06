from datetime import date
from fractions import Fraction

import pytest

from lib.chapter21.inheritance import (
    KAKU_FAMILY,
    Acceptance,
    Debtor,
    Family,
    HeirRank,
    InsolvencyAim,
    InsolvencyProcedure,
    Marriage,
    Person,
    acceptance_deadline,
    acceptance_violations,
    blood_heirs,
    classify_procedure,
    connect_family,
    descendants_in_table,
    load_family,
    load_family_sample,
    reserved_portions,
    statutory_shares,
)

F = Fraction


def _family(*members: Person, spouse: Person | None = None) -> Family:
    """members[0] を被相続人とする家族。"""
    if spouse is None:
        return Family(members)
    return Family((*members, spouse), (Marriage(members[0], spouse),))


def test_配偶者と子なら配偶者が2分の1で子が残りを等分する() -> None:
    d = Person("D", alive=False)
    s = Person("S")
    c1, c2 = Person("C1", (d, s)), Person("C2", (d, s))
    shares = statutory_shares(_family(d, c1, c2, spouse=s), d)
    assert shares == {"S": F(1, 2), "C1": F(1, 4), "C2": F(1, 4)}


def test_亡くなった子の分は孫が代わりに受ける() -> None:
    shares = statutory_shares(KAKU_FAMILY, KAKU_FAMILY.find("F"))
    assert shares == {"S": F(1, 2), "A": F(1, 4), "B1": F(1, 8), "B2": F(1, 8)}


def test_孫も亡くなっていればひ孫が代わりに受ける() -> None:
    d = Person("D", alive=False)
    child = Person("C", (d,), alive=False)
    grandchild = Person("G", (child,), alive=False)
    great = Person("GG", (grandchild,))
    other = Person("C2", (d,))
    family = _family(d, child, grandchild, great, other)
    assert statutory_shares(family, d) == {"GG": F(1, 2), "C2": F(1, 2)}


def test_相続を放棄した子の子は代わりに受けない() -> None:
    d = Person("D", alive=False)
    c1 = Person("C1", (d,), renounced=True)
    c2 = Person("C2", (d,))
    grandchild = Person("G", (c1,))
    assert statutory_shares(_family(d, c1, c2, grandchild), d) == {"C2": F(1)}


def test_子がいなければ配偶者が3分の2で父母が残りを等分する() -> None:
    father, mother = Person("P1"), Person("P2")
    d = Person("D", (father, mother), alive=False)
    s = Person("S")
    shares = statutory_shares(_family(d, father, mother, spouse=s), d)
    assert shares == {"S": F(2, 3), "P1": F(1, 6), "P2": F(1, 6)}


def test_父母がいなければ祖父母が受ける() -> None:
    grandma = Person("GM")
    father = Person("P1", (grandma,), alive=False)
    d = Person("D", (father,), alive=False)
    rank, blood = blood_heirs(_family(d, father, grandma), d)
    assert (rank, blood) == (HeirRank.ASCENDANT, {"GM": F(1)})


def test_兄弟姉妹なら配偶者が4分の3() -> None:
    father = Person("P1", alive=False)
    d = Person("D", (father,), alive=False)
    sister = Person("X", (father,))
    s = Person("S")
    shares = statutory_shares(_family(d, father, sister, spouse=s), d)
    assert shares == {"S": F(3, 4), "X": F(1, 4)}


def test_兄弟姉妹が2人なら残りの4分の1を等分する() -> None:
    father = Person("P1", alive=False)
    d = Person("D", (father,), alive=False)
    x, y = Person("X", (father,)), Person("Y", (father,))
    s = Person("S")
    shares = statutory_shares(_family(d, father, x, y, spouse=s), d)
    assert shares == {"S": F(3, 4), "X": F(1, 8), "Y": F(1, 8)}


def test_亡くなった兄弟姉妹の分はその子が代わりに受ける() -> None:
    father = Person("P1", alive=False)
    d = Person("D", (father,), alive=False)
    brother = Person("X", (father,), alive=False)
    nephew = Person("N", (brother,))
    family = _family(d, father, brother, nephew)
    assert blood_heirs(family, d) == (HeirRank.SIBLING, {"N": F(1)})


def test_兄弟姉妹の代わりは子の代まで() -> None:
    father = Person("P1", alive=False)
    d = Person("D", (father,), alive=False)
    brother = Person("X", (father,), alive=False)
    nephew = Person("N", (brother,), alive=False)
    grand_nephew = Person("GN", (nephew,))
    family = _family(d, father, brother, nephew, grand_nephew)
    assert blood_heirs(family, d) == (None, {})


def test_配偶者だけなら配偶者がすべて受ける() -> None:
    d = Person("D", alive=False)
    s = Person("S")
    assert statutory_shares(_family(d, spouse=s), d) == {"S": F(1)}


def test_相続分の合計は1() -> None:
    assert sum(statutory_shares(KAKU_FAMILY, KAKU_FAMILY.find("F")).values()) == 1


def test_遺留分は全体の2分の1に相続分を掛ける() -> None:
    portions = reserved_portions(KAKU_FAMILY, KAKU_FAMILY.find("F"))
    assert portions == {"S": F(1, 4), "A": F(1, 8), "B1": F(1, 16), "B2": F(1, 16)}


def test_子だけなら全体の2分の1() -> None:
    d = Person("D", alive=False)
    c1, c2 = Person("C1", (d,)), Person("C2", (d,))
    portions = reserved_portions(_family(d, c1, c2), d)
    assert portions == {"C1": F(1, 4), "C2": F(1, 4)}


def test_直系尊属だけなら全体の3分の1() -> None:
    father, mother = Person("P1"), Person("P2")
    d = Person("D", (father, mother), alive=False)
    portions = reserved_portions(_family(d, father, mother), d)
    assert portions == {"P1": F(1, 6), "P2": F(1, 6)}


def test_兄弟姉妹には遺留分がない() -> None:
    father = Person("P1", alive=False)
    d = Person("D", (father,), alive=False)
    sister = Person("X", (father,))
    s = Person("S")
    portions = reserved_portions(_family(d, father, sister, spouse=s), d)
    assert portions == {"S": F(3, 8)}


def test_承認か放棄は知った時から3か月以内() -> None:
    assert acceptance_deadline(date(2026, 3, 10)) == date(2026, 6, 10)


def test_限定承認は相続人の全員でする() -> None:
    heirs = {"S", "A", "B1", "B2"}
    found = acceptance_violations(
        Acceptance.LIMITED, {"S", "A"}, heirs, date(2026, 4, 1), date(2026, 3, 10)
    )
    assert [v.article for v in found] == ["民法 第 923 条"]
    assert not acceptance_violations(
        Acceptance.LIMITED, heirs, heirs, date(2026, 4, 1), date(2026, 3, 10)
    )


def test_相続放棄は1人でできる() -> None:
    assert not acceptance_violations(
        Acceptance.RENUNCIATION, {"A"}, {"S", "A"}, date(2026, 6, 10), date(2026, 3, 10)
    )


def test_期間を過ぎた申述は単純承認とみなされる() -> None:
    found = acceptance_violations(
        Acceptance.RENUNCIATION, {"A"}, {"S", "A"}, date(2026, 6, 11), date(2026, 3, 10)
    )
    assert [v.article for v in found] == ["民法 第 915 条"]


@pytest.mark.parametrize(
    ("aim", "debtor", "procedure"),
    [
        (InsolvencyAim.LIQUIDATION, Debtor.ANY, InsolvencyProcedure.BANKRUPTCY),
        (
            InsolvencyAim.LIQUIDATION,
            Debtor.STOCK_COMPANY,
            InsolvencyProcedure.SPECIAL_LIQUIDATION,
        ),
        (InsolvencyAim.REBUILDING, Debtor.ANY, InsolvencyProcedure.REHABILITATION),
        (
            InsolvencyAim.REBUILDING,
            Debtor.STOCK_COMPANY,
            InsolvencyProcedure.REORGANIZATION,
        ),
    ],
)
def test_倒産の手続きは2つの軸で決まる(
    aim: InsolvencyAim, debtor: Debtor, procedure: InsolvencyProcedure
) -> None:
    assert classify_procedure(aim, debtor) is procedure


def test_表から家族を組み立てると同じ家族になる() -> None:
    connection = connect_family()
    load_family_sample(connection)
    assert load_family(connection) == KAKU_FAMILY


def test_表から子孫を世代つきで求める() -> None:
    connection = connect_family()
    load_family_sample(connection)
    assert descendants_in_table(connection, "F") == [
        ("A", 1),
        ("B", 1),
        ("B1", 2),
        ("B2", 2),
    ]


def test_婚姻はどちらの側からも引ける() -> None:
    f, s = KAKU_FAMILY.find("F"), KAKU_FAMILY.find("S")
    assert KAKU_FAMILY.spouse_of(s) is f
    assert KAKU_FAMILY.spouse_of(f) is s


def test_家族にいない人は探せない() -> None:
    with pytest.raises(LookupError, match="Z"):
        KAKU_FAMILY.find("Z")
