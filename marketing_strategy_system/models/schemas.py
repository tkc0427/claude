"""
マーケティング戦略システム - データモデル定義
"""

from pydantic import BaseModel, Field
from typing import List, Optional
from enum import Enum


class ProductCategory(str, Enum):
    COSMETICS = "化粧品"
    FOOD = "食品"
    HOUSEHOLD = "雑貨"
    PHARMACEUTICAL = "医薬品"
    HEALTH_FOOD = "健康食品"


class ContractType(str, Enum):
    EXCLUSIVE = "独占販売契約"
    STANDARD = "通常取引"


class MarketDifficulty(str, Enum):
    HIGH = "高（参入障壁大）"
    MEDIUM = "中（要調査）"
    LOW = "低（参入しやすい）"


class Country(BaseModel):
    name: str = Field(description="国名")
    region: str = Field(description="地域（例: 東南アジア、欧州など）")
    contract_type: ContractType = Field(description="契約種別")
    target_products: List[ProductCategory] = Field(description="主要取扱商品カテゴリ")
    market_difficulty: MarketDifficulty = Field(default=MarketDifficulty.MEDIUM)
    notes: Optional[str] = Field(default=None, description="特記事項")


class CompanyProfile(BaseModel):
    name: str = Field(default="グローバルドラッグストア商事株式会社")
    base_business: str = Field(default="ドラッグストアを母体とする商社")
    product_categories: List[ProductCategory] = Field(
        default_factory=lambda: list(ProductCategory)
    )
    total_trading_countries: int = Field(default=18, description="取引国数")
    exclusive_countries: int = Field(default=7, description="独占販売契約国数")
    standard_countries: int = Field(default=11, description="通常取引国数")


class MarketResearchResult(BaseModel):
    country: str = Field(description="調査対象国")
    region: str = Field(description="地域")
    market_size_assessment: str = Field(description="市場規模の評価")
    consumer_trends: List[str] = Field(description="消費者トレンド")
    competitive_landscape: str = Field(description="競合環境")
    regulatory_environment: str = Field(description="規制環境")
    growth_opportunities: List[str] = Field(description="成長機会")
    risks: List[str] = Field(description="リスク要因")
    recommended_products: List[ProductCategory] = Field(description="推奨商品カテゴリ")
    market_entry_strategy: str = Field(description="市場参入戦略の方向性")
    priority_level: str = Field(description="優先度（高/中/低）")


class MarketingStrategy(BaseModel):
    executive_summary: str = Field(description="エグゼクティブサマリー")
    strategic_vision: str = Field(description="戦略ビジョン（3〜5年）")
    key_strategic_pillars: List[str] = Field(description="戦略の柱")
    market_segmentation: str = Field(description="市場セグメンテーション戦略")
    product_strategy: str = Field(description="商品戦略")
    country_priority_matrix: str = Field(description="国別優先度マトリクス")
    revenue_targets: str = Field(description="売上目標設定の考え方")
    kpis: List[str] = Field(description="重要業績評価指標（KPI）")


class DepartmentActionPlan(BaseModel):
    department: str = Field(description="部署名")
    role_in_strategy: str = Field(description="戦略における役割")
    short_term_actions: List[str] = Field(description="短期施策（〜6ヶ月）")
    mid_term_actions: List[str] = Field(description="中期施策（6ヶ月〜2年）")
    long_term_actions: List[str] = Field(description="長期施策（2年〜）")
    required_resources: str = Field(description="必要リソース")
    cross_department_collaboration: List[str] = Field(description="他部署との連携事項")
    success_metrics: List[str] = Field(description="成功指標")


class MarketingStrategyReport(BaseModel):
    company_profile: CompanyProfile
    market_research_results: List[MarketResearchResult]
    overall_strategy: MarketingStrategy
    department_plans: List[DepartmentActionPlan]
    implementation_roadmap: str = Field(description="実施ロードマップ")
    risk_management: str = Field(description="リスク管理方針")
