"""100 real employers in Bangladesh (MNC, IT, NGO, retail/FMCG, banks) with auto-import on — and no more demo jobs.

Every company starts as ats="careerpage". On its first import, apps/jobs/ats.discover() visits the careers URL / website,
detects the public job board the company really uses (Workday, Greenhouse, Lever, SmartRecruiters, Ashby, Recruitee…)
and switches to it; otherwise it reads the schema.org JobPosting data on the careers page. Nothing is invented.
Existing companies with the same name are updated, not duplicated.
"""
from django.db import migrations

# (name, category, website, careers_url, existing-name aliases)
TOP = [
    # ---- MNC ----
    ("Unilever Bangladesh", "MNC · FMCG", "https://www.unilever.com.bd", "https://careers.unilever.com/bangladesh", ()),
    ("Nestlé Bangladesh", "MNC · FMCG", "https://www.nestle.com.bd", "https://www.nestle.com.bd/jobs", ("Nestle Bangladesh",)),
    ("BAT Bangladesh", "MNC · FMCG", "https://www.batbangladesh.com", "https://careers.bat.com", ("BAT", "British American Tobacco Bangladesh")),
    ("Grameenphone", "MNC · Telecom", "https://www.grameenphone.com", "https://www.grameenphone.com/about/career", ()),
    ("Robi Axiata Limited", "MNC · Telecom", "https://www.robi.com.bd", "https://www.robi.com.bd/en/career", ("Robi Axiata", "Robi Axiata PLC")),
    ("Banglalink Digital", "MNC · Telecom", "https://www.banglalink.net", "https://www.banglalink.net/en/about-us/career", ("Banglalink",)),
    ("Standard Chartered Bangladesh", "MNC · Banking", "https://www.sc.com/bd", "https://jobs.standardchartered.com", ("Standard Chartered",)),
    ("HSBC Bangladesh", "MNC · Banking", "https://www.hsbc.com.bd", "https://www.hsbc.com/careers", ("HSBC",)),
    ("Citi Bangladesh", "MNC · Banking", "https://www.citigroup.com", "https://jobs.citi.com", ("Citibank N.A. Bangladesh",)),
    ("Reckitt Bangladesh", "MNC · FMCG", "https://www.reckitt.com", "https://careers.reckitt.com", ("Reckitt",)),
    ("Marico Bangladesh", "MNC · FMCG", "https://marico.com/bangladesh", "https://marico.com/bangladesh/careers", ()),
    ("Bata Bangladesh", "MNC · Footwear retail", "https://www.batabd.com", "https://www.batabd.com", ("Bata Shoe Bangladesh",)),
    ("Berger Paints Bangladesh", "MNC · Paints", "https://www.bergerbd.com", "https://www.bergerbd.com/career", ()),
    ("Huawei Bangladesh", "MNC · Technology", "https://www.huawei.com/bd", "https://career.huawei.com", ("Huawei Technologies Bangladesh",)),
    ("Samsung R&D Institute Bangladesh", "MNC · Technology", "https://research.samsung.com/srbd", "https://research.samsung.com/careers", ("Samsung R&D Bangladesh",)),
    ("Ericsson Bangladesh", "MNC · Telecom tech", "https://www.ericsson.com", "https://www.ericsson.com/en/careers", ()),
    ("Nokia Bangladesh", "MNC · Telecom tech", "https://www.nokia.com", "https://www.nokia.com/about-us/careers/", ()),
    ("Siemens Bangladesh", "MNC · Engineering", "https://www.siemens.com/bd", "https://jobs.siemens.com", ()),
    ("Singer Bangladesh", "MNC · Electronics retail", "https://www.singerbd.com", "https://www.singerbd.com", ()),
    ("Syngenta Bangladesh", "MNC · Agriculture", "https://www.syngenta.com.bd", "https://www.syngenta.com/careers", ()),
    # ---- IT / tech / fintech ----
    ("Brain Station 23", "IT · Software", "https://brainstation-23.com", "https://brainstation-23.com/career/", ()),
    ("Enosis Solutions", "IT · Software", "https://www.enosisbd.com", "https://www.enosisbd.com/careers/", ()),
    ("Kaz Software", "IT · Software", "https://kaz.com.bd", "https://kaz.com.bd/careers", ()),
    ("Therap BD", "IT · Software", "https://www.therapbd.com", "https://www.therapbd.com/career", ("Therap (BD) Ltd.",)),
    ("SELISE Digital Platforms", "IT · Software", "https://selisegroup.com", "https://selisegroup.com/careers", ("SELISE",)),
    ("Cefalo Bangladesh", "IT · Software", "https://www.cefalo.com", "https://www.cefalo.com/en/careers", ("Cefalo",)),
    ("BJIT", "IT · Software", "https://bjitgroup.com", "https://bjitgroup.com/career", ("BJIT Limited",)),
    ("Tiger IT Bangladesh", "IT · Software", "https://www.tigerit.com", "https://www.tigerit.com/careers", ("Tiger IT",)),
    ("DataSoft Systems Bangladesh", "IT · Software", "https://datasoft-bd.com", "https://datasoft-bd.com/career", ("DataSoft",)),
    ("Optimizely Bangladesh", "IT · Software", "https://www.optimizely.com", "https://careers.optimizely.com", ("Optimizely",)),
    ("Dynamic Solution Innovators (DSi)", "IT · Software", "https://www.dsinnovators.com", "https://www.dsinnovators.com/career", ("DSi",)),
    ("Vivasoft", "IT · Software", "https://vivasoftltd.com", "https://vivasoftltd.com/career/", ("Vivasoft Limited",)),
    ("Craftsmen", "IT · Software", "https://www.craftsmenltd.com", "https://www.craftsmenltd.com/careers", ("Craftsmen Ltd",)),
    ("Synesis IT", "IT · Software", "https://synesisit.com.bd", "https://synesisit.com.bd/career", ()),
    ("Southtech Group", "IT · Software", "https://www.southtechgroup.com", "https://www.southtechgroup.com/career", ()),
    ("LEADS Corporation", "IT · Software", "https://www.leads-bd.com", "https://www.leads-bd.com/career", ()),
    ("bKash Limited", "Fintech", "https://www.bkash.com", "https://www.bkash.com/careers", ("bKash",)),
    ("Nagad", "Fintech", "https://nagad.com.bd", "https://nagad.com.bd/career", ()),
    ("Pathao", "Tech · Mobility", "https://pathao.com", "https://pathao.com/careers/", ()),
    ("Shohoz", "Tech · Travel", "https://www.shohoz.com", "https://www.shohoz.com/career", ()),
    ("ShopUp", "Tech · B2B commerce", "https://shopup.org", "https://shopup.org/careers", ()),
    ("Chaldal", "Tech · E-commerce", "https://chaldal.com", "https://chaldal.tech/careers", ()),
    ("Daraz Bangladesh", "Tech · E-commerce", "https://www.daraz.com.bd", "https://careers.daraz.com", ()),
    ("10 Minute School", "Tech · EdTech", "https://10minuteschool.com", "https://10minuteschool.com/career", ()),
    ("Sheba.xyz", "Tech · Services", "https://www.sheba.xyz", "https://www.sheba.xyz/careers", ()),
    # ---- NGO / development ----
    ("BRAC", "NGO / Development", "https://www.brac.net", "https://www.brac.net/jobs", ()),
    ("ASA", "NGO / Microfinance", "https://www.asa.org.bd", "https://www.asa.org.bd", ()),
    ("Grameen Bank", "NGO / Microfinance", "https://grameenbank.org", "https://grameenbank.org", ()),
    ("icddr,b", "NGO / Health research", "https://www.icddrb.org", "https://www.icddrb.org/careers", ()),
    ("Save the Children Bangladesh", "NGO / Development", "https://bangladesh.savethechildren.net", "https://bangladesh.savethechildren.net/careers", ()),
    ("CARE Bangladesh", "NGO / Development", "https://www.carebangladesh.org", "https://www.carebangladesh.org/jobs.php", ()),
    ("World Vision Bangladesh", "NGO / Development", "https://www.wvi.org/bangladesh", "https://careers.wvi.org", ()),
    ("Plan International Bangladesh", "NGO / Development", "https://plan-international.org/bangladesh", "https://plan-international.org/careers", ()),
    ("UNDP Bangladesh", "UN / Development", "https://www.undp.org/bangladesh", "https://jobs.undp.org", ()),
    ("UNICEF Bangladesh", "UN / Development", "https://www.unicef.org/bangladesh", "https://jobs.unicef.org", ()),
    ("WFP Bangladesh", "UN / Humanitarian", "https://www.wfp.org/countries/bangladesh", "https://www.wfp.org/careers", ()),
    ("UNHCR Bangladesh", "UN / Humanitarian", "https://www.unhcr.org/countries/bangladesh", "https://www.unhcr.org/careers", ()),
    ("Oxfam in Bangladesh", "NGO / Development", "https://bangladesh.oxfam.org", "https://bangladesh.oxfam.org/jobs", ()),
    ("ActionAid Bangladesh", "NGO / Development", "https://www.actionaidbd.org", "https://www.actionaidbd.org/career", ()),
    ("Practical Action Bangladesh", "NGO / Development", "https://practicalaction.org", "https://practicalaction.org/jobs/", ()),
    ("WaterAid Bangladesh", "NGO / Development", "https://www.wateraid.org/bd", "https://www.wateraid.org/jobs", ()),
    ("Friendship", "NGO / Development", "https://friendship.ngo", "https://friendship.ngo/career/", ()),
    ("Dhaka Ahsania Mission", "NGO / Development", "https://www.ahsaniamission.org.bd", "https://www.ahsaniamission.org.bd", ()),
    ("JAAGO Foundation", "NGO / Education", "https://jaago.com.bd", "https://jaago.com.bd/career", ()),
    ("International Rescue Committee (IRC)", "NGO / Humanitarian", "https://www.rescue.org", "https://careers.rescue.org", ()),
    # ---- retail / FMCG / local conglomerates ----
    ("Shwapno", "Retail", "https://www.shwapno.com", "https://www.shwapno.com/career", ()),
    ("Agora", "Retail", "https://www.agorasuperstores.com", "https://www.agorasuperstores.com", ("Agora Superstores",)),
    ("Meena Bazar", "Retail", "https://meenabazaronline.com", "https://meenabazaronline.com", ()),
    ("Unimart", "Retail", "https://unimart.online", "https://unimart.online", ()),
    ("PRAN-RFL Group", "FMCG / Conglomerate", "https://www.pranrfl.com", "https://career.pranrfl.com", ()),
    ("Square Pharmaceuticals", "Pharma / Conglomerate", "https://www.squarepharma.com.bd", "https://www.squarepharma.com.bd/career.php", ("Square Group",)),
    ("ACI Limited", "FMCG / Conglomerate", "https://www.aci-bd.com", "https://www.aci-bd.com/career", ()),
    ("BRAC-Aarong", "Retail · Fashion", "https://www.aarong.com", "https://www.aarong.com", ("Aarong",)),
    ("Apex Footwear", "Retail · Footwear", "https://www.apexfootwearltd.com", "https://www.apexfootwearltd.com/career", ()),
    ("Yellow", "Retail · Fashion", "https://www.yellowclothing.net", "https://www.yellowclothing.net", ()),
    ("Le Reve", "Retail · Fashion", "https://lerevecraze.com", "https://lerevecraze.com", ()),
    ("Walton Hi-Tech Industries", "Electronics", "https://waltonbd.com", "https://waltonbd.com/career", ("Walton",)),
    ("Transcom Group", "Conglomerate", "https://www.transcombd.com", "https://www.transcombd.com/career", ()),
    ("Star Tech", "Retail · Electronics", "https://www.startech.com.bd", "https://www.startech.com.bd/career", ()),
    ("Ryans Computers", "Retail · Electronics", "https://www.ryans.com", "https://www.ryans.com/career", ()),
    ("Akij Group", "Conglomerate", "https://www.akij.net", "https://www.akij.net/career", ()),
    ("City Group", "FMCG / Conglomerate", "https://www.citygroupbd.com", "https://www.citygroupbd.com/career", ()),
    ("Meghna Group (MGI)", "FMCG / Conglomerate", "https://www.mgi.org", "https://www.mgi.org/career", ("Meghna Group",)),
    ("Rokomari", "E-commerce", "https://www.rokomari.com", "https://www.rokomari.com/career", ()),
    ("Bengal Meat Processing Industries Ltd.", "Food retail", "https://bengalmeat.com", "https://bengalmeat.com", ("Bengal Meat",)),
    # ---- banks / finance ----
    ("BRAC Bank PLC", "Bank", "https://www.bracbank.com", "https://www.bracbank.com/en/career", ("BRAC Bank",)),
    ("Dutch-Bangla Bank (DBBL)", "Bank", "https://www.dutchbanglabank.com", "https://www.dutchbanglabank.com/career/career.html", ("Dutch-Bangla Bank",)),
    ("Eastern Bank PLC (EBL)", "Bank", "https://www.ebl.com.bd", "https://www.ebl.com.bd/career", ("Eastern Bank",)),
    ("The City Bank PLC", "Bank", "https://www.thecitybank.com", "https://www.thecitybank.com/career", ("City Bank",)),
    ("Prime Bank PLC", "Bank", "https://www.primebank.com.bd", "https://www.primebank.com.bd/career", ("Prime Bank",)),
    ("Mutual Trust Bank", "Bank", "https://www.mutualtrustbank.com", "https://www.mutualtrustbank.com/career", ()),
    ("Bank Asia", "Bank", "https://www.bankasia-bd.com", "https://www.bankasia-bd.com/career", ()),
    ("Dhaka Bank", "Bank", "https://dhakabankltd.com", "https://dhakabankltd.com/career", ()),
    ("Pubali Bank", "Bank", "https://www.pubalibangla.com", "https://www.pubalibangla.com/career", ()),
    ("Islami Bank Bangladesh", "Bank", "https://www.islamibankbd.com", "https://www.islamibankbd.com/career.php", ()),
    ("Trust Bank", "Bank", "https://www.tblbd.com", "https://www.tblbd.com/career", ()),
    ("United Commercial Bank (UCB)", "Bank", "https://www.ucb.com.bd", "https://www.ucb.com.bd/career", ("UCB",)),
    ("IDLC Finance PLC", "Finance", "https://idlc.com", "https://idlc.com/career", ("IDLC Finance",)),
    ("LankaBangla Finance", "Finance", "https://www.lankabangla.com", "https://www.lankabangla.com/career", ()),
    ("IPDC Finance", "Finance", "https://www.ipdcbd.com", "https://www.ipdcbd.com/career", ()),
]


def run(apps, schema_editor):
    Company = apps.get_model("jobs", "Company")
    Job = apps.get_model("jobs", "Job")
    # 1) no demo jobs — remove the sample companies and their jobs
    Company.objects.filter(name__endswith="(demo)").delete()
    # 2) old LinkedIn-scraped rows from the fixture are stale copies, not live postings → close them
    Job.objects.filter(source="import", source_url__icontains="linkedin.com").update(is_active=False)
    # 3) the 100 employers
    for name, industry, website, careers, aliases in TOP:
        c = None
        for n in (name, *aliases):
            c = Company.objects.filter(name__iexact=n).first()
            if c:
                break
        if c is None:
            c = Company(name=name)
            from django.utils.text import slugify
            c.slug = slugify(name)[:150] or name.lower()[:150]
            while Company.objects.filter(slug=c.slug).exists():
                c.slug = c.slug[:140] + "-1"
        c.website = c.website or website
        c.careers_url = careers
        c.industry = c.industry or industry
        if c.ats in ("custom", "none", "other", "bdjobs", ""):  # don't override a board an admin already set
            c.ats, c.ats_slug = "careerpage", ""
        c.auto_import, c.bd_only = True, True
        c.save()


class Migration(migrations.Migration):
    dependencies = [("jobs", "0006_more_job_sources")]
    operations = [migrations.RunPython(run, migrations.RunPython.noop)]
