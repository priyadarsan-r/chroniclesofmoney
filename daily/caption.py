#!/usr/bin/env python3
"""Writes the Instagram caption and hashtags from a reel's own script. usage: caption.py <script.json>
Nothing is typed by hand: change the script and the caption and hashtags change with it."""
import json, re, sys
from pathlib import Path
from compose import figures, shown

MAX_TAGS = 5  # Instagram's limit per reel since December 2025
# Words in the script, and the hashtag they stand for. More matches rank higher, and a brand beats a topic.
BRANDS = {r"d-?mart": "DMart", r"pvr|inox": "PVRINOX", r"parle": "ParleG", r"britannia": "Britannia", r"swiggy": "Swiggy", r"zomato": "Zomato", r"phonepe": "PhonePe",
          r"irctc": "IRCTC", r"indigo": "IndiGo", r"amul": "Amul", r"jio": "Jio", r"airtel": "Airtel", r"flipkart": "Flipkart", r"amazon": "Amazon", r"blinkit": "Blinkit",
          r"zepto": "Zepto", r"netflix": "Netflix", r"uber": "Uber", r"ola": "Ola", r"ikea": "IKEA", r"haldiram'?s?": "Haldirams", r"reliance": "Reliance", r"tata": "Tata", r"titan": "Titan", r"lic": "LIC"}
TOPICS = {r"emi": "NoCostEMI", r"credit card|card|minimum due": "CreditCard", r"loan|interest": "Loans", r"gst|tax": "GST", r"cinema|movies?|films?": "Movies", r"popcorn|snack": "Popcorn",
          r"biscuits?|packs?|grams?": "Shrinkflation", r"supermarket|stores?|shoppers?|suppliers?": "Retail", r"gold|jewell?ery": "Gold", r"flights?|airlines?|planes?": "Airlines", r"trains?|railways?": "IndianRailways",
          r"recharge|telecom|prepaid": "MobileRecharge", r"upi": "UPI", r"delivery|platform fee": "FoodDelivery", r"restaurants?|hotels?": "Restaurants", r"mrp|bottle": "MRP", r"milk|dairy": "Dairy", r"petrol|diesel|fuel": "PetrolPrice",
          r"unclaimed|bank|deposits?": "Banking", r"rent|house|home loan|flat": "HomeLoan", r"insurance|premium": "Insurance", r"salary": "Salary", r"cricket|ipl": "IPL", r"school|college|fees": "Education",
          r"sugar|wheat|inflation|shrank|smaller": "Inflation", r"sales|profit|margin|earns?|revenue": "BusinessModel"}
GENERAL = ["MoneyStories", "PersonalFinanceIndia", "BusinessIndia"]


def lines(item):
    return [shown(s["say"]) for s in item["scenes"]]


def hashtags(item):
    text = " ".join([item["title"], *lines(item)]).lower()
    def rank(table):
        hits = [(len(re.findall(rf"(?<!\w)(?:{k})(?!\w)", text)), tag) for k, tag in table.items()]
        return [t for n, t in sorted(hits, key=lambda x: -x[0]) if n]
    tags = rank(BRANDS)[:2]; tags += rank(TOPICS)[: 4 - len(tags)]
    tags += GENERAL
    return ["#" + t for t in tags[:MAX_TAGS]]


def caption(item):
    say = lines(item); hook, ask = say[0], say[-1]
    points = [shown(x["say"]) for x in item["scenes"][1:-1] if x.get("key")] or [l for l in say[1:-1] if figures(l)]
    body = [item["title"], "", hook, "", *[f"• {p}" for p in points[:4]], ""]
    body += [f"{ask} Tell me in the comments.", "", f"{item['footnote'].rstrip('.')}. For information only, not financial advice.", "", " ".join(hashtags(item))]
    return "\n".join(body)[:2200]


if __name__ == "__main__":
    print(caption(json.loads(Path(sys.argv[1]).read_text("utf8"))))
