"""
XML Parser for IRS Form 990 filings.

The IRS Form 990 XML schema has evolved over the years, so we need to handle
multiple versions and namespaces. This parser extracts key information from
the ReturnData section of the filing.

Reference:
- Form 990 Schema: https://www.irs.gov/e-file-providers/current-valid-xml-schemas-and-business-rules-for-exempt-organizations-modernized-e-file
"""

import contextlib
from dataclasses import dataclass, field
from decimal import Decimal

from lxml import etree

from app.core.logging import get_logger

logger = get_logger(__name__)


@dataclass
class PersonnelInfo:
    """Parsed key personnel information."""

    full_name: str
    title: str
    compensation: Decimal | None = None
    hours_per_week: float | None = None


@dataclass
class ExpenseInfo:
    """Parsed expense category information."""

    category_name: str
    amount: Decimal


@dataclass
class ParsedForm990:
    """Parsed data from a Form 990 filing."""

    ein: str
    name: str
    tax_year: int
    website: str | None = None
    mission: str | None = None

    # Current year financials
    total_revenue: Decimal = Decimal("0")
    total_expenses: Decimal = Decimal("0")
    total_assets: Decimal = Decimal("0")
    employee_count: int = 0

    # Previous year financials (from the same filing)
    prev_year_revenue: Decimal | None = None
    prev_year_expenses: Decimal | None = None
    prev_year_assets: Decimal | None = None
    prev_year_employee_count: int | None = None

    # Related data
    key_personnel: list[PersonnelInfo] = field(default_factory=list)
    expense_categories: list[ExpenseInfo] = field(default_factory=list)


class Form990Parser:
    """
    Parser for IRS Form 990 XML files.

    Handles multiple schema versions and extracts relevant data for analysis.
    """

    # Common namespaces used in Form 990 XML files
    NAMESPACES = {
        "irs": "http://www.irs.gov/efile",
    }

    def __init__(self) -> None:
        self.logger = get_logger(f"{__name__}.{self.__class__.__name__}")

    def parse(self, xml_content: bytes, filename: str = "unknown") -> ParsedForm990 | None:
        """
        Parse a Form 990 XML file and extract relevant data.

        Args:
            xml_content: Raw XML content as bytes
            filename: Name of the file being parsed (for logging)

        Returns:
            ParsedForm990 object or None if parsing fails
        """
        try:
            root = etree.fromstring(xml_content)
        except etree.XMLSyntaxError as e:
            self.logger.error(f"XML syntax error in {filename}: {e}")
            return None

        # Try to find the namespace
        ns = self._detect_namespace(root)

        # Extract basic information
        ein = self._get_text(root, ".//irs:Filer/irs:EIN", ns)
        if not ein:
            ein = self._get_text(root, ".//EIN", {})  # Try without namespace
        if not ein:
            self.logger.warning(f"No EIN found in {filename}")
            return None

        # Get organization name
        name = self._get_org_name(root, ns)
        if not name:
            self.logger.warning(f"No organization name found in {filename}")
            return None

        # Get tax year
        tax_year = self._get_tax_year(root, ns)
        if not tax_year:
            self.logger.warning(f"No tax year found in {filename}")
            return None

        # Create parsed result
        result = ParsedForm990(
            ein=ein,
            name=name,
            tax_year=tax_year,
            website=self._get_website(root, ns),
            mission=self._get_mission(root, ns),
            total_revenue=self._get_revenue(root, ns),
            total_expenses=self._get_expenses(root, ns),
            total_assets=self._get_assets(root, ns),
            employee_count=self._get_employee_count(root, ns),
            prev_year_revenue=self._get_prev_year_revenue(root, ns),
            prev_year_expenses=self._get_prev_year_expenses(root, ns),
            prev_year_assets=self._get_prev_year_assets(root, ns),
            prev_year_employee_count=self._get_prev_year_employee_count(root, ns),
            key_personnel=self._get_key_personnel(root, ns),
            expense_categories=self._get_expense_categories(root, ns),
        )

        return result

    def _detect_namespace(self, root: etree._Element) -> dict[str, str]:
        """Detect the namespace used in the XML document."""
        # Get the default namespace if present
        nsmap = root.nsmap
        if None in nsmap:
            return {"irs": nsmap[None]}
        if "irs" in nsmap:
            return {"irs": nsmap["irs"]}
        # Try common IRS namespace
        return self.NAMESPACES

    def _get_text(
        self,
        element: etree._Element,
        xpath: str,
        ns: dict[str, str],
        default: str | None = None,
    ) -> str | None:
        """Get text content from an XPath expression."""
        try:
            result = element.xpath(xpath, namespaces=ns)
            if result:
                if isinstance(result[0], etree._Element):
                    text = result[0].text
                    return str(text) if text is not None else None
                return str(result[0])
        except Exception:
            pass
        return default

    def _get_decimal(
        self,
        element: etree._Element,
        xpath: str,
        ns: dict[str, str],
        default: Decimal = Decimal("0"),
    ) -> Decimal:
        """Get decimal value from an XPath expression."""
        text = self._get_text(element, xpath, ns)
        if text:
            try:
                # Remove commas and whitespace
                cleaned = text.replace(",", "").strip()
                return Decimal(cleaned)
            except Exception:
                pass
        return default

    def _get_int(
        self,
        element: etree._Element,
        xpath: str,
        ns: dict[str, str],
        default: int = 0,
    ) -> int:
        """Get integer value from an XPath expression."""
        text = self._get_text(element, xpath, ns)
        if text:
            try:
                return int(text.replace(",", "").strip())
            except Exception:
                pass
        return default

    def _get_org_name(self, root: etree._Element, ns: dict[str, str]) -> str | None:
        """Extract organization name from various possible locations."""
        # Try multiple paths for organization name
        paths = [
            ".//irs:Filer/irs:BusinessName/irs:BusinessNameLine1Txt",
            ".//irs:Filer/irs:BusinessName/irs:BusinessNameLine1",
            ".//irs:ReturnHeader/irs:Filer/irs:BusinessName/irs:BusinessNameLine1Txt",
            ".//irs:IRS990/irs:BusinessName/irs:BusinessNameLine1Txt",
        ]
        for path in paths:
            name = self._get_text(root, path, ns)
            if name:
                return name.strip()

        # Try without namespace
        no_ns_paths = [
            ".//BusinessNameLine1Txt",
            ".//BusinessNameLine1",
        ]
        for path in no_ns_paths:
            result = root.xpath(path)
            if result and result[0].text:
                text = result[0].text
                return str(text).strip() if text else None

        return None

    def _get_tax_year(self, root: etree._Element, ns: dict[str, str]) -> int | None:
        """Extract tax year from the filing."""
        paths = [
            ".//irs:ReturnHeader/irs:TaxYr",
            ".//irs:ReturnHeader/irs:TaxYear",
            ".//irs:TaxYr",
        ]
        for path in paths:
            year = self._get_int(root, path, ns, default=0)
            if year > 2000:
                return year

        # Try without namespace
        result = root.xpath(".//TaxYr | .//TaxYear")
        if result and result[0].text:
            try:
                return int(result[0].text)
            except ValueError:
                pass

        return None

    def _get_website(self, root: etree._Element, ns: dict[str, str]) -> str | None:
        """Extract organization website."""
        paths = [
            ".//irs:IRS990/irs:WebsiteAddressTxt",
            ".//irs:WebsiteAddressTxt",
        ]
        for path in paths:
            website = self._get_text(root, path, ns)
            if website:
                website = website.strip()
                if website and website.lower() != "n/a":
                    # Ensure URL has protocol
                    if not website.startswith(("http://", "https://")):
                        website = f"https://{website}"
                    return website
        return None

    def _get_mission(self, root: etree._Element, ns: dict[str, str]) -> str | None:
        """Extract organization mission/activity description."""
        paths = [
            ".//irs:IRS990/irs:MissionDesc",
            ".//irs:IRS990/irs:ActivityOrMissionDesc",
            ".//irs:MissionDesc",
            ".//irs:ActivityOrMissionDesc",
            ".//irs:IRS990/irs:Desc",
        ]
        for path in paths:
            mission = self._get_text(root, path, ns)
            if mission:
                return mission.strip()[:2000]  # Limit length
        return None

    def _get_revenue(self, root: etree._Element, ns: dict[str, str]) -> Decimal:
        """Extract total revenue for current year."""
        paths = [
            ".//irs:IRS990/irs:CYTotalRevenueAmt",
            ".//irs:IRS990/irs:TotalRevenueAmt",
            ".//irs:CYTotalRevenueAmt",
            ".//irs:TotalRevenueCurrentYear",
        ]
        for path in paths:
            revenue = self._get_decimal(root, path, ns)
            if revenue != Decimal("0"):
                return revenue
        return Decimal("0")

    def _get_expenses(self, root: etree._Element, ns: dict[str, str]) -> Decimal:
        """Extract total expenses for current year."""
        paths = [
            ".//irs:IRS990/irs:CYTotalExpensesAmt",
            ".//irs:IRS990/irs:TotalFunctionalExpensesAmt",
            ".//irs:CYTotalExpensesAmt",
            ".//irs:TotalExpensesCurrentYear",
        ]
        for path in paths:
            expenses = self._get_decimal(root, path, ns)
            if expenses != Decimal("0"):
                return expenses
        return Decimal("0")

    def _get_assets(self, root: etree._Element, ns: dict[str, str]) -> Decimal:
        """Extract total assets."""
        paths = [
            ".//irs:IRS990/irs:TotalAssetsEOYAmt",
            ".//irs:TotalAssetsEOYAmt",
            ".//irs:TotalAssetsEndOfYear",
        ]
        for path in paths:
            assets = self._get_decimal(root, path, ns)
            if assets != Decimal("0"):
                return assets
        return Decimal("0")

    def _get_employee_count(self, root: etree._Element, ns: dict[str, str]) -> int:
        """Extract number of employees."""
        paths = [
            ".//irs:IRS990/irs:TotalEmployeeCnt",
            ".//irs:TotalEmployeeCnt",
            ".//irs:TotalNbrEmployees",
        ]
        for path in paths:
            count = self._get_int(root, path, ns)
            if count > 0:
                return count
        return 0

    def _get_prev_year_revenue(self, root: etree._Element, ns: dict[str, str]) -> Decimal | None:
        """Extract previous year revenue."""
        paths = [
            ".//irs:IRS990/irs:PYTotalRevenueAmt",
            ".//irs:PYTotalRevenueAmt",
            ".//irs:TotalRevenuePriorYear",
        ]
        for path in paths:
            revenue = self._get_decimal(root, path, ns)
            if revenue != Decimal("0"):
                return revenue
        return None

    def _get_prev_year_expenses(self, root: etree._Element, ns: dict[str, str]) -> Decimal | None:
        """Extract previous year expenses."""
        paths = [
            ".//irs:IRS990/irs:PYTotalExpensesAmt",
            ".//irs:PYTotalExpensesAmt",
            ".//irs:TotalExpensesPriorYear",
        ]
        for path in paths:
            expenses = self._get_decimal(root, path, ns)
            if expenses != Decimal("0"):
                return expenses
        return None

    def _get_prev_year_assets(self, root: etree._Element, ns: dict[str, str]) -> Decimal | None:
        """Extract beginning of year assets (effectively prior year end)."""
        paths = [
            ".//irs:IRS990/irs:TotalAssetsBOYAmt",
            ".//irs:TotalAssetsBOYAmt",
            ".//irs:TotalAssetsBeginOfYear",
        ]
        for path in paths:
            assets = self._get_decimal(root, path, ns)
            if assets != Decimal("0"):
                return assets
        return None

    def _get_prev_year_employee_count(
        self, _root: etree._Element, _ns: dict[str, str]
    ) -> int | None:
        """
        Try to extract previous year employee count.
        Note: This may not always be available in the filing.
        """
        # Form 990 typically doesn't have prior year employee count
        # We track this separately using data from previously processed filings
        return None

    def _get_key_personnel(self, root: etree._Element, ns: dict[str, str]) -> list[PersonnelInfo]:
        """Extract key personnel (officers, directors, key employees)."""
        personnel = []

        # Try to find Form990PartVIISectionAGrp elements
        paths = [
            ".//irs:IRS990/irs:Form990PartVIISectionAGrp",
            ".//irs:Form990PartVIISectionAGrp",
            ".//irs:OfficerDirectorTrusteeKeyEmpl",
        ]

        for path in paths:
            elements = root.xpath(path, namespaces=ns)
            for elem in elements:
                name = self._get_text(elem, ".//irs:PersonNm", ns)
                if not name:
                    name = self._get_text(elem, ".//irs:BusinessNameLine1Txt", ns)
                if not name:
                    continue

                title = self._get_text(elem, ".//irs:TitleTxt", ns) or "Unknown"

                compensation = self._get_decimal(elem, ".//irs:ReportableCompFromOrgAmt", ns)
                if compensation == Decimal("0"):
                    compensation = self._get_decimal(elem, ".//irs:CompensationAmt", ns)

                hours = None
                hours_text = self._get_text(elem, ".//irs:AverageHoursPerWeekRt", ns)
                if hours_text:
                    with contextlib.suppress(ValueError):
                        hours = float(hours_text)

                personnel.append(
                    PersonnelInfo(
                        full_name=name,
                        title=title,
                        compensation=compensation if compensation != Decimal("0") else None,
                        hours_per_week=hours,
                    )
                )

        return personnel[:50]  # Limit to top 50

    def _get_expense_categories(
        self, root: etree._Element, ns: dict[str, str]
    ) -> list[ExpenseInfo]:
        """
        Extract expense categories from Part IX (Statement of Functional Expenses).
        """
        categories = []

        # Define common expense categories and their XPath locations
        expense_mappings = [
            ("Grants & Similar Amounts", ".//irs:IRS990/irs:GrantsAndSimilarAmtsCYAmt"),
            ("Benefits to Members", ".//irs:IRS990/irs:BenefitsPaidToMembersCYAmt"),
            (
                "Compensation of Officers",
                ".//irs:IRS990/irs:CompCurrentOfcrDirectorsGrp/irs:TotalAmt",
            ),
            ("Other Salaries & Wages", ".//irs:IRS990/irs:OtherSalariesAndWagesGrp/irs:TotalAmt"),
            (
                "Pension Plan Contributions",
                ".//irs:IRS990/irs:PensionPlanContributionsGrp/irs:TotalAmt",
            ),
            ("Other Employee Benefits", ".//irs:IRS990/irs:OtherEmployeeBenefitsGrp/irs:TotalAmt"),
            ("Payroll Taxes", ".//irs:IRS990/irs:PayrollTaxesGrp/irs:TotalAmt"),
            ("Management & General", ".//irs:IRS990/irs:FeesForServicesManagementGrp/irs:TotalAmt"),
            ("Legal Fees", ".//irs:IRS990/irs:FeesForServicesLegalGrp/irs:TotalAmt"),
            ("Accounting Fees", ".//irs:IRS990/irs:FeesForServicesAccountingGrp/irs:TotalAmt"),
            ("Advertising & Promotion", ".//irs:IRS990/irs:AdvertisingGrp/irs:TotalAmt"),
            ("Office Expenses", ".//irs:IRS990/irs:OfficeExpensesGrp/irs:TotalAmt"),
            ("Information Technology", ".//irs:IRS990/irs:InformationTechnologyGrp/irs:TotalAmt"),
            ("Occupancy", ".//irs:IRS990/irs:OccupancyGrp/irs:TotalAmt"),
            ("Travel", ".//irs:IRS990/irs:TravelGrp/irs:TotalAmt"),
            ("Conferences & Meetings", ".//irs:IRS990/irs:ConferencesMeetingsGrp/irs:TotalAmt"),
            ("Interest", ".//irs:IRS990/irs:InterestGrp/irs:TotalAmt"),
            ("Depreciation", ".//irs:IRS990/irs:DepreciationDepletionGrp/irs:TotalAmt"),
            ("Insurance", ".//irs:IRS990/irs:InsuranceGrp/irs:TotalAmt"),
            ("Other Expenses", ".//irs:IRS990/irs:OtherExpensesGrp/irs:TotalAmt"),
        ]

        for category_name, xpath in expense_mappings:
            amount = self._get_decimal(root, xpath, ns)
            if amount > Decimal("0"):
                categories.append(ExpenseInfo(category_name=category_name, amount=amount))

        return categories
