"""
経営企画部エージェント（マーケティング戦略立案）
市場調査結果を統合し、全社マーケティング戦略を策定する
"""

import json
import re
import anthropic
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown

from models.schemas import (
    CompanyProfile,
    MarketResearchResult,
    MarketingStrategy,
)

console = Console()

STRATEGY_PLANNER_SYSTEM_PROMPT = """
あなたは経営企画部のチーフストラテジストです。ドラッグストアを母体とする商社において、
グローバルマーケティング戦略の立案を担当しています。

あなたの役割：
1. 市場調査結果を総合的に分析し、全社的な戦略の方向性を決定する
2. 各国市場の優先順位付けと資源配分の最適化を提案する
3. 短・中・長期の戦略ロードマップを策定する
4. 各部署（人事部、営業部、物流部、商品調達部）への戦略指針を示す
5. KPIと成功指標を設定する

戦略立案においては以下を重視してください：
- データドリブンな意思決定
- 競争優位性の構築と維持
- リスク分散と機会の最大化
- 組織能力の現実的な評価
- 独占販売契約の戦略的活用
- 商品ポートフォリオの最適化
"""


def create_marketing_strategy(
    client: anthropic.Anthropic,
    company_profile: CompanyProfile,
    research_results: list[MarketResearchResult],
) -> MarketingStrategy:
    """市場調査結果を基に全社マーケティング戦略を策定する"""

    console.print(Panel(
        "[bold]マーケティング戦略立案フェーズ開始[/bold]\n"
        "市場調査結果を統合し、全社戦略を策定します",
        title="🏢 経営企画部エージェント",
        border_style="yellow",
    ))

    # 市場調査結果のサマリーを作成
    research_summary = _format_research_summary(research_results)

    prompt = f"""
以下の企業情報と市場調査結果を基に、包括的なグローバルマーケティング戦略を策定してください。

【企業プロフィール】
- 企業名: {company_profile.name}
- 事業形態: {company_profile.base_business}
- 取扱商品カテゴリ: {', '.join([p.value for p in company_profile.product_categories])}
- 現在の取引国数: {company_profile.total_trading_countries}カ国（うち独占販売契約: {company_profile.exclusive_countries}カ国）

【市場調査結果サマリー】
{research_summary}

以下の形式でJSONを返してください：

{{
  "executive_summary": "エグゼクティブサマリー（300字以上）",
  "strategic_vision": "3〜5年の戦略ビジョン（200字以上）",
  "key_strategic_pillars": [
    "戦略の柱1（詳細説明）",
    "戦略の柱2（詳細説明）",
    "戦略の柱3（詳細説明）",
    "戦略の柱4（詳細説明）"
  ],
  "market_segmentation": "市場セグメンテーション戦略（各国・地域の分類と攻め方）",
  "product_strategy": "商品別戦略（各カテゴリの位置付けと重点施策）",
  "country_priority_matrix": "国別優先度マトリクス（高/中/低優先度の国名と理由）",
  "revenue_targets": "売上目標設定の考え方（成長率・拡張計画など）",
  "kpis": [
    "KPI1",
    "KPI2",
    "KPI3",
    "KPI4",
    "KPI5"
  ]
}}

JSONのみを返してください。マークダウンのコードブロックは不要です。
"""

    console.print("\n[dim]戦略立案中（深い思考を行っています）...[/dim]")

    collected_text = ""
    with client.messages.stream(
        model="claude-opus-4-6",
        max_tokens=8192,
        thinking={"type": "adaptive"},
        output_config={"effort": "max"},
        system=STRATEGY_PLANNER_SYSTEM_PROMPT,
        messages=[{"role": "user", "content": prompt}],
    ) as stream:
        for event in stream:
            if hasattr(event, 'type'):
                if event.type == 'content_block_start':
                    if hasattr(event, 'content_block') and event.content_block.type == 'thinking':
                        console.print("[dim]🤔 深く考察中...[/dim]")
                elif event.type == 'content_block_delta':
                    if hasattr(event, 'delta') and event.delta.type == 'text_delta':
                        collected_text += event.delta.text

    # JSONをパース
    json_text = re.sub(r"```(?:json)?\n?(.*?)\n?```", r"\1", collected_text, flags=re.DOTALL)
    json_text = json_text.strip()

    try:
        data = json.loads(json_text)
        strategy = MarketingStrategy(
            executive_summary=data["executive_summary"],
            strategic_vision=data["strategic_vision"],
            key_strategic_pillars=data["key_strategic_pillars"],
            market_segmentation=data["market_segmentation"],
            product_strategy=data["product_strategy"],
            country_priority_matrix=data["country_priority_matrix"],
            revenue_targets=data["revenue_targets"],
            kpis=data["kpis"],
        )
        console.print("[green]✅ マーケティング戦略の策定完了[/green]")
        return strategy

    except (json.JSONDecodeError, KeyError) as e:
        console.print(f"[yellow]⚠️ JSONパースエラー: {e}[/yellow]")
        # フォールバック
        return MarketingStrategy(
            executive_summary=collected_text[:800],
            strategic_vision="グローバル展開の加速と独占販売契約の戦略的活用",
            key_strategic_pillars=[
                "市場優先度に基づく選択と集中",
                "独占販売契約国での市場シェア拡大",
                "商品ポートフォリオの最適化",
                "デジタル化・EC活用による販路拡大",
            ],
            market_segmentation="優先度別に市場を区分し、段階的展開を図る",
            product_strategy="健康・美容カテゴリを中心に商品展開",
            country_priority_matrix="詳細は調査結果を参照",
            revenue_targets="年間15%成長を目標とする",
            kpis=["売上高成長率", "新規開拓国数", "独占契約維持率", "商品カテゴリ別シェア"],
        )


def _format_research_summary(results: list[MarketResearchResult]) -> str:
    """市場調査結果をプロンプト用にフォーマットする"""
    summary_parts = []
    for r in results:
        summary_parts.append(
            f"【{r.country}（{r.region}）- 優先度: {r.priority_level}】\n"
            f"市場規模: {r.market_size_assessment[:100]}...\n"
            f"主な機会: {', '.join(r.growth_opportunities[:2])}\n"
            f"主なリスク: {', '.join(r.risks[:2])}\n"
            f"推奨商品: {', '.join([p.value for p in r.recommended_products])}\n"
        )
    return "\n".join(summary_parts)


def display_strategy_summary(strategy: MarketingStrategy) -> None:
    """戦略サマリーを表示する"""
    console.print(Panel(
        f"[bold yellow]エグゼクティブサマリー[/bold yellow]\n\n{strategy.executive_summary}",
        title="📋 全社マーケティング戦略",
        border_style="yellow",
    ))

    console.print("\n[bold yellow]戦略ビジョン（3〜5年）[/bold yellow]")
    console.print(strategy.strategic_vision)

    console.print("\n[bold yellow]戦略の柱[/bold yellow]")
    for i, pillar in enumerate(strategy.key_strategic_pillars, 1):
        console.print(f"  {i}. {pillar}")

    console.print("\n[bold yellow]重要KPI[/bold yellow]")
    for kpi in strategy.kpis:
        console.print(f"  • {kpi}")
