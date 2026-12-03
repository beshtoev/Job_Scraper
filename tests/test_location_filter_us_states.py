"""Test is_target_location — all 50 US states accepted, international rejected.

This is a regression test for the confirmed bug where 35/50 states were
missing from the location filter, causing jobs to be dropped.
"""
import pytest
import scrape_jobs
from scrape_jobs import is_target_location


# All 50 US states (by full name — what LinkedIn returns)
US_STATES = [
    "Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado",
    "Connecticut", "Delaware", "Florida", "Georgia", "Hawaii", "Idaho",
    "Illinois", "Indiana", "Iowa", "Kansas", "Kentucky", "Louisiana",
    "Maine", "Maryland", "Massachusetts", "Michigan", "Minnesota",
    "Mississippi", "Missouri", "Montana", "Nebraska", "Nevada",
    "New Hampshire", "New Jersey", "New Mexico", "New York",
    "North Carolina", "North Dakota", "Ohio", "Oklahoma", "Oregon",
    "Pennsylvania", "Rhode Island", "South Carolina", "South Dakota",
    "Tennessee", "Texas", "Utah", "Vermont", "Virginia", "Washington",
    "West Virginia", "Wisconsin", "Wyoming",
]


# International locations that must be rejected
INTERNATIONAL = [
    "London, United Kingdom",
    "Cardiff, Wales",
    "Toronto, Canada",
    "Sydney, Australia",
    "Berlin, Germany",
    "Tokyo, Japan",
    "Mumbai, India",
    "Paris, France",
    "Amsterdam, Netherlands",
    "Singapore, Singapore",
    "Dublin, Ireland",
    "Tel Aviv, Israel",
]


@pytest.fixture(autouse=True)
def _us_search_scope(monkeypatch):
    """Keep these generic regression cases independent of a fork owner's config."""
    monkeypatch.setattr(scrape_jobs, "TARGET_COUNTRIES", {"united states"})
    monkeypatch.setattr(scrape_jobs, "TARGET_LOCATIONS", ["remote", "hybrid"])
    monkeypatch.setattr(scrape_jobs, "REQUIRE_COUNTRY_EVIDENCE_FOR_REMOTE", False)


@pytest.mark.parametrize("state", US_STATES)
def test_all_50_states_accepted(state):
    """Every US state must pass the location filter."""
    assert is_target_location(f"City, {state}, United States") is True, (
        f'"{state}" was rejected — location filter bug'
    )


def test_remote():
    assert is_target_location("Remote") is True


def test_remote_united_states():
    assert is_target_location("Remote, United States") is True


def test_hybrid():
    assert is_target_location("Hybrid - Austin, TX") is True


@pytest.mark.parametrize("location", [
    "Toronto, Ontario, Canada",
    "Mississauga, ON, Canada",
    "Mississauga, ON, CA",
    "Markham, Canada",
    "Canada (Remote)",
])
def test_canadian_locations_accepted_when_canada_is_configured(location, monkeypatch):
    monkeypatch.setattr(scrape_jobs, "TARGET_COUNTRIES", {"canada"})
    monkeypatch.setattr(
        scrape_jobs,
        "TARGET_LOCATIONS",
        ["toronto", "mississauga", "markham", "ontario", "canada", "remote"],
    )
    assert is_target_location(location) is True


def test_us_location_rejected_when_only_canada_is_configured(monkeypatch):
    monkeypatch.setattr(scrape_jobs, "TARGET_COUNTRIES", {"canada"})
    monkeypatch.setattr(scrape_jobs, "TARGET_LOCATIONS", ["canada", "remote", "hybrid"])
    assert is_target_location("Hybrid - Austin, TX") is False
    assert is_target_location("Remote, United States") is False


def test_bare_remote_rejected_when_canadian_evidence_is_required(monkeypatch):
    monkeypatch.setattr(scrape_jobs, "TARGET_COUNTRIES", {"canada"})
    monkeypatch.setattr(scrape_jobs, "TARGET_LOCATIONS", ["canada", "remote", "hybrid"])
    monkeypatch.setattr(scrape_jobs, "REQUIRE_COUNTRY_EVIDENCE_FOR_REMOTE", True)
    assert is_target_location("Remote") is False
    assert is_target_location("Hybrid") is False
    assert is_target_location("Remote, Canada") is True


@pytest.mark.parametrize("location", INTERNATIONAL)
def test_international_rejected(location):
    """International locations must be rejected."""
    assert is_target_location(location) is False, (
        f'"{location}" was accepted — should be rejected as international'
    )


def test_empty():
    assert is_target_location("") is False


def test_none():
    assert is_target_location(None) is False  # type: ignore[arg-type]


@pytest.mark.parametrize("location", [
    "Kelowna, British Columbia", "Montreal, Québec", "Halifax, Nova Scotia",
    "Calgary, Alberta", "Moncton, New Brunswick", "Regina, Saskatchewan",
])
def test_full_canadian_province_name_counts_as_canada(location, monkeypatch):
    monkeypatch.setattr(scrape_jobs, "TARGET_COUNTRIES", {"canada"})
    assert is_target_location(location)


def test_us_new_brunswick_is_not_mistaken_for_the_province(monkeypatch):
    monkeypatch.setattr(scrape_jobs, "TARGET_COUNTRIES", {"canada"})
    assert not is_target_location("New Brunswick, NJ")


@pytest.mark.parametrize("location", [
    "New York City; Toronto",
    "Toronto, Ontario, Canada; Milwaukee, Wisconsin, United States",
    "San Francisco, California; Remote, Canada",
])
def test_multi_site_job_is_in_scope_when_any_place_is(location, monkeypatch):
    monkeypatch.setattr(scrape_jobs, "TARGET_COUNTRIES", {"canada"})
    monkeypatch.setattr(scrape_jobs, "TARGET_LOCATIONS", ["toronto"])
    assert is_target_location(location)


def test_multi_site_job_with_no_target_place_stays_out(monkeypatch):
    monkeypatch.setattr(scrape_jobs, "TARGET_COUNTRIES", {"canada"})
    monkeypatch.setattr(scrape_jobs, "TARGET_LOCATIONS", ["toronto"])
    assert not is_target_location("New York City; Austin, Texas; London, United Kingdom")


def test_province_name_then_ca_code_is_canada_not_california(monkeypatch):
    monkeypatch.setattr(scrape_jobs, "TARGET_COUNTRIES", {"canada"})
    for loc in ["Halifax, Nova Scotia, CA", "Montreal, Quebec, CA", "Toronto, Ontario, CA",
                "Vancouver, British Columbia, CA", "Charlottetown, Prince Edward Island, CA"]:
        assert is_target_location(loc), loc
    for loc in ["San Francisco, CA", "Los Angeles, CA", "New Brunswick, NJ"]:
        assert not is_target_location(loc), loc
