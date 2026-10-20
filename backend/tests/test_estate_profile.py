"""Estate profile / branding serialization."""

from app.models.estate import Estate
from app.services.estate import EstateService


def test_to_profile_merges_logo_url():
    estate = Estate(
        id=1,
        code="SILVERBIRCH",
        name="SilverBirch Estate",
        logo_url="/estates/silverbirch/logo-primary.jpg",
        branding={"display_name": "SilverBirch Estate", "colors": {"primary_teal": "#004866"}},
        settings={"finance": {"resident_service_charge_monthly_kes": 2500}},
        is_active=True,
    )
    profile = EstateService(db=None).to_profile(estate)  # type: ignore[arg-type]
    assert profile.code == "SILVERBIRCH"
    assert profile.branding.logo_url == "/estates/silverbirch/logo-primary.jpg"
    assert profile.branding.colors["primary_teal"] == "#004866"
    assert profile.settings.finance["resident_service_charge_monthly_kes"] == 2500
