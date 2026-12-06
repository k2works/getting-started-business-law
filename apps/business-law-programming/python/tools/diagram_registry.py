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
from lib.chapter12.incorporation import (
    PROMOTER_TRANSITIONS,
    SUBSCRIPTION_TRANSITIONS,
    ArticlesOfIncorporation,
    IncorporationMethod,
    IncorporationProcess,
    IncorporationState,
    MandatoryItem,
)
from lib.chapter13.share_classes import (
    ShareClass,
    ShareClassTerm,
    ShareFeature,
    connect_share_classes,
)
from lib.chapter14.dividends import BalanceSheet, connect_balance_sheets
from lib.chapter15.reorganization import (
    Reorganization,
    ReorganizationKind,
    ReorganizationPolicy,
    Side,
    Succession,
)
from lib.chapter16.company_group import (
    CompanyGroup,
    GroupCompany,
    connect_group,
)
from lib.chapter17.contract import (
    CONTRACT_TRANSITIONS,
    Contract,
    ContractState,
    Defect,
    Validity,
)
from lib.chapter18.contract_types import (
    Claim,
    ClaimOrigin,
    Guarantee,
    GuaranteeKind,
    connect_contracts,
)
from lib.chapter19.limitation import Limitation, LimitationRule
from lib.chapter20.consumer import ConsumerTransaction, Remedy, TransactionType
from lib.chapter21.inheritance import (
    FAMILY_TABLES,
    KAKU_FAMILY,
    Debtor,
    InsolvencyAim,
    classify_procedure,
    connect_family,
)
from lib.chapter22.overview import (
    ALL_TABLES,
    Incoterm,
    Point,
    connect_all,
    risk_bearer,
)

# 第 2 章の「予想する」の畳める傘の特許権
UMBRELLA = RegisteredRight(
    name="畳める傘",
    kind="特許権",
    filing=Filing(filed_on=date(2024, 2, 29), registered_on=date(2026, 7, 1)),
    term=term_for("特許権"),
)

# 第 16 章の架空技研の企業グループ
_G1 = GroupCompany("G1", "架空技研")
_G3 = GroupCompany("G3", "架空販売", _G1, 600, 1000)
_G5 = GroupCompany("G5", "架空精機", _G1, 300, 1000)
KAKU_GROUP = CompanyGroup(
    (
        _G1,
        GroupCompany("G2", "架空ソフト", _G1, 1000, 1000),
        _G3,
        GroupCompany("G4", "架空物流", _G3, 550, 1000),
        _G5,
    )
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
    "ch12-promoters": state_diagram(
        PROMOTER_TRANSITIONS, "発起設立の手続き（第 12 章）", IncorporationState.DRAFTED
    ),
    "ch12-subscription": state_diagram(
        SUBSCRIPTION_TRANSITIONS,
        "募集設立の手続き（第 12 章）",
        IncorporationState.DRAFTED,
    ),
    "ch12-incorporation": class_diagram(
        [
            IncorporationProcess,
            IncorporationMethod,
            ArticlesOfIncorporation,
            MandatoryItem,
        ],
        "設立の手続きと定款（第 12 章）",
    ),
    "ch13-share-classes": class_diagram(
        [ShareClass, ShareClassTerm, ShareFeature], "種類株式（第 13 章）"
    ),
    "ch13-share-class-tables": er_diagram(
        connect_share_classes(),
        ["company", "share_class", "share_class_feature"],
        "株式の種類の表（第 13 章）",
    ),
    "ch14-balance-sheet": class_diagram([BalanceSheet], "純資産の部（第 14 章）"),
    "ch14-balance-sheet-table": er_diagram(
        connect_balance_sheets(),
        ["company", "balance_sheet"],
        "純資産の部の表（第 14 章）",
    ),
    "ch15-reorganization": class_diagram(
        [Reorganization, ReorganizationKind, Side, ReorganizationPolicy, Succession],
        "事業再編の方針（第 15 章）",
    ),
    "ch16-company-group": class_diagram(
        [CompanyGroup, GroupCompany], "企業グループ（第 16 章）"
    ),
    "ch16-kaku-group": object_diagram(KAKU_GROUP, "架空技研の企業グループ（第 16 章）"),
    "ch16-group-table": er_diagram(
        connect_group(), ["group_company"], "グループの会社の表（第 16 章）"
    ),
    "ch17-contract": state_diagram(
        CONTRACT_TRANSITIONS,
        "契約の成立から解除まで（第 17 章）",
        ContractState.OFFERED,
    ),
    "ch17-contract-class": class_diagram(
        [Contract, Defect, Validity], "契約と効力を妨げる事情（第 17 章）"
    ),
    "ch18-guarantee": class_diagram(
        [Guarantee, GuaranteeKind, Claim, ClaimOrigin], "保証と債権（第 18 章）"
    ),
    "ch18-contract-tables": er_diagram(
        connect_contracts(),
        ["counterparty", "contract", "claim", "guarantee"],
        "取引先・契約・債権・保証の表（第 18 章）",
    ),
    "ch19-limitation": class_diagram(
        [Limitation, LimitationRule], "時効の進行と期間の制限の規則（第 19 章）"
    ),
    "ch20-consumer": class_diagram(
        [ConsumerTransaction, TransactionType, Remedy],
        "消費者との取引と使える手段（第 20 章）",
    ),
    "ch21-kaku-family": object_diagram(KAKU_FAMILY, "創業者の家族（第 21 章）"),
    "ch21-family-tables": er_diagram(
        connect_family(), list(FAMILY_TABLES), "人・親子・婚姻の表（第 21 章）"
    ),
    "ch21-insolvency": decision_table(
        classify_procedure,
        [("目的", list(InsolvencyAim)), ("使える債務者", list(Debtor))],
        "手続き",
    ),
    "ch22-risk": decision_table(
        risk_bearer,
        [("取引条件", list(Incoterm)), ("滅失の前に過ぎた地点", list(Point))],
        "危険を負う当事者",
    ),
    "ch22-all-tables": er_diagram(
        connect_all(),
        list(ALL_TABLES),
        "連載のすべての表（第 22 章）",
        show_columns=False,
    ),
}
