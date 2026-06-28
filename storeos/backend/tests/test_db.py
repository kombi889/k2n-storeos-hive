import pytest
from django.db import connection
from db_models.models import Order

@pytest.mark.django_db
def test_db_connection():
    """Verify that the database connection is active."""
    assert connection.is_usable(), "Database connection is not usable."

@pytest.mark.django_db
def test_order_model_creation():
    """Verify that we can create and retrieve an Order model from the database."""
    order = Order.objects.create(total_price=5000.00, status='pending')
    assert order.id is not None
    
    fetched_order = Order.objects.get(id=order.id)
    assert fetched_order.total_price == 5000.00
    assert fetched_order.status == 'pending'
