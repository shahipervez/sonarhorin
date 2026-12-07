from django.test import SimpleTestCase

from .ats import FOREIGN_RX, HOSTED_BOARD_RX, JUNK_TITLE_RX, _own_bd_careers
from .models import Company


class CareerPageRuleTests(SimpleTestCase):
    def test_junk_titles_are_not_jobs(self):
        for t in ["Culture", "FAQ", "Cookie Policy", "Why join Plan International?", "Contract types", "Explore Career Opportunities"]:
            self.assertTrue(JUNK_TITLE_RX.search(t), t)
        for t in ["Executive - Analytical Development", "Software Engineer", "Officer, Internal Audit"]:
            self.assertFalse(JUNK_TITLE_RX.search(t), t)

    def test_foreign_places(self):
        self.assertTrue(FOREIGN_RX.search("Account Executive - Bogota"))
        self.assertTrue(FOREIGN_RX.search("Driver (G-2), Hpa-An, Myanmar"))
        self.assertFalse(FOREIGN_RX.search("Salna Plant Executive - Analytical Development"))

    def test_own_bangladeshi_careers_page(self):
        own = Company(name="Eskayef", website="https://www.skfbd.com", careers_url="https://www.skfbd.com/career")
        self.assertTrue(_own_bd_careers(own))
        hosted = Company(name="DSi", website="https://dsinnovators.com", careers_url="https://app.hrythmic.com/recruit/openings/company/dsinnovators/")
        self.assertTrue(_own_bd_careers(hosted))
        global_org = Company(name="UNICEF Bangladesh", website="https://www.unicef.org/bangladesh", careers_url="https://jobs.unicef.org")
        self.assertFalse(_own_bd_careers(global_org))
        other_site = Company(name="Craftsmen", website="https://www.craftsmenltd.com", careers_url="https://career.teamtailor.com/jobs")
        self.assertFalse(_own_bd_careers(other_site))
        mnc = Company(name="Abbott Bangladesh", industry="MNC · Pharma", website="https://www.abbott.com", careers_url="https://www.abbott.com/careers")
        self.assertFalse(_own_bd_careers(mnc))

    def test_hosted_board_is_not_the_tools_own_site(self):
        self.assertFalse(HOSTED_BOARD_RX.search("https://career.teamtailor.com/jobs"))
        self.assertTrue(HOSTED_BOARD_RX.search("https://craftsmen.teamtailor.com/jobs"))
