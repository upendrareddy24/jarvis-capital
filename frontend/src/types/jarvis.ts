export interface BuffettAssessment {
  score: number;
  intrinsic_value_per_share: number | null;
  margin_of_safety_pct: number | null;
  fcf_yield_pct: number | null;
  moat_rating: string;
  verdict: string;
  wacc_used_pct: number;
  evidence: string[];
  warnings: string[];
}

export interface MungerAssessment {
  score: number;
  quality_grade: string;
  too_hard_pile: boolean;
  inversion_flags: string[];
  evidence: string[];
  warnings: string[];
}

export interface SwingTradePlan {
  entry_zone_low: number;
  entry_zone_high: number;
  stop_loss: number;
  target_3_6m: number;
  risk_per_share_pct: number;
  upside_to_target_pct: number;
  reward_risk_ratio: number;
}

export interface AckmanAssessment {
  score: number;
  catalyst_score: number;
  asymmetry_rating: string;
  insider_signal: string;
  trade_plan: SwingTradePlan;
  evidence: string[];
  warnings: string[];
}

export interface KevSystemOne {
  ticker: string;
  mode: string;
  p_outperform_6m: number;
  p_capital_preservation: number;
  recommended_bucket: string;
  bucket_probabilities: Record<string, number>;
  conviction_tier: number;
  conviction_label: string;
}

export interface SecFilingRef {
  form: string;
  filing_date: string;
  accession_number: string;
  primary_document: string;
  url: string;
}

export interface InsiderTrade {
  filing_date: string;
  transaction_date: string;
  owner_name: string;
  owner_title: string;
  transaction_code: string;
  acquired_disposed: string;
  shares: number | null;
  price_per_share: number | null;
  value: number | null;
}

export interface SecSummary {
  ticker: string;
  cik: string | null;
  recent_filings: SecFilingRef[];
  insider_trades: InsiderTrade[];
  open_market_buys_count: number;
  open_market_buys_value: number;
  open_market_sells_count: number;
  source_status: string;
}

export interface BookScore {
  key: string;
  title: string;
  score: number | null;
  weight: number;
  evidence: string[];
  warnings: string[];
  missing_inputs: string[];
}

export interface StockPick {
  rank: number;
  ticker: string;
  name: string;
  asset_type: string;
  sector: string;
  industry: string;
  price: number;
  as_of: string;
  composite_score: number;
  evidence_coverage: number;
  status: string;
  value_council_score: number;
  swing_council_score: number;
  technicals: {
    return_5d: number | null;
    return_21d: number | null;
    return_63d: number | null;
    return_126d: number | null;
    return_252d: number | null;
    sma_50: number | null;
    sma_150: number | null;
    sma_200: number | null;
    rsi_14: number | null;
    atr_percent: number | null;
    volume_ratio: number | null;
    distance_from_52w_high: number | null;
    relative_strength_63d: number | null;
    realized_volatility_63d: number | null;
  };
  fundamentals: {
    revenue_growth: number | null;
    earnings_growth: number | null;
    gross_margin: number | null;
    operating_margin: number | null;
    profit_margin: number | null;
    return_on_equity: number | null;
    return_on_assets: number | null;
    debt_to_equity: number | null;
    current_ratio: number | null;
    free_cashflow: number | null;
    market_cap: number | null;
    trailing_pe: number | null;
    forward_pe: number | null;
    peg_ratio: number | null;
    price_to_book: number | null;
  } | null;
  buffett: BuffettAssessment;
  munger: MungerAssessment;
  ackman: AckmanAssessment;
  kev_system_one: KevSystemOne;
  book_scores: BookScore[];
  risks: {
    overall: number;
    labels: string[];
    thesis_breakers: string[];
    suitability: string;
  };
  catalysts: Array<{
    headline: string;
    published_at: string | null;
    source_name: string;
    url: string;
    categories: string[];
    sentiment: number;
  }>;
  sec_edgar: SecSummary | null;
}

export interface OptionPick {
  rank: number;
  underlying_ticker: string;
  underlying_name: string;
  sector: string;
  underlying_score: number;
  underlying_risk: number;
  technical_readiness_score: number;
  iv_value_score: number;
  liquidity_score: number;
  iv_to_realized_volatility: number;
  setup_score: number;
  horizon_bucket: string;
  cost_per_contract: number;
  breakeven_move_pct: number;
  greeks: {
    delta: number;
    gamma: number;
    theta_daily: number;
    vega_per_1pct_iv: number;
    theoretical_price: number;
    model_note: string;
  };
  payoff_curve: Array<{
    move_pct: number;
    spot_price: number;
    expiry_pnl_dollars: number;
    expiry_pnl_pct: number;
    mid_horizon_pnl_dollars: number;
    mid_horizon_pnl_pct: number;
  }>;
  contract: {
    ticker: string;
    contract_symbol: string;
    option_type: string;
    expiration: string;
    days_to_expiry: number;
    strike: number;
    bid: number;
    ask: number;
    midpoint: number;
    last_price: number | null;
    volume: number | null;
    open_interest: number | null;
    implied_volatility: number;
    underlying_price: number;
    spread_percent: number;
    moneyness_percent: number;
    iv_implied_move_percent: number;
    iv_implied_move_dollars: number;
    break_even: number;
  };
  council_summary?: {
    buffett_score: number;
    munger_score: number;
    ackman_score: number;
    kev_p_outperform: number;
    kev_conviction: string;
  };
  evidence: string[];
  warnings: string[];
}

export interface ProviderCatalogItem {
  id: string;
  name: string;
  tier: string;
  monthly_cost: string;
  affordability_score: number;
  value_score: number;
  best_for: string;
  data_coverage: string[];
  limitations: string;
  env_var: string | null;
  recommended: boolean;
}

export interface DashboardPayload {
  run_id: string;
  generated_at: string;
  regime: {
    as_of: string;
    label: string;
    score: number;
    spy_above_200d: boolean | null;
    qqq_above_200d: boolean | null;
    breadth: number | null;
    warnings: string[];
  };
  macro: {
    as_of: string;
    treasury_10y: number;
    treasury_2y: number | null;
    tbill_3m: number;
    yield_curve_10y_2y: number | null;
    vix: number | null;
    vix_regime: string;
    source: string;
  };
  sector_rotation: Array<{
    ticker: string;
    name: string;
    sector: string;
    return_21d: number | null;
    return_63d: number | null;
    relative_strength_63d: number | null;
    score: number;
    phase: string;
  }>;
  top_5_value: StockPick[];
  top_5_swing: StockPick[];
  top_5_options: OptionPick[];
  universe_analyzed: number;
  source_status: Record<string, unknown>;
  provider_catalog: ProviderCatalogItem[];
  notices: string[];
  scan_status?: {
    running: boolean;
    started_at: string | null;
    finished_at: string | null;
    last_error: string | null;
  };
}
