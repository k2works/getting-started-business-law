"""記事に載せる UML の図の登録。名前 -> 実装から生成した PlantUML の本文。

記事では、図の直前に `<!-- diagram: 名前 -->` を置く。図を作り直すときは、
`uv run python -m article_tools.render_diagrams` を実行する（記事の図が置き換わる）。
"""

from datetime import date

from article_tools.render_diagrams import (
    class_diagram,
    decision_table,
    er_diagram,
    object_diagram,
    state_diagram,
)

from lib.chapter01.intellectual_property import IntellectualProperty
from lib.chapter02.term import Filing, RegisteredRight, Term, term_for
from lib.chapter03.rights import Challenge, ChallengeRule, RightKind, RightProfile
from lib.chapter04.patentability import PatentClaim, RejectionReason
from lib.chapter05.application import PATENT_TRANSITIONS, ApplicationState
from lib.chapter06.patent import License, LicenseKind, Patent
from lib.chapter07.copyright_and_competition import (
    Creation,
    Credit,
    Information,
    UnfairCompetition,
    Work,
)
from lib.chapter08.shareholders import connect
from lib.chapter09.repository import (
    Holding,
    InMemoryShareholderRepository,
    ShareholderRegister,
    ShareholderRepository,
    SqliteShareholderRepository,
)
from lib.chapter09.resolution import (
    Ballot,
    Matter,
    MinorityRight,
    ResolutionKind,
    Threshold,
)
from lib.chapter10.organ_design import (
    connect_organs,
    required_organs,
)
from lib.chapter11.officers import Appointment, OfficerRole, connect_officers

# 第 2 章の「予想する」の畳める傘の特許権
UMBRELLA = RegisteredRight(
    name="畳める傘",
    kind="特許権",
    filing=Filing(filed_on=date(2024, 2, 29), registered_on=date(2026, 7, 1)),
    term=term_for("特許権"),
)

DIAGRAMS: dict[str, str] = {
    "ch01-intellectual-property": class_diagram(
        [IntellectualProperty], "知的財産権（第 1 章）"
    ),
    "ch02-term": class_diagram([RegisteredRight, Filing, Term], "存続期間（第 2 章）"),
    "ch02-umbrella": object_diagram(UMBRELLA, "畳める傘の特許権（第 2 章）"),
    "ch03-rights": class_diagram(
        [RightKind, RightProfile, Challenge, ChallengeRule],
        "産業財産権の比較（第 3 章）",
    ),
    "ch04-patentability": class_diagram(
        [PatentClaim, RejectionReason], "特許の要件（第 4 章）"
    ),
    "ch05-patent-application": state_diagram(
        PATENT_TRANSITIONS, "特許出願の手続き（第 5 章）", ApplicationState.FILED
    ),
    "ch06-patent": class_diagram(
        [Patent, License, LicenseKind],
        "特許権と実施権（第 6 章）",
        boundary=("特許権の集約", [Patent, License]),
    ),
    "ch07-copyright-and-competition": class_diagram(
        [Work, Credit, Creation, Information, UnfairCompetition],
        "著作権と不正競争防止法（第 7 章）",
    ),
    "ch08-shareholders": er_diagram(
        connect(),
        ["company", "shareholder", "shareholding"],
        "株式会社と株主（第 8 章）",
    ),
    "ch09-resolution": class_diagram(
        [ResolutionKind, Threshold, Ballot, Matter, MinorityRight],
        "株主総会の決議（第 9 章）",
    ),
    "ch09-repository": class_diagram(
        [
            ShareholderRepository,
            InMemoryShareholderRepository,
            SqliteShareholderRepository,
            ShareholderRegister,
            Holding,
        ],
        "株主名簿のリポジトリ（第 9 章）",
    ),
    "ch10-required-organs": decision_table(
        required_organs,
        [("公開会社か", [True, False]), ("大会社か", [True, False])],
        "少なくとも置く機関",
        "機関設計の決定表（第 10 章）",
    ),
    "ch10-organ-tables": er_diagram(
        connect_organs(),
        ["company", "company_profile", "organ"],
        "会社の分類と機関の設置（第 10 章）",
    ),
    "ch11-officers": class_diagram(
        [Appointment, OfficerRole], "役員等の就任（第 11 章）"
    ),
    "ch11-appointment": er_diagram(
        connect_officers(),
        ["company", "officer", "appointment"],
        "役員等の就任の履歴（第 11 章）",
    ),
}
