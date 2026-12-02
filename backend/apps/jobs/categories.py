"""Job categories shared by the API filter (?cat=) and each job's `category` label.
Real imported jobs rarely list majors, so title / company-industry keywords do most of the work."""

# id, English, Bangla, majors, keywords (checked against title, then company industry)
CATEGORY_LIST = [
    ("govt", "Govt Jobs", "সরকারি চাকরি", (),
     ("government", "govt", "ministry", "directorate", "bcs", "public service commission", "bpsc", "upazila", "zilla",
      "bangladesh bank", "sonali bank", "janata bank", "agrani bank", "rupali bank", "krishi bank", "teletalk", "railway",
      "bangladesh army", "bangladesh navy", "bangladesh air force", "police", "city corporation", "power development board",
      "titas gas", "biman bangladesh", "bangladesh post", "সরকারি")),
    ("driver", "Driver", "ড্রাইভার", (), ("driver", "chauffeur")),
    ("chef", "Chef & Kitchen", "শেফ ও কিচেন", (), ("chef", "cook", "kitchen", "bakery", "barista", "baker")),
    ("delivery", "Delivery", "ডেলিভারি", (), ("delivery", "rider", "courier")),
    ("gym", "Gym Trainer", "জিম ট্রেইনার", (), ("gym", "fitness", "trainer (gym)", "yoga")),
    ("law", "Law & Legal", "আইন", ("Law", "LLB"), ("legal", "law ", "lawyer", "advocate", "compliance")),
    ("education", "Education & Training", "শিক্ষা ও ট্রেনিং", ("Education",), ("teacher", "tutor", "lecturer", "instructor", "trainer")),
    ("ngo", "NGO / Development", "এনজিও / ডেভেলপমেন্ট", (), ("ngo", "programme", "program officer", "field officer", "m&e", "humanitarian", "development")),
    ("mechanic", "Mechanic / Technician", "মেকানিক / টেকনিশিয়ান", (), ("mechanic", "technician", "electrician", "ac ")),
    ("bank", "Banking & Finance", "ব্যাংক ও ফিন্যান্স", ("Finance", "Accounting"),
     ("bank", "banking", "teller", "credit", "loan", "relationship officer", "microfinance", "insurance", "leasing", "finance ltd", "fintech")),
    ("telecom", "Telecom", "টেলিকম", (), ("telecom", "rf engineer", "network operations", "noc ", "tower", "isp", "broadband")),
    ("pharma", "Pharma & Health", "ফার্মা ও হেলথ", ("Pharmacy", "Medicine", "Nursing", "Public Health"),
     ("pharma", "medical", "medicine", "pharmacist", "nurse", "hospital", "clinic", "health", "laboratory", "quality control (pharma)")),
    ("it", "IT & Software", "আইটি ও সফটওয়্যার", ("CSE", "Computer Science"),
     ("software", "developer", "programmer", "data", "qa ", "sqa", "tester", "devops", "frontend", "backend", "full stack", "mobile",
      "android", "ios", "web", "network", "cloud", "machine learning", "ai ", "engineer", "technology", "tech", "it ")),
    ("textile", "Textile & Apparel", "টেক্সটাইল ও অ্যাপারেল", ("Textile",), ("textile", "garment", "apparel", "merchandis", "rmg", "knit", "fabric", "dyeing", "fashion")),
    ("agriculture", "Agriculture & Food", "কৃষি ও খাদ্য", ("Agriculture",), ("agri", "agro", "farm", "crop", "food", "fisher", "poultry", "seed", "fertili")),
    ("engineering", "Core Engineering", "কোর ইঞ্জিনিয়ারিং", ("EEE", "Mechanical", "Civil", "Electrical"),
     ("electrical", "mechanical", "civil", "eee", "power", "maintenance", "production", "plant", "site engineer", "telecom", "cement", "steel")),
    ("business", "Business & Growth", "বিজনেস ও গ্রোথ", ("BBA", "Business"),
     ("business", "marketing", "sales", "management trainee", "mto", "finance", "account", "brand", "commercial", "supply chain", "procurement",
      "human resource", "operations", "customer", "bank", "executive", "officer", "retail", "store")),
]
CATEGORIES = {cid: (majors, words) for cid, _, _, majors, words in CATEGORY_LIST}
LABELS = {cid: (en, bn) for cid, en, bn, _, _ in CATEGORY_LIST}
LABEL_WORDS = {cid: words for cid, _, _, _, words in CATEGORY_LIST}


def categorize(job):
    """Best category for one job: government employers first, then title keywords, majors, company industry."""
    who = f" {(job.company.name or '').lower()} {(job.company.industry or '').lower()} "
    if any(w in who for w in LABEL_WORDS["govt"]):
        return "govt"
    title = f" {job.title.lower()} "
    for cid, _, _, majors, words in CATEGORY_LIST:
        if any(w in title for w in words):
            return cid
    for cid, _, _, majors, _ in CATEGORY_LIST:
        if job.majors and any(m.lower() in job.majors.lower() for m in majors):
            return cid
    ind = f" {(job.company.industry or '').lower()} "
    for cid, _, _, _, words in CATEGORY_LIST:
        if any(w in ind for w in words):
            return cid
    return "other"
