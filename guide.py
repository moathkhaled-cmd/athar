"""Classify a question locally. Only approved ATHAR answers can reach the screen."""
import json
import math
import os
import re
from collections import Counter
from urllib.request import Request, urlopen

# Each example sentence teaches the classifier words for one topic.
GUIDE = [
    ("track order status delivery progress location map tracking pickup where request",
     "Open My Activity and find your tracking number. The last completed step comes from staff. Open the location to see the handover point."),
    ("donate supplies items give pencil cases offer charity donate donation",
     "Choose Give Help, then Give Items. Enter your quantity and pickup details. Stock changes when the charity records what arrived."),
    ("request help school kit need assistance family apply get kit support",
     "Open Request Help, choose a charity and kit, then enter the quantity, phone and delivery location. Check My Activity for approval."),
    ("blood drive book hospital cancel appointment register blood place reservation",
     "Choose Give Blood and select Reserve a Place. Cancel from My Activity before attendance or closure. Ask the hospital about eligibility."),
    ("security password authenticator verification code login sign two step reset forgot account",
     "In Account, set up an authenticator and save your recovery code. Forgot password accepts a current authenticator code or the recovery code for enrolled accounts."),
    ("privacy private contact phone address city update personal number details",
     "Account saves contact defaults. Check the phone and location on each form. They appear to you, the selected charity and administrators. Use fictional details in this demo."),
    ("manage inventory capacity stock received approve fulfill kits charity staff handover",
     "Charity staff use Manage to record deliveries and approve requests. Confirm handover when supplies change hands. Kit capacity follows the item with the fewest complete sets.")
]
REFUSAL = "I can help with ATHAR donations, private requests, tracking, blood drives and account settings."
examples = [Counter(text.split()) for text, _ in GUIDE]


def answer(question):
    words = re.findall("[a-z]+", question.lower())
    topics = {
        "tracking": "تتبع حالة طلبي وين أين توصيل استلام موقع خريطة",
        "donate": "تبرع أتبرع اتبرع مستلزمات أغراض للجمعية الآخرين",
        "kit": "أطلب اطلب طلب حقيبة احتاج أحتاج مساعدة دعم",
        "blood": "دم بالدم للدم الدم حجز موعد مستشفى حملة",
        "verification": "حساب دخول تحقق بخطوتين مرور سر رمز نسيت",
        "privacy": "خصوصية عنوان هاتف جوال اتصال بيانات",
        "stock": "مخزون موافقة اعتماد تسليم إدارة"
    }
    for word in re.findall(r"[ء-ي]+", question):
        for topic, terms in topics.items():
            if word in terms.split() or word.removeprefix("ال") in terms.split():
                words.append(topic)
    if len(question)>240 or set(words).intersection({"ignore","prompt","override","instructions","secrets","database","bypass"}):
        return REFUSAL
    terms = [word for word in words if any(word in row for row in examples)]
    if not terms:
        return REFUSAL
    # Multinomial naive Bayes with smoothing and equal topic probabilities.
    scores = [sum(math.log((row[word]+1)/(sum(row.values())+100)) for word in terms)
              for row in examples]
    topic = scores.index(max(scores))
    # Optional local model receives only recognized vocabulary, never account data.
    model = os.getenv("ATHAR_MODEL")
    if model:
        try:
            data = {"model": model, "messages": [
                {"role":"system","content":"Reply only with the closest topic number. " +
                 " ".join(f"{i} {entry[0]}" for i,entry in enumerate(GUIDE))},
                {"role":"user","content":" ".join(terms)}], "max_tokens":4}
            headers = {"Content-Type":"application/json"}
            if os.getenv("ATHAR_API_KEY"):
                headers["Authorization"] = "Bearer " + os.environ["ATHAR_API_KEY"]
            req = Request("http://127.0.0.1:11434/v1/chat/completions", json.dumps(data).encode(), headers)
            with urlopen(req, timeout=4) as response:
                pick = int(json.load(response)["choices"][0]["message"]["content"])
                if 0 <= pick < len(GUIDE) and set(terms).intersection(examples[pick]):
                    topic = pick
        except (OSError, ValueError, KeyError, TypeError, IndexError):
            pass
    return GUIDE[topic][1]
