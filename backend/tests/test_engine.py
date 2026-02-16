import pytest
from unittest.mock import MagicMock
import pandas as pd
from backend.app.engine.engine import PrescriptiveEngine

@pytest.fixture
def engine():
    return PrescriptiveEngine()

def test_calculate_abc_class(engine):
    """Test ABC classification based on revenue."""
    mock_session = MagicMock()
    
    # Configure the mock session query to return different things
    # based on the number of times it is called.
    mock_total_query = MagicMock()
    mock_total_query.scalar.return_value = 1000.0
    
    mock_data_query = MagicMock()
    mock_data_query.join.return_value.group_by.return_value.order_by.return_value.all.return_value = [
        (1, 850.0), (2, 100.0), (3, 50.0)
    ]
    
    # Assign side_effect as a list to handle ordered calls
    mock_session.query.side_effect = [mock_total_query, mock_data_query]
    
    abc_map = engine.calculate_abc_class(mock_session)
    
    assert abc_map[1] == 'B'
    assert abc_map[2] == 'B'
    assert abc_map[3] == 'C'

def test_get_demand_stats(engine):
    """Test mean and std calculation for demand."""
    mock_session = MagicMock()
    
    # Mock data as row-like objects with attributes
    class MockRow:
        def __init__(self, pid, mean, std):
            self.product_id = pid
            self.mean = mean
            self.std = std
            
    mock_stats = [
        MockRow(1, 10.0, 5.0),
        MockRow(2, 20.0, 0.0)
    ]
    
    mock_session.query.return_value.group_by.return_value.all.return_value = mock_stats
    
    stats = engine.get_demand_stats(mock_session)
    
    assert stats[1]['mean'] == 10.0
    assert stats[1]['std'] == 5.0
    assert stats[2]['mean'] == 20.0
    assert stats[2]['std'] == 0.0

def test_abc_logic_thresholds(engine):
    """Deep check on ABC thresholds (A: Top 80%)."""
    mock_session = MagicMock()
    
    # 1. Mock total revenue
    mock_total_query = MagicMock()
    mock_total_query.scalar.return_value = 1000.0
    
    # 2. Mock revenue data
    mock_data_query = MagicMock()
    mock_data_query.join.return_value.group_by.return_value.order_by.return_value.all.return_value = [
        (1, 800.0), (2, 200.0)
    ]
    
    mock_session.query.side_effect = [mock_total_query, mock_data_query]
    
    abc_map = engine.calculate_abc_class(mock_session)
    assert abc_map[1] == 'A'
    assert abc_map[2] == 'C'
