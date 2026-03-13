"""
各部署エージェント
マーケティング戦略を受け取り、各部署固有のアクションプランを策定する

対象部署：
- 人事部
- 営業部
- 物流部
- 商品調達部
"""

import json
import re
import anthropic
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from models.schemas import (
    CompanyProfile,
    MarketingStrategy,
    MarketResearchResult,
    DepartmentActionPlan,
)

console = Console()


# ─────────────────────────────────────────────────────────
# 人事部エージェント
# ─────────────────────────────────────────────────────────

HR_SYSTEM_PROMPT = """
あなたは人事部長です。グローバル展開するドラッグストア商社の人事戦略を担当しています。

担当領域：
- グローバル人材の採用・育成計画
- 海外駐在員の管理・サポート
- 現地スタッフの採用・研修
- 組織体制の設計・変更
- 評価制度・報酬制度の整備
- 多様性・インクルージョン推進
- 人材開発・能力向上プログラム

視点：
- 「人」こそが競争優位の源泉であるという信念
- グローバルと現地の最適バランス
- 法令遵守と倫理的な人事管理
- 長期的な組織能力構築
"""

# ─────────────────────────────────────────────────────────
# 営業部エージェント
# ─────────────────────────────────────────────────────────

SALES_SYSTEM_PROMPT = """
あなたは営業部長です。グローバル展開するドラッグストア商社の営業戦略を担当しています。

担当領域：
- 各国・各地域の販売戦略立案・実行
- 新規顧客開拓・既存顧客深耕
- 独占販売契約国の売上最大化
- 新規取引国の開拓
- 販売チャネル（小売・EC・卸など）の管理
- 顧客関係管理（CRM）
- プロモーション・キャンペーン企画
- 価格戦略・競合対応

視点：
- 売上・利益の最大化
- 顧客ニーズへの迅速な対応
- デジタル・リアルの融合（OMO）
- データドリブンな営業活動
"""

# ─────────────────────────────────────────────────────────
# 物流部エージェント
# ─────────────────────────────────────────────────────────

LOGISTICS_SYSTEM_PROMPT = """
あなたは物流部長です。グローバル展開するドラッグストア商社のサプライチェーン・物流戦略を担当しています。

担当領域：
- 国際物流・輸送ネットワークの構築・最適化
- 在庫管理・倉庫運営
- 通関・輸出入手続き
- コールドチェーン管理（医薬品・食品）
- 物流コスト削減・効率化
- サプライチェーンリスク管理
- 配送品質・リードタイム管理
- 環境に配慮した物流（グリーンロジスティクス）

視点：
- 適正在庫でのコスト最小化
- 高品質・高速・安定した商品供給
- 規制対応（医薬品・食品の特殊管理）
- 災害・パンデミック等への耐性強化
"""

# ─────────────────────────────────────────────────────────
# 商品調達部エージェント
# ─────────────────────────────────────────────────────────

PROCUREMENT_SYSTEM_PROMPT = """
あなたは商品調達部長です。グローバル展開するドラッグストア商社の商品調達・ソーシング戦略を担当しています。

担当領域：
- 各商品カテゴリのグローバル調達戦略
- サプライヤー選定・管理・関係構築
- 独占販売契約商品の仕入れ交渉
- 新商品・新ブランドの発掘・導入
- 品質管理・安全性確認
- 価格交渉・コスト管理
- 各国規制に対応した商品選定
- プライベートブランド開発

視点：
- 品質・コスト・供給安定性のバランス
- 各市場ニーズに合った商品ポートフォリオ
- サプライヤーとのWin-Winパートナーシップ
- 商品の差別化・独自性
"""


def _create_department_action_plan(
    client: anthropic.Anthropic,
    department_name: str,
    system_prompt: str,
    company_profile: CompanyProfile,
    strategy: MarketingStrategy,
    research_results: list[MarketResearchResult],
) -> DepartmentActionPlan:
    """各部署のアクションプランを策定する"""

    console.print(f"\n[bold magenta]📋 {department_name}のアクションプラン策定中...[/bold magenta]")

    # 高優先度国のリストを作成
    high_priority_countries = [r.country for r in research_results if r.priority_level == "高"]
    all_countries = [r.country for r in research_results]

    prompt = f"""
以下の全社マーケティング戦略を受けて、{department_name}として具体的なアクションプランを策定してください。

【全社戦略サマリー】
エグゼクティブサマリー: {strategy.executive_summary[:300]}

戦略の柱:
{chr(10).join([f'- {p}' for p in strategy.key_strategic_pillars])}

市場セグメンテーション: {strategy.market_segmentation[:200]}

商品戦略: {strategy.product_strategy[:200]}

高優先度国: {', '.join(high_priority_countries) if high_priority_countries else '調査中'}
全取引国: {', '.join(all_countries[:10])}...（計{len(all_countries)}カ国）

KPI: {', '.join(strategy.kpis[:5])}

【{department_name}への指示】
上記の全社戦略を実現するために、{department_name}として具体的に何をすべきか、
短期・中期・長期の施策を詳細に策定してください。
他部署との連携も含めて、実行可能な計画を立ててください。

以下のJSON形式で回答してください：

{{
  "department": "{department_name}",
  "role_in_strategy": "全社戦略における{department_name}の役割（150字以上）",
  "short_term_actions": [
    "短期施策1（〜6ヶ月）：具体的な行動",
    "短期施策2（〜6ヶ月）：具体的な行動",
    "短期施策3（〜6ヶ月）：具体的な行動",
    "短期施策4（〜6ヶ月）：具体的な行動",
    "短期施策5（〜6ヶ月）：具体的な行動"
  ],
  "mid_term_actions": [
    "中期施策1（6ヶ月〜2年）：具体的な行動",
    "中期施策2（6ヶ月〜2年）：具体的な行動",
    "中期施策3（6ヶ月〜2年）：具体的な行動",
    "中期施策4（6ヶ月〜2年）：具体的な行動"
  ],
  "long_term_actions": [
    "長期施策1（2年〜）：具体的な行動",
    "長期施策2（2年〜）：具体的な行動",
    "長期施策3（2年〜）：具体的な行動"
  ],
  "required_resources": "必要リソース（人員・予算・システムなど）の概要",
  "cross_department_collaboration": [
    "連携部署1との連携内容",
    "連携部署2との連携内容",
    "連携部署3との連携内容"
  ],
  "success_metrics": [
    "成功指標1",
    "成功指標2",
    "成功指標3",
    "成功指標4"
  ]
}}

JSONのみを返してください。マークダウンのコードブロックは不要です。
"""

    collected_text = ""
    with client.messages.stream(
        model="claude-opus-4-6",
        max_tokens=6144,
        thinking={"type": "adaptive"},
        system=system_prompt,
        messages=[{"role": "user", "content": prompt}],
    ) as stream:
        for text in stream.text_stream:
            collected_text += text

    # JSONをパース
    json_text = re.sub(r"```(?:json)?\n?(.*?)\n?```", r"\1", collected_text, flags=re.DOTALL)
    json_text = json_text.strip()

    try:
        data = json.loads(json_text)
        plan = DepartmentActionPlan(
            department=data["department"],
            role_in_strategy=data["role_in_strategy"],
            short_term_actions=data["short_term_actions"],
            mid_term_actions=data["mid_term_actions"],
            long_term_actions=data["long_term_actions"],
            required_resources=data["required_resources"],
            cross_department_collaboration=data["cross_department_collaboration"],
            success_metrics=data["success_metrics"],
        )
        console.print(f"  ✅ {department_name}のアクションプラン完成")
        return plan

    except (json.JSONDecodeError, KeyError) as e:
        console.print(f"  [yellow]⚠️ パースエラー: {e}、フォールバック処理[/yellow]")
        return DepartmentActionPlan(
            department=department_name,
            role_in_strategy=f"{department_name}として全社戦略の実現に貢献する",
            short_term_actions=["現状分析と課題整理", "体制整備", "優先施策の特定"],
            mid_term_actions=["中核施策の実行", "KPI達成に向けた取り組み"],
            long_term_actions=["持続的成長の実現"],
            required_resources="詳細は内部検討が必要",
            cross_department_collaboration=["他部署との連携強化"],
            success_metrics=["売上目標達成率", "顧客満足度"],
        )


def run_department_planning(
    client: anthropic.Anthropic,
    company_profile: CompanyProfile,
    strategy: MarketingStrategy,
    research_results: list[MarketResearchResult],
) -> list[DepartmentActionPlan]:
    """全部署のアクションプランを策定する"""

    console.print(Panel(
        "[bold]部署別アクションプラン策定フェーズ開始[/bold]\n"
        "全社戦略を各部署の具体的行動計画に落とし込みます",
        title="🏭 部署別エージェント群",
        border_style="magenta",
    ))

    departments = [
        ("人事部", HR_SYSTEM_PROMPT),
        ("営業部", SALES_SYSTEM_PROMPT),
        ("物流部", LOGISTICS_SYSTEM_PROMPT),
        ("商品調達部", PROCUREMENT_SYSTEM_PROMPT),
    ]

    plans = []
    for dept_name, dept_prompt in departments:
        plan = _create_department_action_plan(
            client=client,
            department_name=dept_name,
            system_prompt=dept_prompt,
            company_profile=company_profile,
            strategy=strategy,
            research_results=research_results,
        )
        plans.append(plan)

    console.print(Panel(
        f"[green]全部署のアクションプラン策定完了[/green]\n"
        f"策定部署: {', '.join([p.department for p in plans])}",
        title="✅ 部署別計画完了",
        border_style="green",
    ))

    return plans


def display_department_plans(plans: list[DepartmentActionPlan]) -> None:
    """部署別アクションプランを表示する"""
    for plan in plans:
        console.print(f"\n{'='*60}")
        console.print(Panel(
            f"[bold]{plan.role_in_strategy}[/bold]",
            title=f"🏢 {plan.department}",
            border_style="blue",
        ))

        # アクションプランテーブル
        table = Table(show_header=True, header_style="bold")
        table.add_column("期間", style="cyan", width=12)
        table.add_column("施策内容", width=60)

        for action in plan.short_term_actions:
            table.add_row("短期（〜6M）", action)
        for action in plan.mid_term_actions:
            table.add_row("中期（6M〜2Y）", action)
        for action in plan.long_term_actions:
            table.add_row("長期（2Y〜）", action)

        console.print(table)

        console.print(f"\n[yellow]必要リソース:[/yellow] {plan.required_resources}")

        console.print("\n[yellow]他部署との連携:[/yellow]")
        for collab in plan.cross_department_collaboration:
            console.print(f"  → {collab}")

        console.print("\n[yellow]成功指標:[/yellow]")
        for metric in plan.success_metrics:
            console.print(f"  ✓ {metric}")
