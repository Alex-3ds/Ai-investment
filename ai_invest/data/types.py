from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import pandas as pd

AssetClass = Literal["crypto", "stock"]


@dataclass
class Asset:
    symbol: str
    name: str
    asset_class: AssetClass
    price: float
    market_cap: float | None
    history: pd.DataFrame  # columns: ['close'] indexed by date


@dataclass
class ScoredAsset:
    asset: Asset
    score: float
    indicators: dict[str, float]

    @property
    def symbol(self) -> str:
        return self.asset.symbol

    @property
    def name(self) -> str:
        return self.asset.name

    @property
    def asset_class(self) -> AssetClass:
        return self.asset.asset_class
