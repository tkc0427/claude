"""
マーケティング戦略システム - メインオーケストレーター

概要:
  ドラッグストアを母体とする商社向けの、AI駆動マーケティング戦略立案システム。
  市場調査エージェント → 経営企画部エージェント → 部署別エージェント の
  マルチエージェントワークフローで包括的な戦略を策定する。

使い方:
  python main.py                    # インタラクティブモード
  python main.py --quick            # サンプルデータで素早く実行
  python main.py --output report    # レポートをファイルに保存
"""

import os
import json
import argparse
from datetime import datetime
from pathlib import Path

import anthropic
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt, Confirm
from rich.table import Table
from rich.markdown import Markdown

from models.schemas import (
    Country,
    CompanyProfile,
    ContractType,
    ProductCategory,
    MarketDifficulty,
    MarketingStrategyReport,
)
from agents.market_research_agent import run_market_research
from agents.strategy_planner_agent import create_marketing_strategy, display_strategy_summary
from agents.department_agents import run_department_planning, display_department_plans

load_dotenv()
console = Console()


# ─────────────────────────────────────────────────────────
# デフォルトの取引国データ（18カ国、うち7カ国は独占販売契約）
# ─────────────────────────────────────────────────────────

DEFAULT_COUNTRIES = [
    # 独占販売契約国（7カ国）
    Country(
        name="タイ",
        region="東南アジア",
        contract_type=ContractType.EXCLUSIVE,
        target_products=[ProductCategory.COSMETICS, ProductCategory.HEALTH_FOOD],
        market_difficulty=MarketDifficulty.LOW,
        notes="美容市場が急成長中。K-beautyの影響でアジアコスメへの関心高い",
    ),
    Country(
        name="ベトナム",
        region="東南アジア",
        contract_type=ContractType.EXCLUSIVE,
        target_products=[ProductCategory.COSMETICS, ProductCategory.FOOD, ProductCategory.HEALTH_FOOD],
        market_difficulty=MarketDifficulty.LOW,
        notes="若年人口多く、eコマース急成長。中産階級の拡大が続く",
    ),
    Country(
        name="台湾",
        region="東アジア",
        contract_type=ContractType.EXCLUSIVE,
        target_products=[ProductCategory.PHARMACEUTICAL, ProductCategory.HEALTH_FOOD, ProductCategory.COSMETICS],
        market_difficulty=MarketDifficulty.LOW,
        notes="健康意識高く、日本製品への信頼度が高い",
    ),
    Country(
        name="オーストラリア",
        region="オセアニア",
        contract_type=ContractType.EXCLUSIVE,
        target_products=[ProductCategory.HEALTH_FOOD, ProductCategory.COSMETICS, ProductCategory.HOUSEHOLD],
        market_difficulty=MarketDifficulty.MEDIUM,
        notes="健康・ウェルネス市場が成熟。日本製品のプレミアムイメージ",
    ),
    Country(
        name="UAE",
        region="中東",
        contract_type=ContractType.EXCLUSIVE,
        target_products=[ProductCategory.COSMETICS, ProductCategory.HOUSEHOLD, ProductCategory.FOOD],
        market_difficulty=MarketDifficulty.MEDIUM,
        notes="富裕層多く、高品質製品へのニーズ高い。ハラール対応要",
    ),
    Country(
        name="カナダ",
        region="北米",
        contract_type=ContractType.EXCLUSIVE,
        target_products=[ProductCategory.HEALTH_FOOD, ProductCategory.PHARMACEUTICAL, ProductCategory.COSMETICS],
        market_difficulty=MarketDifficulty.MEDIUM,
        notes="多文化社会。アジア系コミュニティが大きい",
    ),
    Country(
        name="シンガポール",
        region="東南アジア",
        contract_type=ContractType.EXCLUSIVE,
        target_products=[ProductCategory.COSMETICS, ProductCategory.HEALTH_FOOD, ProductCategory.FOOD],
        market_difficulty=MarketDifficulty.LOW,
        notes="アジアのハブ。高所得・高学歴層が中心顧客",
    ),
    # 通常取引国（11カ国）
    Country(
        name="インドネシア",
        region="東南アジア",
        contract_type=ContractType.STANDARD,
        target_products=[ProductCategory.COSMETICS, ProductCategory.FOOD, ProductCategory.HEALTH_FOOD],
        market_difficulty=MarketDifficulty.HIGH,
        notes="人口2.7億人の巨大市場。ハラール認証が必須。島嶼国家で物流複雑",
    ),
    Country(
        name="フィリピン",
        region="東南アジア",
        contract_type=ContractType.STANDARD,
        target_products=[ProductCategory.COSMETICS, ProductCategory.FOOD],
        market_difficulty=MarketDifficulty.MEDIUM,
        notes="美白・スキンケア市場が拡大。SNS影響力大",
    ),
    Country(
        name="マレーシア",
        region="東南アジア",
        contract_type=ContractType.STANDARD,
        target_products=[ProductCategory.COSMETICS, ProductCategory.HEALTH_FOOD, ProductCategory.HOUSEHOLD],
        market_difficulty=MarketDifficulty.MEDIUM,
        notes="多民族国家。ハラール対応重要。EC普及率高い",
    ),
    Country(
        name="韓国",
        region="東アジア",
        contract_type=ContractType.STANDARD,
        target_products=[ProductCategory.COSMETICS, ProductCategory.FOOD],
        market_difficulty=MarketDifficulty.HIGH,
        notes="競合が強い（K-beauty）。独自商品での差別化が必要",
    ),
    Country(
        name="香港",
        region="東アジア",
        contract_type=ContractType.STANDARD,
        target_products=[ProductCategory.PHARMACEUTICAL, ProductCategory.COSMETICS, ProductCategory.FOOD],
        market_difficulty=MarketDifficulty.MEDIUM,
        notes="規制環境が変化中。中国本土へのゲートウェイ機能",
    ),
    Country(
        name="ドイツ",
        region="欧州",
        contract_type=ContractType.STANDARD,
        target_products=[ProductCategory.HEALTH_FOOD, ProductCategory.COSMETICS],
        market_difficulty=MarketDifficulty.HIGH,
        notes="品質基準が非常に高い。EU規制対応必須",
    ),
    Country(
        name="フランス",
        region="欧州",
        contract_type=ContractType.STANDARD,
        target_products=[ProductCategory.COSMETICS, ProductCategory.FOOD],
        market_difficulty=MarketDifficulty.HIGH,
        notes="美容・食品の本場。高品質・デザイン性が求められる",
    ),
    Country(
        name="米国",
        region="北米",
        contract_type=ContractType.STANDARD,
        target_products=[ProductCategory.HEALTH_FOOD, ProductCategory.COSMETICS, ProductCategory.FOOD],
        market_difficulty=MarketDifficulty.HIGH,
        notes="世界最大の消費市場。FDA規制対応が必要",
    ),
    Country(
        name="インド",
        region="南アジア",
        contract_type=ContractType.STANDARD,
        target_products=[ProductCategory.COSMETICS, ProductCategory.HEALTH_FOOD, ProductCategory.FOOD],
        market_difficulty=MarketDifficulty.HIGH,
        notes="急成長中の巨大市場。規制複雑。多様な文化・宗教への配慮必要",
    ),
    Country(
        name="ブラジル",
        region="南米",
        contract_type=ContractType.STANDARD,
        target_products=[ProductCategory.COSMETICS, ProductCategory.FOOD],
        market_difficulty=MarketDifficulty.HIGH,
        notes="中南米最大市場。輸入関税高い。インフレ・為替リスクあり",
    ),
    Country(
        name="サウジアラビア",
        region="中東",
        contract_type=ContractType.STANDARD,
        target_products=[ProductCategory.COSMETICS, ProductCategory.HEALTH_FOOD, ProductCategory.FOOD],
        market_difficulty=MarketDifficulty.MEDIUM,
        notes="Vision 2030政策で経済多角化。ハラール認証必須",
    ),
]


def get_company_profile() -> CompanyProfile:
    """企業プロフィールを返す"""
    return CompanyProfile(
        name="グローバルドラッグストア商事株式会社",
        base_business="ドラッグストアを母体とする商社",
        product_categories=list(ProductCategory),
        total_trading_countries=18,
        exclusive_countries=7,
        standard_countries=11,
    )


def select_target_countries(countries: list[Country], quick_mode: bool = False) -> list[Country]:
    """調査対象国を選択する"""
    if quick_mode:
        # クイックモード：各地域から代表的な国を選択（6カ国）
        quick_selection = ["タイ", "ベトナム", "台湾", "オーストラリア", "UAE", "インドネシア"]
        return [c for c in countries if c.name in quick_selection]

    console.print("\n[bold cyan]対象国の選択[/bold cyan]")

    table = Table(show_header=True, header_style="bold")
    table.add_column("#", width=4)
    table.add_column("国名", width=16)
    table.add_column("地域", width=14)
    table.add_column("契約形態", width=16)
    table.add_column("参入難易度", width=14)

    for i, country in enumerate(countries, 1):
        color = "green" if country.contract_type == ContractType.EXCLUSIVE else "white"
        table.add_row(
            str(i),
            f"[{color}]{country.name}[/{color}]",
            country.region,
            f"[{color}]{country.contract_type.value}[/{color}]",
            country.market_difficulty.value,
        )

    console.print(table)
    console.print("[green]緑色[/green] = 独占販売契約国")

    choice = Prompt.ask(
        "\n調査対象を選択してください",
        choices=["all", "exclusive", "custom"],
        default="all",
    )

    if choice == "all":
        return countries
    elif choice == "exclusive":
        return [c for c in countries if c.contract_type == ContractType.EXCLUSIVE]
    else:
        # カスタム選択
        numbers = Prompt.ask("調査する国番号をカンマ区切りで入力 (例: 1,3,5)")
        selected_indices = [int(n.strip()) - 1 for n in numbers.split(",")]
        return [countries[i] for i in selected_indices if 0 <= i < len(countries)]


def generate_final_report(
    company_profile: CompanyProfile,
    research_results,
    strategy,
    department_plans,
) -> str:
    """最終レポートのMarkdownテキストを生成する"""

    now = datetime.now().strftime("%Y年%m月%d日")

    lines = [
        f"# グローバルマーケティング戦略レポート",
        f"**{company_profile.name}**",
        f"作成日: {now}",
        "",
        "---",
        "",
        "## エグゼクティブサマリー",
        "",
        strategy.executive_summary,
        "",
        "---",
        "",
        "## 戦略ビジョン（3〜5年）",
        "",
        strategy.strategic_vision,
        "",
        "---",
        "",
        "## 戦略の柱",
        "",
    ]

    for i, pillar in enumerate(strategy.key_strategic_pillars, 1):
        lines.append(f"### {i}. {pillar[:30]}...")
        lines.append(pillar)
        lines.append("")

    lines.extend([
        "---",
        "",
        "## 市場セグメンテーション戦略",
        "",
        strategy.market_segmentation,
        "",
        "---",
        "",
        "## 商品戦略",
        "",
        strategy.product_strategy,
        "",
        "---",
        "",
        "## 国別優先度マトリクス",
        "",
        strategy.country_priority_matrix,
        "",
        "---",
        "",
        "## 売上目標",
        "",
        strategy.revenue_targets,
        "",
        "---",
        "",
        "## 重要KPI（KPI）",
        "",
    ])

    for kpi in strategy.kpis:
        lines.append(f"- {kpi}")

    lines.extend([
        "",
        "---",
        "",
        "## 市場調査結果サマリー",
        "",
        f"調査国数: {len(research_results)}カ国",
        "",
    ])

    # 優先度別にグループ化
    for priority in ["高", "中", "低"]:
        countries = [r for r in research_results if r.priority_level == priority]
        if countries:
            lines.append(f"### 優先度「{priority}」の国")
            lines.append("")
            for r in countries:
                lines.append(f"#### {r.country}（{r.region}）")
                lines.append(f"**市場規模評価:** {r.market_size_assessment[:150]}...")
                lines.append("")
                lines.append("**成長機会:**")
                for opp in r.growth_opportunities[:3]:
                    lines.append(f"- {opp}")
                lines.append("")
                lines.append("**主なリスク:**")
                for risk in r.risks[:2]:
                    lines.append(f"- {risk}")
                lines.append("")
                lines.append(f"**推奨商品:** {', '.join([p.value for p in r.recommended_products])}")
                lines.append("")
                lines.append(f"**参入戦略:** {r.market_entry_strategy[:150]}...")
                lines.append("")

    lines.extend([
        "---",
        "",
        "## 部署別アクションプラン",
        "",
    ])

    for plan in department_plans:
        lines.extend([
            f"### {plan.department}",
            "",
            f"**役割:** {plan.role_in_strategy}",
            "",
            "#### 短期施策（〜6ヶ月）",
            "",
        ])
        for action in plan.short_term_actions:
            lines.append(f"- {action}")
        lines.extend([
            "",
            "#### 中期施策（6ヶ月〜2年）",
            "",
        ])
        for action in plan.mid_term_actions:
            lines.append(f"- {action}")
        lines.extend([
            "",
            "#### 長期施策（2年〜）",
            "",
        ])
        for action in plan.long_term_actions:
            lines.append(f"- {action}")
        lines.extend([
            "",
            f"**必要リソース:** {plan.required_resources}",
            "",
            "**他部署との連携:**",
            "",
        ])
        for collab in plan.cross_department_collaboration:
            lines.append(f"- {collab}")
        lines.extend([
            "",
            "**成功指標:**",
            "",
        ])
        for metric in plan.success_metrics:
            lines.append(f"- {metric}")
        lines.extend(["", "---", ""])

    return "\n".join(lines)


def save_report(report_text: str, output_path: str) -> None:
    """レポートをファイルに保存する"""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    if not output_path.endswith(".md"):
        output_path += ".md"

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(report_text)

    console.print(f"\n[green]✅ レポートを保存しました: {output_path}[/green]")


def main():
    parser = argparse.ArgumentParser(
        description="マーケティング戦略システム",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--quick", "-q",
        action="store_true",
        help="クイックモード（6カ国のサンプルデータで実行）",
    )
    parser.add_argument(
        "--output", "-o",
        type=str,
        default=None,
        help="レポート出力先ファイルパス（.md拡張子）",
    )
    parser.add_argument(
        "--json-output", "-j",
        type=str,
        default=None,
        help="JSON形式で結果を保存するファイルパス",
    )
    args = parser.parse_args()

    # ─────────────────────────────────────────────
    # タイトル表示
    # ─────────────────────────────────────────────
    console.print(Panel(
        "[bold white]マーケティング戦略システム[/bold white]\n\n"
        "[dim]ドラッグストアを母体とする商社向け\n"
        "AI駆動グローバルマーケティング戦略立案システム[/dim]\n\n"
        "[cyan]Powered by Claude Opus 4.6 (Adaptive Thinking)[/cyan]",
        title="🌍 Global Marketing Strategy System",
        border_style="bold blue",
        padding=(1, 4),
    ))

    # APIキー確認
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        console.print("[red]❌ ANTHROPIC_API_KEY が設定されていません[/red]")
        console.print("  export ANTHROPIC_API_KEY='your-api-key' を実行してください")
        return

    client = anthropic.Anthropic(api_key=api_key)

    # ─────────────────────────────────────────────
    # 企業プロフィール表示
    # ─────────────────────────────────────────────
    company = get_company_profile()
    console.print(Panel(
        f"企業名: [bold]{company.name}[/bold]\n"
        f"事業形態: {company.base_business}\n"
        f"取扱商品: {', '.join([p.value for p in company.product_categories])}\n"
        f"現在の取引: [green]{company.total_trading_countries}カ国[/green]"
        f"（独占販売契約: [yellow]{company.exclusive_countries}カ国[/yellow]"
        f" / 通常取引: {company.standard_countries}カ国）",
        title="🏢 企業情報",
        border_style="white",
    ))

    # ─────────────────────────────────────────────
    # 対象国の選択
    # ─────────────────────────────────────────────
    target_countries = select_target_countries(DEFAULT_COUNTRIES, quick_mode=args.quick)

    if not target_countries:
        console.print("[red]対象国が選択されていません[/red]")
        return

    console.print(f"\n[bold]調査対象: {len(target_countries)}カ国[/bold]")
    console.print("  " + ", ".join([c.name for c in target_countries]))

    if not args.quick:
        if not Confirm.ask("\n戦略立案を開始しますか？"):
            console.print("キャンセルしました")
            return

    # ─────────────────────────────────────────────
    # Phase 1: 市場調査
    # ─────────────────────────────────────────────
    console.print("\n" + "="*60)
    console.print("[bold]Phase 1: 市場調査[/bold]")
    console.print("="*60)

    research_results = run_market_research(client, target_countries, company)

    # ─────────────────────────────────────────────
    # Phase 2: マーケティング戦略立案（経営企画部）
    # ─────────────────────────────────────────────
    console.print("\n" + "="*60)
    console.print("[bold]Phase 2: マーケティング戦略立案（経営企画部）[/bold]")
    console.print("="*60)

    strategy = create_marketing_strategy(client, company, research_results)
    display_strategy_summary(strategy)

    # ─────────────────────────────────────────────
    # Phase 3: 部署別アクションプラン策定
    # ─────────────────────────────────────────────
    console.print("\n" + "="*60)
    console.print("[bold]Phase 3: 部署別アクションプラン策定[/bold]")
    console.print("="*60)

    department_plans = run_department_planning(
        client, company, strategy, research_results
    )
    display_department_plans(department_plans)

    # ─────────────────────────────────────────────
    # 最終レポート生成
    # ─────────────────────────────────────────────
    console.print("\n" + "="*60)
    console.print("[bold]最終レポート生成[/bold]")
    console.print("="*60)

    report_text = generate_final_report(company, research_results, strategy, department_plans)

    # デフォルト出力パス
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    default_output = f"reports/marketing_strategy_{timestamp}.md"
    output_path = args.output or default_output
    save_report(report_text, output_path)

    # JSON出力（オプション）
    if args.json_output:
        report_obj = MarketingStrategyReport(
            company_profile=company,
            market_research_results=research_results,
            overall_strategy=strategy,
            department_plans=department_plans,
            implementation_roadmap=strategy.strategic_vision,
            risk_management="詳細はレポート参照",
        )
        json_path = args.json_output if args.json_output.endswith(".json") else args.json_output + ".json"
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(report_obj.model_dump(), f, ensure_ascii=False, indent=2, default=str)
        console.print(f"[green]✅ JSONレポートを保存しました: {json_path}[/green]")

    # 完了メッセージ
    console.print(Panel(
        "[bold green]🎉 マーケティング戦略立案が完了しました！[/bold green]\n\n"
        f"調査国数: {len(research_results)}カ国\n"
        f"策定部署: {', '.join([p.department for p in department_plans])}\n"
        f"レポート: {output_path}",
        title="✅ 完了",
        border_style="green",
        padding=(1, 2),
    ))


if __name__ == "__main__":
    main()
