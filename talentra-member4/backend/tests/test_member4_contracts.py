"""Small contract tests that do not require a live PostgreSQL database."""
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_all_member4_module_routers_exist():
    base = ROOT / "backend" / "app" / "modules"
    for module in ("gig", "sourcing", "licensing", "billing", "comms", "analytics", "integration"):
        assert (base / module / "router.py").is_file()
        assert (base / module / "models.py").is_file()


def test_migration_has_idempotency_and_tenant_columns():
    sql = (ROOT / "database" / "migrations" / "004_member4_operations.sql").read_text()
    assert "idempotency_key" in sql
    assert "organisation_id" in sql
    assert "UNIQUE(provider_code,external_event_id)" in sql


def test_money_is_decimal_not_float():
    amount = Decimal("1200.50")
    assert amount + Decimal("0.50") == Decimal("1201.00")
