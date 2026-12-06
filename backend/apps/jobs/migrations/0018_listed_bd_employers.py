"""The Bangladeshi employers Pulok listed (IT, e-commerce, fintech, banks, insurance, groups, telecom, MNC) — all on
auto-import. Existing rows are matched by exact name / alias and updated, never duplicated.

Career sources marked here were checked on 6 Dec 2026:
  Therap → Trakstar Hire board · Ollyo (JoomShaper's parent) → Factorial board · ShopUp → SmartRecruiters ·
  Pathao → careers.pathao.com · Unilever / Citi → their Bangladesh job lists · Grameenphone → Telenor careers ·
  bKash and BJIT ask for CVs by e-mail (career@bkash.com, career@bjitgroup.com).
Everyone else starts from the official website and Sonarhorin finds the careers page / job board on the first import.
Websites are only filled in where they are certain; the hourly Wikidata lookup fills the rest.
"""
from django.db import migrations
from django.utils.text import slugify

# name, aliases, industry, website, careers_url, ats, ats_slug, apply_email
ROWS = [
    # ---- IT / software
    ("BJIT", ("BJIT Group", "BJIT Limited"), "IT · Software", "https://bjitgroup.com", "https://bjitgroup.com/career", "", "", "career@bjitgroup.com"),
    ("Brain Station 23", (), "IT · Software", "https://brainstation-23.com", "", "", "", ""),
    ("BRAC IT Services", ("BRAC IT", "BRAC IT Services Limited"), "IT · Software", "https://bracits.com", "", "", "", ""),
    ("DataSoft Systems Bangladesh", ("DataSoft Systems", "DataSoft"), "IT · Software", "", "", "", "", ""),
    ("SELISE Digital Platforms", ("SELISE",), "IT · Software", "", "", "", "", ""),
    ("Cefalo Bangladesh", ("Cefalo",), "IT · Software", "", "", "", "", ""),
    ("Enosis Solutions", (), "IT · Software", "", "", "", "", ""),
    ("Therap BD", ("Therap (BD) Ltd.",), "IT · Software", "https://www.therapbd.com", "https://therap.hire.trakstar.com/", "careerpage", "", ""),
    ("Vivasoft", ("Vivasoft Limited",), "IT · Software", "https://vivasoftltd.com", "", "", "", ""),
    ("Kaz Software", (), "IT · Software", "", "", "", "", ""),
    ("Synesis IT", (), "IT · Software", "", "", "", "", ""),
    ("Southtech Group", ("Southtech",), "IT · Software", "", "", "", "", ""),
    ("LeadSoft Bangladesh", ("LeadSoft",), "IT · Software", "", "", "", "", ""),
    ("Kona Software Lab", ("KONA Software Lab",), "IT · Software", "", "", "", "", ""),
    ("Tiger IT Bangladesh", ("Tiger IT",), "IT · Software", "", "", "", "", ""),
    ("REVE Systems", (), "IT · Software", "", "", "", "", ""),
    ("Dream71 Bangladesh", ("Dream71",), "IT · Software", "https://dream71.com", "", "", "", ""),
    ("Riseup Labs", (), "IT · Software", "", "", "", "", ""),
    ("Nascenia", (), "IT · Software", "", "", "", "", ""),
    ("Ollyo", (), "IT · Software products", "https://ollyo.com", "https://ollyo.factorialhr.com/", "careerpage", "", ""),
    ("weDevs", (), "IT · Software products", "", "", "", "", ""),
    # JoomShaper hires through its parent Ollyo's board — no second import of the same jobs
    ("JoomShaper", (), "IT · Software products (Ollyo)", "https://www.joomshaper.com", "https://ollyo.factorialhr.com/", "careerpage", "", "", False),
    ("XpeedStudio", (), "IT · Software products", "https://xpeedstudio.com", "", "", "", ""),
    ("Bdtask", (), "IT · Software", "", "", "", "", ""),
    ("Pridesys IT", ("Pridesys IT Ltd",), "IT · ERP", "", "", "", "", ""),
    ("Divine IT", (), "IT · ERP", "", "", "", "", ""),
    ("Astha IT", (), "IT · Software", "", "", "", "", ""),
    ("Smart Software Ltd.", ("Smart Software",), "IT · Software", "", "", "", "", ""),
    ("Genex Infosys", (), "IT · BPO & software", "", "", "", "", ""),
    ("SSL Wireless", (), "IT · Fintech", "https://www.sslwireless.com", "", "", "", ""),
    ("Dynamic Solution Innovators (DSi)", ("Dynamic Solution Innovators", "DSi"), "IT · Software", "", "", "", "", ""),
    ("Workspace Infotech", (), "IT · Software", "", "", "", "", ""),
    ("Magnito Digital", (), "Digital marketing", "", "", "", "", ""),
    ("Appnap", (), "IT · Software products", "", "", "", "", ""),
    ("AppifyLab", (), "IT · Software products", "", "", "", "", ""),
    ("Technext", (), "IT · Software", "", "", "", "", ""),
    ("ReliSource", (), "IT · Software", "", "", "", "", ""),
    ("ULKASEMI", ("Ulkasemi",), "Semiconductor design", "", "", "", "", ""),
    ("Samsung R&D Institute Bangladesh", (), "MNC · R&D", "", "", "", "", ""),
    ("Orbitax Bangladesh", (), "IT · Tax software", "", "", "", "", ""),
    ("Field Nation Bangladesh", ("Field Nation",), "IT · Software", "", "", "", "", ""),
    ("Optimizely Bangladesh", ("Optimizely",), "IT · Software", "", "", "", "", ""),
    ("SEBPO", (), "Digital services", "", "", "", "", ""),
    ("TiCON System", ("TiCON Systems",), "IT · Software", "", "", "", "", ""),
    ("Crystal Technology Bangladesh", (), "IT · Software", "", "", "", "", ""),
    ("Brotecs Technologies", (), "IT · Software", "", "", "", "", ""),
    ("Augmedix", ("Augmedix Bangladesh",), "Health tech", "https://augmedix.com", "", "", "", ""),
    ("GraphicPeople", (), "Design & digital", "", "", "", "", ""),
    ("Monstarlab Bangladesh", ("Monstar Lab Bangladesh",), "IT · Software", "", "", "", "", ""),
    ("iBOS Limited", ("iBOS",), "IT · ERP", "", "", "", "", ""),
    # ---- e-commerce, logistics, platforms
    ("Pathao", (), "Tech · Ride & delivery", "https://pathao.com", "https://careers.pathao.com/", "careerpage", "", ""),
    ("ShopUp", (), "Tech · B2B commerce", "https://shopup.org", "https://careers.smartrecruiters.com/ShopUp", "smartrecruiters", "ShopUp", ""),
    ("Chaldal", (), "E-commerce", "", "", "", "", ""),
    ("Daraz Bangladesh", ("Daraz",), "E-commerce", "", "", "", "", ""),
    ("Pickaboo", (), "E-commerce", "https://www.pickaboo.com", "", "", "", ""),
    ("Othoba", (), "E-commerce", "https://www.othoba.com", "", "", "", ""),
    ("GoZayaan", (), "Travel tech", "https://gozayaan.com", "", "", "", ""),
    ("ShareTrip", (), "Travel tech", "https://sharetrip.net", "", "", "", ""),
    ("Truck Lagbe", (), "Logistics tech", "https://trucklagbe.com", "", "", "", ""),
    ("RedX", (), "Logistics", "", "", "", "", ""),
    ("Paperfly", (), "Logistics", "", "", "", "", ""),
    ("eCourier", (), "Logistics", "https://ecourier.com.bd", "", "", "", ""),
    ("foodpanda Bangladesh", ("Foodpanda Bangladesh",), "Food delivery", "", "", "", "", ""),
    ("Sheba.xyz", (), "Services platform", "", "", "", "", ""),
    ("iFarmer", (), "Agritech", "", "", "", "", ""),
    ("Arogga", (), "Health e-commerce", "https://www.arogga.com", "", "", "", ""),
    ("Shohoz", (), "Tech · Tickets & rides", "", "", "", "", ""),
    ("10 Minute School", (), "Edtech", "", "", "", "", ""),
    ("Shikho", (), "Edtech", "", "", "", "", ""),
    # ---- fintech, banks, NBFI, insurance
    ("bKash Limited", ("bKash",), "Fintech · MFS", "https://www.bkash.com", "https://www.bkash.com/en/career", "", "", "career@bkash.com"),
    ("Nagad", (), "Fintech · MFS", "", "", "", "", ""),
    ("Upay", (), "Fintech · MFS", "", "", "", "", ""),
    ("Dutch-Bangla Bank (DBBL)", ("Dutch-Bangla Bank",), "Banking", "", "", "", "", ""),
    ("BRAC Bank PLC", ("BRAC Bank",), "Banking", "", "", "", "", ""),
    ("The City Bank PLC", ("City Bank",), "Banking", "", "", "", "", ""),
    ("Eastern Bank PLC (EBL)", ("Eastern Bank", "EBL"), "Banking", "", "", "", "", ""),
    ("Bank Asia", (), "Banking", "", "", "", "", ""),
    ("Prime Bank PLC", ("Prime Bank",), "Banking", "", "", "", "", ""),
    ("Mutual Trust Bank", (), "Banking", "", "", "", "", ""),
    ("IDLC Finance PLC", ("IDLC Finance",), "NBFI", "", "", "", "", ""),
    ("IPDC Finance", (), "NBFI", "", "", "", "", ""),
    ("LankaBangla Finance", (), "NBFI", "", "", "", "", ""),
    ("IFIC Bank", ("IFIC Bank PLC",), "Banking", "https://www.ificbank.com.bd", "", "", "", ""),
    ("United Commercial Bank (UCB)", ("United Commercial Bank",), "Banking", "", "", "", "", ""),
    ("Dhaka Bank", (), "Banking", "", "", "", "", ""),
    ("Standard Chartered Bangladesh", (), "MNC · Banking", "", "", "", "", ""),
    ("Islami Bank Bangladesh", (), "Banking", "", "", "", "", ""),
    ("Citibank N.A. Bangladesh", ("Citi Bangladesh",), "MNC · Banking", "", "https://jobs.citi.com/location/bangladesh-jobs/287/1210997/2", "careerpage", "", ""),
    ("Guardian Life Insurance", (), "Insurance", "https://www.guardianlife.com.bd", "", "", "", ""),
    ("Green Delta Insurance", (), "Insurance", "https://www.green-delta.com", "", "", "", ""),
    # ---- groups & industry
    ("Anwar Group of Industries", ("Anwar Group",), "Conglomerate", "", "", "", "", ""),
    ("PRAN-RFL Group", (), "Conglomerate", "", "", "", "", ""),
    ("Akij Group", (), "Conglomerate", "", "", "", "", ""),
    ("Bashundhara Group", (), "Conglomerate", "", "", "", "", ""),
    ("Square Group", (), "Conglomerate", "", "", "", "", ""),
    ("ACI Limited", (), "Conglomerate", "", "", "", "", ""),
    ("Meghna Group (MGI)", ("Meghna Group of Industries",), "Conglomerate", "", "", "", "", ""),
    ("Abul Khair Group", (), "Conglomerate", "", "", "", "", ""),
    ("City Group", (), "Conglomerate", "", "", "", "", ""),
    ("T.K. Group", (), "Conglomerate", "", "", "", "", ""),
    ("Transcom Group", (), "Conglomerate", "", "", "", "", ""),
    ("Beximco Group", (), "Conglomerate", "", "", "", "", ""),
    ("Walton Group", (), "Electronics", "", "", "", "", ""),
    ("DBL Group", (), "Garments", "", "", "", "", ""),
    ("Rahimafrooz Group", ("Rahimafrooz",), "Conglomerate", "", "", "", "", ""),
    ("United Group", (), "Conglomerate", "", "", "", "", ""),
    ("Orion Group", (), "Conglomerate", "", "", "", "", ""),
    ("Partex Star Group", (), "Conglomerate", "", "", "", "", ""),
    ("Rangs Group", (), "Conglomerate", "", "", "", "", ""),
    ("Nitol-Niloy Group", (), "Conglomerate", "", "", "", "", ""),
    ("PHP Family", (), "Conglomerate", "", "", "", "", ""),
    ("KDS Group", (), "Garments", "", "", "", "", ""),
    ("GPH Group", (), "Steel", "", "", "", "", ""),
    ("BSRM Group", (), "Steel", "", "", "", "", ""),
    ("S. Alam Group", ("S Alam Group",), "Conglomerate", "", "", "", "", ""),
    ("MGH Group", (), "Logistics & conglomerate", "", "", "", "", ""),
    ("Ha-Meem Group", (), "Garments", "", "", "", "", ""),
    ("Epyllion Group", (), "Garments", "", "", "", "", ""),
    ("Envoy Group", (), "Garments", "", "", "", "", ""),
    ("Energypac Group", ("Energypac",), "Power engineering", "", "", "", "", ""),
    ("Summit Group", (), "Power & infrastructure", "", "", "", "", ""),
    ("Abdul Monem Group", ("Abdul Monem Limited",), "Conglomerate", "", "", "", "", ""),
    ("Golden Harvest Group", (), "Conglomerate", "", "", "", "", ""),
    # ---- telecom & MNC
    ("Grameenphone", (), "MNC · Telecom", "", "https://www.telenor.com/career/open-positions/", "careerpage", "", ""),
    ("Robi Axiata Limited", ("Robi Axiata",), "MNC · Telecom", "", "", "", "", ""),
    ("Banglalink Digital", ("Banglalink",), "MNC · Telecom", "", "", "", "", ""),
    ("Teletalk", (), "Telecom", "", "", "", "", ""),
    ("Huawei Bangladesh", (), "MNC · Technology", "", "", "", "", ""),
    ("Ericsson Bangladesh", (), "MNC · Telecom tech", "", "", "", "", ""),
    ("Nokia Bangladesh", (), "MNC · Telecom tech", "", "", "", "", ""),
    ("Unilever Bangladesh", (), "MNC · FMCG", "",
     "https://careers.unilever.com/en/location/dhaka-division-bangladesh-jobs/34155/1210997-1337179/3", "careerpage", "", ""),
    ("Nestlé Bangladesh", (), "MNC · FMCG", "", "", "", "", ""),
    ("BAT Bangladesh", (), "MNC · FMCG", "", "", "", "", ""),
    ("Marico Bangladesh", (), "MNC · FMCG", "", "", "", "", ""),
    ("Berger Paints Bangladesh", (), "MNC · Paints", "", "", "", "", ""),
    ("LafargeHolcim Bangladesh PLC.", ("LafargeHolcim Bangladesh",), "MNC · Cement", "https://www.lafargeholcim.com.bd", "", "", "", ""),
]


def add(apps, schema_editor):
    Company = apps.get_model("jobs", "Company")
    for row in ROWS:
        name, aliases, industry, website, careers, ats, slug, email = row[:8]
        auto = row[8] if len(row) > 8 else True
        c = None
        for n in (name, *aliases):
            c = Company.objects.filter(name__iexact=n).first()
            if c:
                break
        if c is None:
            base = slugify(name)[:150] or "company"
            s, i = base, 2
            while Company.objects.filter(slug=s).exists():
                s, i = f"{base}-{i}", i + 1
            c = Company(name=name, slug=s, city="Dhaka")
        c.industry = c.industry or industry
        if website and not c.website:
            c.website = website
        if careers:  # checked source wins over an older guess
            c.careers_url = careers
            c.ats, c.ats_slug = ats or "careerpage", slug
            c.import_error = ""
        elif c.ats == "custom":
            c.ats = "careerpage"  # let discovery look for the real board
        if c.careers_url and "linkedin.com" in c.careers_url:
            c.careers_url = ""  # never a LinkedIn page as a careers source
        if email and not c.apply_email:
            c.apply_email = email
        c.auto_import = auto
        c.bd_only = True
        c.save()


class Migration(migrations.Migration):
    dependencies = [("jobs", "0017_more_bd_ats_boards")]
    operations = [migrations.RunPython(add, migrations.RunPython.noop)]
