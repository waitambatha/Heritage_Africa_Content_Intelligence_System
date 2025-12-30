"""
Configuration settings for Heritage Africa Content Intelligence System.
"""

from dataclasses import dataclass
from typing import Optional


@dataclass
class FeatureFlags:
    """Feature flags for gradual rollout."""
    
    # Gift of Africa program
    enable_gift_of_africa: bool = True      # Referral program active
    enable_holds: bool = True                # 7-day hold system active
    enable_bnpl: bool = False                # KEEP FALSE until custom booking engine
    booking_engine: str = "wetravel"         # Options: "wetravel", "custom"
    
    # Other feature flags can be added here
    enable_anticipatory_responses: bool = True
    enable_multi_interpretation: bool = True


@dataclass
class Config:
    """Main configuration object."""
    
    # Model configuration
    opus_model_id: str = "claude-opus-4.5-20250514"
    default_effort: str = "medium"
    default_temperature: float = 0.7
    
    def __post_init__(self):
        self.features = FeatureFlags()


# Global config instance
config = Config()
