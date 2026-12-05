from dataclasses import dataclass, field
from enum import Enum


class LicenseKind(Enum):
    """実施権の種類"""

    EXCLUSIVE = "専用実施権"
    NON_EXCLUSIVE = "通常実施権"


@dataclass(frozen=True)
class License:
    """実施権"""

    licensee: str
    kind: LicenseKind
    registered: bool = False

    def is_effective(self) -> bool:
        """効力があるか。専用実施権は登録しなければ効力が生じない。"""
        return self.kind is LicenseKind.NON_EXCLUSIVE or self.registered


@dataclass(eq=False)
class Patent:
    """特許権"""

    number: str
    title: str
    owners: list[str]
    licenses: list[License] = field(default_factory=list)

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Patent) and self.number == other.number

    def __hash__(self) -> int:
        return hash(self.number)

    def exclusive_licensee(self) -> str | None:
        for license_ in self.licenses:
            if license_.kind is LicenseKind.EXCLUSIVE and license_.is_effective():
                return license_.licensee
        return None

    def can_practice(self, who: str) -> bool:
        """その人が、特許発明を業として実施できるか。"""
        exclusive = self.exclusive_licensee()
        if exclusive is not None:
            return who == exclusive
        if who in self.owners:
            return True
        return any(x.licensee == who and x.is_effective() for x in self.licenses)

    def can_grant_license(self, consents: set[str]) -> bool:
        """実施権を設定・許諾するのに要る、共有者全員の同意がそろっているか。"""
        return set(self.owners) <= consents

    def grant_license(self, license_: License, consents: set[str]) -> None:
        if not self.can_grant_license(consents):
            raise ValueError("共有者全員の同意がない")
        if license_.kind is LicenseKind.EXCLUSIVE and any(
            x.kind is LicenseKind.EXCLUSIVE for x in self.licenses
        ):
            raise ValueError("専用実施権は 1 つまで")
        self.licenses.append(license_)


def employee_invention_owner(
    employee: str, employer: str, rule_assigns_to_employer: bool
) -> str:
    """職務発明の特許を受ける権利が、初めに誰のものになるか。"""
    if rule_assigns_to_employer:
        return employer
    return employee
