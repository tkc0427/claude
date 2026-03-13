"""
市場調査エージェント
各国の市場状況を調査・分析し、商品戦略の方向性を提示する
"""

import anthropic
from rich.console import Console
from rich.panel import Panel

from models.schemas import Country, CompanyProfile, MarketResearchResult, ProductCategory

console = Console()

MARKET_RESEARCH_SYSTEM_PROMPT = """
あなたは国際市場調査の専門家です。ドラッグストアを母体とする商社の市場調査部門として、
各国の市場環境を詳細に分析し、以下の商品カテゴリに関する市場機会と課題を評価します：
- 化粧品
- 食品
- 雑貨
- 医薬品
- 健康食品

分析においては以下の観点を必ず含めてください：
1. 市場規模と成長性
2. 消費者トレンドと嗜好
3. 競合環境（国内外のプレイヤー）
4. 規制・法規制環境
5. 流通チャネルの特性
6. 文化的・社会的要因
7. 経済状況と購買力
8. デジタル化・EC普及状況

分析結果は具体的かつ実践的な内容とし、経営企画部が戦略立案に活用できるレベルの情報を提供してください。
"""


def research_country_market(
    client: anthropic.Anthropic,
    country: Country,
    company_profile: CompanyProfile,
) -> MarketResearchResult:
    """指定国の市場調査を実施する"""

    console.print(f"\n[bold cyan]🔍 市場調査中: {country.name}[/bold cyan]")

    prompt = f"""
以下の企業プロフィールと対象国の情報に基づき、詳細な市場調査レポートを作成してください。

【企業情報】
- 企業名: {company_profile.name}
- 事業形態: {company_profile.base_business}
- 取扱商品: {', '.join([p.value for p in company_profile.product_categories])}
- 現在の取引国数: {company_profile.total_trading_countries}カ国
- 独占販売契約国: {company_profile.exclusive_countries}カ国

【調査対象国】
- 国名: {country.name}
- 地域: {country.region}
- 現在の契約形態: {country.contract_type.value}
- 主要取扱商品: {', '.join([p.value for p in country.target_products])}
- 特記事項: {country.notes or 'なし'}

以下の形式でJSON形式の市場調査レポートを作成してください：

{{
  "country": "{country.name}",
  "region": "{country.region}",
  "market_size_assessment": "市場規模の評価（詳細な説明）",
  "consumer_trends": ["トレンド1", "トレンド2", "トレンド3", ...],
  "competitive_landscape": "競合環境の説明",
  "regulatory_environment": "規制環境の説明",
  "growth_opportunities": ["機会1", "機会2", ...],
  "risks": ["リスク1", "リスク2", ...],
  "recommended_products": ["化粧品", "食品", ...],  // ProductCategoryから選択
  "market_entry_strategy": "市場参入・拡大戦略の方向性",
  "priority_level": "高/中/低"
}}

JSONのみを返してください。マークダウンのコードブロックは不要です。
"""

    collected_text = ""
    with client.messages.stream(
        model="claude-opus-4-6",
        max_tokens=4096,
        thinking={"type": "adaptive"},
        system=MARKET_RESEARCH_SYSTEM_PROMPT,
        messages=[{"role": "user", "content": prompt}],
    ) as stream:
        for text in stream.text_stream:
            collected_text += text

    # JSONをパース
    import json
    import re

    # コードブロックを除去
    json_text = re.sub(r"```(?:json)?\n?(.*?)\n?```", r"\1", collected_text, flags=re.DOTALL)
    json_text = json_text.strip()

    try:
        data = json.loads(json_text)
        # recommended_productsをProductCategoryに変換
        product_map = {p.value: p for p in ProductCategory}
        recommended = []
        for p in data.get("recommended_products", []):
            if p in product_map:
                recommended.append(product_map[p])
            else:
                # 部分一致も試みる
                for key, val in product_map.items():
                    if p in key or key in p:
                        recommended.append(val)
                        break
        if not recommended:
            recommended = country.target_products

        result = MarketResearchResult(
            country=data["country"],
            region=data["region"],
            market_size_assessment=data["market_size_assessment"],
            consumer_trends=data["consumer_trends"],
            competitive_landscape=data["competitive_landscape"],
            regulatory_environment=data["regulatory_environment"],
            growth_opportunities=data["growth_opportunities"],
            risks=data["risks"],
            recommended_products=recommended,
            market_entry_strategy=data["market_entry_strategy"],
            priority_level=data["priority_level"],
        )
        console.print(f"  ✅ {country.name}の市場調査完了 (優先度: {result.priority_level})")
        return result

    except (json.JSONDecodeError, KeyError) as e:
        console.print(f"  [yellow]⚠️ JSONパースエラー、フォールバック処理: {e}[/yellow]")
        # フォールバック：テキストから情報を抽出した基本的な結果を返す
        return MarketResearchResult(
            country=country.name,
            region=country.region,
            market_size_assessment=collected_text[:500],
            consumer_trends=["詳細は本文参照"],
            competitive_landscape="詳細は本文参照",
            regulatory_environment="詳細は本文参照",
            growth_opportunities=["詳細は本文参照"],
            risks=["詳細は本文参照"],
            recommended_products=country.target_products,
            market_entry_strategy="詳細は本文参照",
            priority_level="中",
        )


def run_market_research(
    client: anthropic.Anthropic,
    countries: list[Country],
    company_profile: CompanyProfile,
) -> list[MarketResearchResult]:
    """全対象国の市場調査を実施する"""

    console.print(Panel(
        f"[bold]市場調査フェーズ開始[/bold]\n対象国数: {len(countries)}カ国",
        title="📊 市場調査エージェント",
        border_style="cyan",
    ))

    results = []
    for country in countries:
        result = research_country_market(client, country, company_profile)
        results.append(result)

    # 調査結果サマリー
    high_priority = [r for r in results if r.priority_level == "高"]
    mid_priority = [r for r in results if r.priority_level == "中"]
    low_priority = [r for r in results if r.priority_level == "低"]

    console.print(Panel(
        f"[green]調査完了[/green]\n"
        f"高優先度: {len(high_priority)}カ国\n"
        f"中優先度: {len(mid_priority)}カ国\n"
        f"低優先度: {len(low_priority)}カ国",
        title="📊 市場調査完了",
        border_style="green",
    ))

    return results
