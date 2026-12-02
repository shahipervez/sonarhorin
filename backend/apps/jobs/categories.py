"""Job categories shared by the API filter (?cat=), each job's `category` label and the category directory
(/api/jobs/categories/). Real imported jobs rarely list majors, so title / company keywords do most of the work.
Order matters: the first category whose keywords match a job's title wins (specific trades before broad fields)."""

# id, English, Bangla, icon, majors, keywords
CATEGORY_LIST = [
    ("govt", "Govt Jobs", "সরকারি চাকরি", "🏛️", (),
     ("government", "govt", "ministry", "directorate", "bcs", "public service commission", "bpsc", "upazila", "zilla",
      "bangladesh bank", "sonali bank", "janata bank", "agrani bank", "rupali bank", "krishi bank", "teletalk", "railway",
      "bangladesh army", "bangladesh navy", "bangladesh air force", "police", "city corporation", "power development board",
      "titas gas", "biman bangladesh", "bangladesh post", "সরকারি")),
    ("driver", "Driver", "ড্রাইভার", "🚗", (), ("driver", "chauffeur")),
    ("chef", "Chef / Cook", "শেফ / বাবুর্চি", "👨‍🍳", (), ("chef", "cook", "kitchen", "bakery", "barista", "baker")),
    ("delivery", "Delivery", "ডেলিভারি", "🛵", (), ("delivery", "rider", "courier")),
    ("security", "Security Guard", "সিকিউরিটি গার্ড", "🛡️", (), ("security guard", "security officer", "guard ")),
    ("housekeeping", "Housekeeping / Cleaner", "হাউসকিপিং / ক্লিনার", "🧹", (), ("housekeep", "cleaner", "janitor", "peon", "office assistant")),
    ("beauty", "Beautician / Salon", "বিউটিশিয়ান / সেলুন", "💇", (), ("beautician", "salon", "parlour", "parlor", "makeup")),
    ("construction", "Construction / Welder", "কনস্ট্রাকশন / ওয়েল্ডার", "🧱", (), ("mason", "welder", "plumber", "construction worker", "carpenter")),
    ("electrician", "Electrician", "ইলেকট্রিশিয়ান", "🔌", (), ("electrician", "electronics technician", "wireman")),
    ("mechanic", "Mechanic / Technician", "মেকানিক / টেকনিশিয়ান", "🔧", (), ("mechanic", "technician", "ac ", "machine operator")),
    ("gym", "Gym / Fitness Trainer", "জিম / ফিটনেস ট্রেইনার", "🏋️", (), ("gym", "fitness", "yoga")),
    ("healthcare", "Healthcare / Medical", "হেলথকেয়ার / মেডিকেল", "🩺", ("Medicine", "Nursing", "Public Health"),
     ("nurse", "doctor", "medical officer", "physician", "hospital", "clinic", "caregiver", "lab assistant", "pathologist", "physiotherap")),
    ("pharma", "Pharmaceutical", "ফার্মাসিউটিক্যাল", "💊", ("Pharmacy",), ("pharma", "pharmacist", "medical promotion", "mpo")),
    ("law", "Law / Legal", "আইন", "⚖️", ("Law", "LLB"), ("legal", "law ", "lawyer", "advocate", "compliance", "company secretary")),
    ("education", "Education / Training", "শিক্ষা / ট্রেনিং", "📚", ("Education",), ("teacher", "tutor", "lecturer", "instructor", "trainer", "school")),
    ("ngo", "NGO / Development", "এনজিও / ডেভেলপমেন্ট", "🤝", (), ("ngo", "programme", "program officer", "field officer", "m&e", "humanitarian", "development officer")),
    ("bank", "Bank / Non-Bank Finance", "ব্যাংক / নন-ব্যাংক", "🏦", ("Finance",),
     ("bank", "banking", "teller", "credit", "loan", "relationship officer", "microfinance", "insurance", "leasing", "finance ltd")),
    ("accounting", "Accounting / Finance", "অ্যাকাউন্টিং / ফিন্যান্স", "🧾", ("Accounting",), ("account", "finance", "audit", "tax", "treasury", "cashier")),
    ("it", "IT & Software", "আইটি ও সফটওয়্যার", "💻", ("CSE", "Computer Science"),
     ("software", "developer", "programmer", "data scientist", "data analyst", "data engineer", "qa ", "sqa", "tester", "devops",
      "frontend", "backend", "full stack", "mobile app", "android", "ios", "web", "it ", "cloud", "machine learning", "ai ", "cyber")),
    ("telecom", "Telecommunication", "টেলিকমিউনিকেশন", "📡", (), ("telecom", "rf engineer", "network operations", "noc ", "tower", "isp", "broadband", "network engineer")),
    ("design", "Design / Creative", "ডিজাইন / ক্রিয়েটিভ", "🎨", (), ("designer", "graphic", "ui/ux", "ux ", "creative", "animator", "video editor", "cad ")),
    ("data_entry", "Data Entry / Operator / BPO", "ডেটা এন্ট্রি / অপারেটর / বিপিও", "⌨️", (), ("data entry", "computer operator", "bpo", "typist")),
    ("customer_service", "Customer Service / Call Centre", "কাস্টমার সার্ভিস / কল সেন্টার", "🎧", (), ("customer service", "call centre", "call center", "customer support", "contact center", "helpdesk")),
    ("receptionist", "Receptionist / PS", "রিসেপশনিস্ট / পিএস", "🛎️", (), ("receptionist", "front desk", "personal secretary", "front office")),
    ("hr", "HR / Org. Development", "এইচআর / অর্গানাইজেশন", "🧑‍💼", (), ("human resource", "hr ", "talent acquisition", "recruit", "payroll")),
    ("supply_chain", "Supply Chain / Procurement", "সাপ্লাই চেইন / প্রকিউরমেন্ট", "📦", (), ("supply chain", "procurement", "purchase", "logistics", "warehouse", "inventory", "store keeper")),
    ("marketing", "Marketing / Sales", "মার্কেটিং / সেলস", "📈", ("Marketing",),
     ("marketing", "sales", "brand", "business development", "digital marketing", "seo", "social media", "showroom", "salesman", "sales representative")),
    ("media", "Media / Advertising / Events", "মিডিয়া / বিজ্ঞাপন / ইভেন্ট", "🎬", (), ("media", "journalist", "reporter", "content", "copywriter", "advertis", "event")),
    ("research", "Research / Consultancy", "রিসার্চ / কনসালটেন্সি", "🔬", (), ("research", "consultant", "analyst")),
    ("hospitality", "Hospitality / Travel / Tourism", "হসপিটালিটি / ট্রাভেল / ট্যুরিজম", "🏨", (), ("hotel", "hospitality", "travel", "tourism", "restaurant", "waiter", "waitress", "airline", "cabin crew")),
    ("textile", "Garments / Textile", "গার্মেন্টস / টেক্সটাইল", "🧵", ("Textile",), ("textile", "garment", "apparel", "merchandis", "rmg", "knit", "fabric", "dyeing", "fashion", "sewing")),
    ("agriculture", "Agro (Plant / Animal / Fisheries)", "কৃষি (উদ্ভিদ / প্রাণী / মৎস্য)", "🌾", ("Agriculture",), ("agri", "agro", "farm", "crop", "fisher", "poultry", "seed", "fertili", "veterinary", "dairy")),
    ("production", "Production / Operation", "প্রোডাকশন / অপারেশন", "🏭", (), ("production", "operation", "plant ", "factory", "quality control", "qc ")),
    ("engineering", "Engineer / Architect", "ইঞ্জিনিয়ার / আর্কিটেক্ট", "⚙️", ("EEE", "Mechanical", "Civil", "Electrical", "Architecture"),
     ("electrical", "mechanical", "civil", "eee", "power", "maintenance", "site engineer", "architect", "engineer", "cement", "steel")),
    ("admin", "General Management / Admin", "জেনারেল ম্যানেজমেন্ট / অ্যাডমিন", "🗂️", (), ("admin", "administration", "office executive", "office manager", "coordinator")),
    ("commercial", "Commercial", "কমার্শিয়াল", "🚢", (), ("commercial", "import", "export", "lc ")),
    ("business", "Business / MTO / Trainee", "বিজনেস / এমটিও / ট্রেইনি", "💼", ("BBA", "Business"),
     ("business", "management trainee", "mto", "trainee", "executive", "officer", "associate", "retail", "store")),
]
CATEGORIES = {cid: (majors, words) for cid, _, _, _, majors, words in CATEGORY_LIST}
LABELS = {cid: (en, bn) for cid, en, bn, _, _, _ in CATEGORY_LIST}
ICONS = {cid: icon for cid, _, _, icon, _, _ in CATEGORY_LIST}
LABEL_WORDS = {cid: words for cid, _, _, _, _, words in CATEGORY_LIST}
DIVISIONS = [("Dhaka", ("dhaka", "gazipur", "narayanganj", "savar", "tongi")), ("Chattogram", ("chattogram", "chittagong", "cox", "cumilla", "comilla", "feni")),
             ("Khulna", ("khulna", "jashore", "jessore", "kushtia")), ("Rajshahi", ("rajshahi", "bogura", "bogra", "pabna")),
             ("Sylhet", ("sylhet", "moulvibazar", "habiganj")), ("Barishal", ("barishal", "barisal", "patuakhali")),
             ("Rangpur", ("rangpur", "dinajpur")), ("Mymensingh", ("mymensingh", "jamalpur", "netrokona"))]


def categorize(job):
    """Best category for one job: government employers first, then title keywords, majors, company industry."""
    who = f" {(job.company.name or '').lower()} {(job.company.industry or '').lower()} "
    if any(w in who for w in LABEL_WORDS["govt"]):
        return "govt"
    title = f" {job.title.lower()} "
    for cid, _, _, _, majors, words in CATEGORY_LIST:
        if any(w in title for w in words):
            return cid
    for cid, _, _, _, majors, _ in CATEGORY_LIST:
        if job.majors and any(m.lower() in job.majors.lower() for m in majors):
            return cid
    ind = f" {(job.company.industry or '').lower()} "
    for cid, _, _, _, _, words in CATEGORY_LIST:
        if any(w in ind for w in words):
            return cid
    return "other"


def division_of(location):
    loc = (location or "").lower()
    for name, words in DIVISIONS:
        if any(w in loc for w in words):
            return name
    return ""
