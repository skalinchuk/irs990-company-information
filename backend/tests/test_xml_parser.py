"""Tests for the IRS Form 990 XML parser."""

from decimal import Decimal

import pytest

from app.services.xml_parser import Form990Parser


@pytest.fixture
def parser():
    """Create a parser instance."""
    return Form990Parser()


@pytest.fixture
def sample_xml():
    """Sample Form 990 XML for testing."""
    return b"""<?xml version="1.0" encoding="utf-8"?>
    <Return xmlns="http://www.irs.gov/efile" returnVersion="2023v5.0">
        <ReturnHeader>
            <TaxYr>2023</TaxYr>
            <Filer>
                <EIN>123456789</EIN>
                <BusinessName>
                    <BusinessNameLine1Txt>Test Nonprofit Organization</BusinessNameLine1Txt>
                </BusinessName>
            </Filer>
        </ReturnHeader>
        <ReturnData>
            <IRS990>
                <WebsiteAddressTxt>www.testnpo.org</WebsiteAddressTxt>
                <MissionDesc>To make the world a better place through testing.</MissionDesc>
                <CYTotalRevenueAmt>1000000</CYTotalRevenueAmt>
                <PYTotalRevenueAmt>900000</PYTotalRevenueAmt>
                <CYTotalExpensesAmt>800000</CYTotalExpensesAmt>
                <PYTotalExpensesAmt>750000</PYTotalExpensesAmt>
                <TotalAssetsEOYAmt>500000</TotalAssetsEOYAmt>
                <TotalAssetsBOYAmt>450000</TotalAssetsBOYAmt>
                <TotalEmployeeCnt>50</TotalEmployeeCnt>
            </IRS990>
        </ReturnData>
    </Return>
    """


def test_parser_extracts_basic_info(parser, sample_xml):
    """Test that parser extracts basic organization info."""
    result = parser.parse(sample_xml, "test.xml")

    assert result is not None
    assert result.ein == "123456789"
    assert result.name == "Test Nonprofit Organization"
    assert result.tax_year == 2023


def test_parser_extracts_website(parser, sample_xml):
    """Test website extraction and URL normalization."""
    result = parser.parse(sample_xml, "test.xml")

    assert result is not None
    assert result.website == "https://www.testnpo.org"


def test_parser_extracts_mission(parser, sample_xml):
    """Test mission description extraction."""
    result = parser.parse(sample_xml, "test.xml")

    assert result is not None
    assert "testing" in result.mission.lower()


def test_parser_extracts_financial_data(parser, sample_xml):
    """Test financial data extraction."""
    result = parser.parse(sample_xml, "test.xml")

    assert result is not None
    assert result.total_revenue == Decimal("1000000")
    assert result.total_expenses == Decimal("800000")
    assert result.total_assets == Decimal("500000")


def test_parser_extracts_prior_year_data(parser, sample_xml):
    """Test prior year financial data extraction."""
    result = parser.parse(sample_xml, "test.xml")

    assert result is not None
    assert result.prev_year_revenue == Decimal("900000")
    assert result.prev_year_expenses == Decimal("750000")
    assert result.prev_year_assets == Decimal("450000")


def test_parser_extracts_employee_count(parser, sample_xml):
    """Test employee count extraction."""
    result = parser.parse(sample_xml, "test.xml")

    assert result is not None
    assert result.employee_count == 50


def test_parser_handles_invalid_xml(parser):
    """Test that parser handles invalid XML gracefully."""
    invalid_xml = b"<not valid xml"
    result = parser.parse(invalid_xml, "invalid.xml")

    assert result is None


def test_parser_handles_missing_ein(parser):
    """Test that parser handles missing EIN."""
    xml_without_ein = b"""<?xml version="1.0"?>
    <Return xmlns="http://www.irs.gov/efile">
        <ReturnHeader>
            <TaxYr>2023</TaxYr>
            <Filer>
                <BusinessName>
                    <BusinessNameLine1Txt>Test Org</BusinessNameLine1Txt>
                </BusinessName>
            </Filer>
        </ReturnHeader>
    </Return>
    """
    result = parser.parse(xml_without_ein, "no_ein.xml")

    assert result is None


def test_parser_handles_empty_content(parser):
    """Test that parser handles empty XML content."""
    result = parser.parse(b"", "empty.xml")

    assert result is None
