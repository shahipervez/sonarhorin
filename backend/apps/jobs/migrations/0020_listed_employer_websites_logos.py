"""Official websites for the listed Bangladeshi employers (needed to find their real logo and careers page), plus the
header-logo address of the priority companies, read from each company's own homepage on 6 Dec 2026.
Only websites we are sure of; the hourly Wikidata lookup fills the rest. Existing websites are not overwritten,
except where an older entry pointed somewhere else (SELISE moved to selisegroup.com).
"""
import os

from django.db import migrations

WEBSITES = {
    "BJIT": "https://bjitgroup.com", "Brain Station 23": "https://brainstation-23.com", "BRAC IT Services": "https://www.bracits.com",
    "DataSoft Systems Bangladesh": "https://datasoft-bd.com", "SELISE Digital Platforms": "https://selisegroup.com",
    "Cefalo Bangladesh": "https://www.cefalo.com", "Enosis Solutions": "https://www.enosisbd.com", "Therap BD": "https://www.therapbd.com",
    "Vivasoft": "https://vivasoftltd.com", "Kaz Software": "https://kaz.com.bd", "Synesis IT": "https://synesisit.com.bd",
    "Southtech Group": "https://www.southtechgroup.com", "Kona Software Lab": "https://konasl.com", "Tiger IT Bangladesh": "https://www.tigerit.com",
    "REVE Systems": "https://www.revesoft.com", "Dream71 Bangladesh": "https://dream71.com", "Riseup Labs": "https://riseuplabs.com",
    "Nascenia": "https://www.nascenia.com", "Ollyo": "https://ollyo.com", "weDevs": "https://wedevs.com", "JoomShaper": "https://www.joomshaper.com",
    "XpeedStudio": "https://xpeedstudio.com", "Bdtask": "https://www.bdtask.com", "Divine IT": "https://www.divineit.net",
    "Genex Infosys": "https://www.genexinfosys.com", "SSL Wireless": "https://www.sslwireless.com",
    "Dynamic Solution Innovators (DSi)": "https://www.dsinnovators.com", "Technext": "https://technext.it", "ReliSource": "https://www.relisource.com",
    "ULKASEMI": "https://www.ulkasemi.com", "Samsung R&D Institute Bangladesh": "https://research.samsung.com/srbd",
    "Orbitax Bangladesh": "https://www.orbitax.com", "Field Nation Bangladesh": "https://fieldnation.com",
    "Optimizely Bangladesh": "https://www.optimizely.com", "SEBPO": "https://www.sebpo.com", "Augmedix": "https://augmedix.com",
    "Monstarlab Bangladesh": "https://monstar-lab.com", "Pathao": "https://pathao.com", "ShopUp": "https://shopup.org",
    "Chaldal": "https://chaldal.com", "Daraz Bangladesh": "https://www.daraz.com.bd", "Pickaboo": "https://www.pickaboo.com",
    "Othoba": "https://www.othoba.com", "GoZayaan": "https://gozayaan.com", "ShareTrip": "https://sharetrip.net",
    "Truck Lagbe": "https://trucklagbe.com", "RedX": "https://redx.com.bd", "Paperfly": "https://paperfly.com.bd",
    "eCourier": "https://ecourier.com.bd", "foodpanda Bangladesh": "https://www.foodpanda.com.bd", "Sheba.xyz": "https://www.sheba.xyz",
    "iFarmer": "https://ifarmer.asia", "Arogga": "https://www.arogga.com", "Shohoz": "https://www.shohoz.com",
    "10 Minute School": "https://10minuteschool.com", "Shikho": "https://shikho.com", "bKash Limited": "https://www.bkash.com",
    "Nagad": "https://nagad.com.bd", "Upay": "https://www.upaybd.com", "Dutch-Bangla Bank (DBBL)": "https://www.dutchbanglabank.com",
    "BRAC Bank PLC": "https://www.bracbank.com", "The City Bank PLC": "https://www.thecitybank.com", "Eastern Bank PLC (EBL)": "https://www.ebl.com.bd",
    "Bank Asia": "https://www.bankasia-bd.com", "Prime Bank PLC": "https://www.primebank.com.bd", "Mutual Trust Bank": "https://www.mutualtrustbank.com",
    "IDLC Finance PLC": "https://idlc.com", "IPDC Finance": "https://www.ipdcbd.com", "LankaBangla Finance": "https://www.lankabangla.com",
    "IFIC Bank": "https://www.ificbank.com.bd", "United Commercial Bank (UCB)": "https://www.ucb.com.bd", "Dhaka Bank": "https://dhakabankltd.com",
    "Standard Chartered Bangladesh": "https://www.sc.com/bd", "Islami Bank Bangladesh": "https://www.islamibankbd.com",
    "Guardian Life Insurance": "https://www.guardianlife.com.bd", "Green Delta Insurance": "https://www.green-delta.com",
    "Anwar Group of Industries": "https://anwargroup.com", "PRAN-RFL Group": "https://www.pranrflgroup.com", "Akij Group": "https://www.akij.net",
    "Bashundhara Group": "https://www.bashundharagroup.com", "Square Group": "https://www.squaregroup.com", "ACI Limited": "https://www.aci-bd.com",
    "Meghna Group (MGI)": "https://www.mgi.org", "Abul Khair Group": "https://www.abulkhairgroup.com", "City Group": "https://www.citygroupbd.com",
    "Transcom Group": "https://www.transcombd.com", "Beximco Group": "https://www.beximco.com", "Walton Group": "https://waltonbd.com",
    "DBL Group": "https://www.dbl-group.com", "Rahimafrooz Group": "https://www.rahimafrooz.com", "Partex Star Group": "https://www.partexstargroup.com",
    "Rangs Group": "https://www.rangsgroup.com", "KDS Group": "https://www.kdsgroup.net", "GPH Group": "https://www.gphispat.com.bd",
    "BSRM Group": "https://www.bsrm.com", "MGH Group": "https://www.mghgroup.com", "Envoy Group": "https://www.envoy-group.com",
    "Energypac Group": "https://www.energypac.com", "Grameenphone": "https://www.grameenphone.com", "Robi Axiata Limited": "https://www.robi.com.bd",
    "Banglalink Digital": "https://www.banglalink.net", "Teletalk": "https://www.teletalk.com.bd", "Huawei Bangladesh": "https://www.huawei.com",
    "Ericsson Bangladesh": "https://www.ericsson.com", "Nokia Bangladesh": "https://www.nokia.com", "Unilever Bangladesh": "https://www.unilever.com.bd",
    "Nestlé Bangladesh": "https://www.nestle.com.bd", "BAT Bangladesh": "https://www.batbangladesh.com", "Marico Bangladesh": "https://marico.com/bangladesh",
    "Berger Paints Bangladesh": "https://www.bergerbd.com", "LafargeHolcim Bangladesh PLC.": "https://www.lafargeholcim.com.bd",
}
# the logo in each homepage header (company's own site)
LOGOS = {
    "BJIT": "https://bjitgroup.com/static/svg/common/bjit-logo2.svg",
    "Brain Station 23": "https://brainstation-23.com/wp-content/uploads/2026/10/image-1-1.webp",
    "BRAC IT Services": "https://www.bracits.com/wp-content/uploads/2025/05/logo-1-1.png",
    "Vivasoft": "https://vivasoftltd.com/wp-content/uploads/2026/08/vivasoftltd-logo.webp",
    "Enosis Solutions": "https://www.enosisbd.com/assets/images/enosis-logo.png",
    "DataSoft Systems Bangladesh": "https://datasoft-bd.com/website/img/logo/logo1.png",
    "Pathao": "https://pathao.com/logo.svg",
    "SELISE Digital Platforms": "https://selisegroup.com/wp-content/uploads/2025/04/site-icon-512x512-1.webp",  # header logo is white
}
FIX = {"SELISE Digital Platforms"}


def add(apps, schema_editor):
    Company = apps.get_model("jobs", "Company")
    for name, site in WEBSITES.items():
        c = Company.objects.filter(name=name).first()
        if not c:
            continue
        changed = []
        if not c.website or name in FIX or "linkedin.com" in c.website or "facebook.com" in c.website:
            c.website, changed = site, ["website"]
        if name in LOGOS and not c.logo_blob:
            c.logo_source = LOGOS[name]
            changed.append("logo_source")
        if changed:
            c.save(update_fields=changed)
    ollyo = Company.objects.filter(name="Ollyo").first()
    if ollyo and not ollyo.logo_blob:  # the SVG in ollyo.com's header, stored as it is
        path = os.path.join(os.path.dirname(__file__), "..", "data", "logos", "ollyo.svg")
        with open(path, "rb") as f:
            ollyo.logo_blob, ollyo.logo_mime, ollyo.logo_source = f.read(), "image/svg+xml", "https://ollyo.com/"
        ollyo.save(update_fields=["logo_blob", "logo_mime", "logo_source"])


class Migration(migrations.Migration):
    dependencies = [("jobs", "0019_job_apply_checked_at")]
    operations = [migrations.RunPython(add, migrations.RunPython.noop)]
