from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from enum import Enum

# 著作権の保護期間（年）。死亡・公表の年の翌年の 1 月 1 日から数える
COPYRIGHT_YEARS = 70


def all_of[T](*specs: Callable[[T], bool]) -> Callable[[T], bool]:
    """すべての条件を満たすか、を調べる条件を作る。"""
    return lambda x: all(spec(x) for spec in specs)


def any_of[T](*specs: Callable[[T], bool]) -> Callable[[T], bool]:
    """どれか 1 つの条件を満たすか、を調べる条件を作る。"""
    return lambda x: any(spec(x) for spec in specs)


def negate[T](spec: Callable[[T], bool]) -> Callable[[T], bool]:
    """条件を満たさないか、を調べる条件を作る。"""
    return lambda x: not spec(x)


@dataclass(frozen=True)
class Information:
    """情報"""

    managed_as_secret: bool
    useful: bool
    publicly_known: bool
    provided_to_specific_parties: bool = False
    accumulated_in_quantity: bool = False
    managed_electronically: bool = False


def is_managed_as_secret(info: Information) -> bool:
    return info.managed_as_secret


def is_useful(info: Information) -> bool:
    return info.useful


def is_publicly_known(info: Information) -> bool:
    return info.publicly_known


def is_provided_to_specific_parties(info: Information) -> bool:
    return info.provided_to_specific_parties


def is_accumulated_in_quantity(info: Information) -> bool:
    return info.accumulated_in_quantity


def is_managed_electronically(info: Information) -> bool:
    return info.managed_electronically


# 営業秘密の 3 要件: 秘密管理性・有用性・非公知性
is_trade_secret = all_of(is_managed_as_secret, is_useful, negate(is_publicly_known))

# 限定提供データの 3 要件: 限定提供性・相当蓄積性・電磁的管理性。営業秘密を除く
is_shared_data = all_of(
    is_provided_to_specific_parties,
    is_accumulated_in_quantity,
    is_managed_electronically,
    negate(is_trade_secret),
)


class Credit(Enum):
    """著作者の名義"""

    REAL_NAME = "実名"
    ANONYMOUS = "無名・変名"
    ORGANIZATION = "団体名義"


@dataclass(frozen=True)
class Work:
    """著作物"""

    title: str
    credit: Credit
    published_in: int | None = None
    author_died_in: int | None = None


def copyright_expiry(work: Work, years: int = COPYRIGHT_YEARS) -> date:
    """著作権が消える前の最後の日（その年の 12 月 31 日）。"""
    if work.credit is Credit.REAL_NAME:
        base = work.author_died_in
    else:
        base = work.published_in
    if base is None:
        raise ValueError(f"{work.title}: 期間を数え始める年が分からない")
    return date(base + years, 12, 31)


@dataclass(frozen=True)
class Creation:
    """従業者が作った著作物"""

    on_employer_initiative: bool
    in_course_of_duties: bool
    published_under_employer_name: bool
    contract_says_employee: bool = False


def is_on_employer_initiative(creation: Creation) -> bool:
    return creation.on_employer_initiative


def is_in_course_of_duties(creation: Creation) -> bool:
    return creation.in_course_of_duties


def is_published_under_employer_name(creation: Creation) -> bool:
    return creation.published_under_employer_name


def contract_says_employee(creation: Creation) -> bool:
    return creation.contract_says_employee


# 職務著作の要件: 法人等の発意・職務上の作成・法人等の名義での公表・別段の定めがない
is_work_for_hire = all_of(
    is_on_employer_initiative,
    is_in_course_of_duties,
    is_published_under_employer_name,
    negate(contract_says_employee),
)


class UnfairCompetition(Enum):
    """不正競争の類型"""

    CONFUSION = ("周知表示混同惹起", "周知", True)
    FAMOUS_MARK = ("著名表示冒用", "著名", False)
    IMITATION = ("商品形態模倣", None, False)

    def __init__(self, label: str, reputation: str | None, confusion: bool) -> None:
        self.label = label
        self.reputation = reputation
        self.confusion = confusion
