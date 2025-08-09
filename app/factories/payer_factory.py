"""
Factory Pattern for Creating Payer-specific Strategy Instances
"""

from typing import Optional, Dict, Type
from app.strategies.base_payer_strategy import BasePayerStrategy
from app.strategies.anthem_strategy import AnthemStrategy
from app.strategies.aetna_strategy import AetnaStrategy
from app.strategies.uhc_strategy import UnitedHealthcareStrategy
from app.config.payer_config import get_payer_config, get_all_payer_names
import logging

logger = logging.getLogger(__name__)

class PayerStrategyFactory:
    """Factory for creating payer-specific strategy instances"""
    
    # Registry of available payer strategies
    _strategies: Dict[str, Type[BasePayerStrategy]] = {
        'anthem': AnthemStrategy,
        'aetna': AetnaStrategy,
        'united_healthcare': UnitedHealthcareStrategy,
    }
    
    # Alias mappings for common payer name variations
    _payer_aliases = {
        'anthem blue cross': 'anthem',
        'anthem bcbs': 'anthem',
        'anthem blue cross blue shield': 'anthem',
        'bcbs anthem': 'anthem',
        
        'aetna inc': 'aetna',
        'aetna insurance': 'aetna',
        'aetna better health': 'aetna',
        
        'united healthcare': 'united_healthcare',
        'unitedhealthcare': 'united_healthcare',
        'uhc': 'united_healthcare',
        'united health': 'united_healthcare',
        'united health care': 'united_healthcare',
        'optum': 'united_healthcare'  # Optum is UHC's subsidiary
    }
    
    @classmethod
    def create_strategy(cls, payer_name: str, anthropic_api_key: str) -> Optional[BasePayerStrategy]:
        """Create a payer-specific strategy instance
        
        Args:
            payer_name: Name of the payer (case-insensitive)
            anthropic_api_key: API key for Anthropic Claude
            
        Returns:
            BasePayerStrategy instance or None if payer not supported
        """
        try:
            # Normalize payer name
            normalized_name = cls._normalize_payer_name(payer_name)
            
            if not normalized_name:
                logger.error(f"Unsupported payer: {payer_name}")
                return None
            
            # Get strategy class
            strategy_class = cls._strategies.get(normalized_name)
            if not strategy_class:
                logger.error(f"No strategy implementation for: {normalized_name}")
                return None
            
            # Get payer configuration
            config = get_payer_config(normalized_name)
            if not config:
                logger.error(f"No configuration found for: {normalized_name}")
                return None
            
            # Create strategy instance
            strategy = strategy_class(config, anthropic_api_key)
            logger.info(f"Created strategy for {config.name}")
            
            return strategy
            
        except Exception as e:
            logger.error(f"Error creating strategy for {payer_name}: {e}")
            return None
    
    @classmethod
    def _normalize_payer_name(cls, payer_name: str) -> Optional[str]:
        """Normalize payer name to standard format
        
        Args:
            payer_name: Raw payer name from user input
            
        Returns:
            Normalized payer name or None if not found
        """
        if not payer_name:
            return None
        
        # Convert to lowercase and strip whitespace
        normalized = payer_name.lower().strip()
        
        # Check direct match first
        if normalized in cls._strategies:
            return normalized
        
        # Check aliases
        if normalized in cls._payer_aliases:
            return cls._payer_aliases[normalized]
        
        # Check partial matches (for flexibility)
        for alias, standard_name in cls._payer_aliases.items():
            if normalized in alias or alias in normalized:
                return standard_name
        
        # Check if it's a partial match with strategy names
        for strategy_name in cls._strategies.keys():
            if strategy_name in normalized or normalized in strategy_name:
                return strategy_name
        
        return None
    
    @classmethod
    def get_supported_payers(cls) -> Dict[str, str]:
        """Get list of supported payers with their display names
        
        Returns:
            Dict mapping internal names to display names
        """
        supported = {}
        
        for internal_name in cls._strategies.keys():
            config = get_payer_config(internal_name)
            if config:
                supported[internal_name] = config.name
        
        return supported
    
    @classmethod
    def is_payer_supported(cls, payer_name: str) -> bool:
        """Check if a payer is supported
        
        Args:
            payer_name: Payer name to check
            
        Returns:
            True if payer is supported, False otherwise
        """
        return cls._normalize_payer_name(payer_name) is not None
    
    @classmethod
    def register_strategy(cls, payer_name: str, strategy_class: Type[BasePayerStrategy]) -> None:
        """Register a new payer strategy (for extensibility)
        
        Args:
            payer_name: Internal name for the payer
            strategy_class: Strategy class implementation
        """
        if not issubclass(strategy_class, BasePayerStrategy):
            raise ValueError("Strategy class must inherit from BasePayerStrategy")
        
        cls._strategies[payer_name.lower()] = strategy_class
        logger.info(f"Registered strategy for {payer_name}")


# Convenience function for easy access
def create_payer_strategy(payer_name: str, anthropic_api_key: str) -> Optional[BasePayerStrategy]:
    """Convenience function to create payer strategy
    
    Args:
        payer_name: Name of the payer
        anthropic_api_key: API key for Anthropic Claude
        
    Returns:
        BasePayerStrategy instance or None
    """
    return PayerStrategyFactory.create_strategy(payer_name, anthropic_api_key)