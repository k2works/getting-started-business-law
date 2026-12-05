from dataclasses import dataclass

# 産業財産権（産業の発達を目的とし、特許庁への登録で生まれる 4 つの権利）
INDUSTRIAL_PROPERTY_RIGHTS = ("特許権", "実用新案権", "意匠権", "商標権")


def is_industrial_property(kind: str) -> bool:
    """権利の種類が、産業財産権かどうかを返す。著作権なら False。"""
    if kind in INDUSTRIAL_PROPERTY_RIGHTS:
        return True
    if kind == "著作権":
        return False
    raise ValueError(f"この連載で扱わない権利: {kind}")


def protection_purpose(kind: str) -> str:
    """権利を保護する目的を返す。産業財産権は産業の発達、著作権は文化の発展。"""
    if is_industrial_property(kind):
        return "産業の発達"
    return "文化の発展"


@dataclass
class IntellectualProperty:
    """知的財産権"""

    name: str
    kind: str
    holder: str

    def is_industrial_property(self) -> bool:
        return is_industrial_property(self.kind)

    def purpose(self) -> str:
        return protection_purpose(self.kind)

    def arises_by(self) -> str:
        if self.is_industrial_property():
            return "登録"
        return "創作"
