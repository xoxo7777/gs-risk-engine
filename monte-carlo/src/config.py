from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application configuration loaded from environment variables with sensible defaults.
    """

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Monte Carlo simulation parameters
    num_simulations: int = 10000
    confidence_levels: List[float] = [0.95, 0.99]
    risk_free_rate: float = 0.05

    # Default market assumptions
    default_annual_volatility: float = 0.20  # 20% annual vol
    default_annual_drift: float = 0.07  # 7% annual return (equity risk premium)

    # Trading calendar
    trading_days_per_year: int = 252

    # Newton-Raphson implied vol solver
    implied_vol_max_iterations: int = 100
    implied_vol_tolerance: float = 1e-6
    implied_vol_initial_guess: float = 0.20

    # API
    api_title: str = "GS Risk Engine - Monte Carlo Service"
    api_version: str = "1.0.0"


settings = Settings()
