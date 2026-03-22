import os
import re
import json
from urllib import request as urllib_request
from urllib.error import URLError, HTTPError
from datetime import datetime
from functools import wraps

from flask import Flask, flash, jsonify, redirect, render_template, request, session, url_for
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

from models import (
    Booking,
    Complaint,
    EmergencyContact,
    Payment,
    RentalBooking,
    RentalItem,
    Review,
    ServiceCategory,
    ServiceProvider,
    User,
    db,
)

# Create the Flask application.
app = Flask(__name__)

# Basic application configuration.
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
app.config["SECRET_KEY"] = "change-this-secret-key-before-production"
app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{os.path.join(BASE_DIR, 'database.db')}"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["UPLOAD_FOLDER"] = os.path.join(BASE_DIR, "static", "uploads")

# Connect SQLAlchemy to the Flask app.
db.init_app(app)

os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

SUPPORTED_LANGUAGES = {
    "en": "English",
    "ml": "മലയാളം",
    "hi": "हिन्दी",
    "kn": "ಕನ್ನಡ",
    "ta": "தமிழ்",
    "te": "తెలుగు",
    "bn": "বাংলা",
    "mr": "मराठी",
    "gu": "ગુજરાતી",
    "pa": "ਪੰਜਾਬੀ",
    "or": "ଓଡ଼ିଆ",
}

SUPPORTED_LANGUAGE_ICONS = {
    "en": "🌐",
    "ml": "🗣️",
    "hi": "🗣️",
    "kn": "🗣️",
    "ta": "🗣️",
    "te": "🗣️",
    "bn": "🗣️",
    "mr": "🗣️",
    "gu": "🗣️",
    "pa": "🗣️",
    "or": "🗣️",
}

TRANSLATIONS = {
    "en": {
        "nav_home": "Home",
        "nav_find_services": "Find Services",
        "nav_transport": "Transport",
        "nav_rentals": "Rentals",
        "nav_emergency": "Emergency",
        "nav_user_dashboard": "User Dashboard",
        "nav_provider_dashboard": "Provider Dashboard",
        "nav_admin_panel": "Admin Panel",
        "nav_hi": "Hi",
        "nav_logout": "Logout",
        "nav_user_register": "User Register",
        "nav_provider_register": "Provider Register",
        "nav_login": "Login",
        "language_label": "Language",
        "footer_tagline": "Connecting local communities with trusted service providers.",
        "footer_built_with": "Built with Flask, SQLite, HTML, CSS, and JavaScript",
        "login_title": "Login to HelpHub",
        "login_subtitle": "Use your user, provider, or admin account to continue.",
        "email": "Email",
        "password": "Password",
        "login_button": "Login",
        "admin": "Admin",
        "user": "User",
        "provider": "Provider",
    },
    "hi": {
        "nav_home": "होम",
        "nav_find_services": "सेवाएँ खोजें",
        "nav_transport": "परिवहन",
        "nav_rentals": "किराए",
        "nav_emergency": "आपातकाल",
        "nav_user_dashboard": "यूज़र डैशबोर्ड",
        "nav_provider_dashboard": "प्रोवाइडर डैशबोर्ड",
        "nav_admin_panel": "एडमिन पैनल",
        "nav_hi": "नमस्ते",
        "nav_logout": "लॉगआउट",
        "nav_user_register": "यूज़र रजिस्टर",
        "nav_provider_register": "प्रोवाइडर रजिस्टर",
        "nav_login": "लॉगिन",
        "language_label": "भाषा",
        "footer_tagline": "स्थानीय समुदायों को विश्वसनीय सेवा प्रदाताओं से जोड़ना।",
        "footer_built_with": "Flask, SQLite, HTML, CSS और JavaScript से बनाया गया",
        "login_title": "HelpHub में लॉगिन करें",
        "login_subtitle": "जारी रखने के लिए अपना यूज़र, प्रोवाइडर या एडमिन अकाउंट उपयोग करें।",
        "email": "ईमेल",
        "password": "पासवर्ड",
        "login_button": "लॉगिन",
        "admin": "एडमिन",
        "user": "यूज़र",
        "provider": "प्रोवाइडर",
    },
    "ml": {
        "nav_home": "ഹോം",
        "nav_find_services": "സേവനങ്ങൾ കണ്ടെത്തുക",
        "nav_transport": "ഗതാഗതം",
        "nav_rentals": "വാടക",
        "nav_emergency": "അടിയന്തിരം",
        "nav_user_dashboard": "ഉപയോക്തൃ ഡാഷ്ബോർഡ്",
        "nav_provider_dashboard": "പ്രൊവൈഡർ ഡാഷ്ബോർഡ്",
        "nav_admin_panel": "അഡ്മിൻ പാനൽ",
        "nav_hi": "ഹായ്",
        "nav_logout": "ലോഗ്ഔട്ട്",
        "nav_user_register": "ഉപയോക്തൃ രജിസ്ട്രേഷൻ",
        "nav_provider_register": "പ്രൊവൈഡർ രജിസ്ട്രേഷൻ",
        "nav_login": "ലോഗിൻ",
        "language_label": "ഭാഷ",
        "footer_tagline": "പ്രാദേശിക സമൂഹങ്ങളെ വിശ്വസ്തമായ സേവനദാതാക്കളുമായി ബന്ധിപ്പിക്കുന്നു.",
        "footer_built_with": "Flask, SQLite, HTML, CSS, JavaScript എന്നിവ ഉപയോഗിച്ച് നിർമ്മിച്ചത്",
        "login_title": "HelpHub ലേക്ക് ലോഗിൻ ചെയ്യുക",
        "login_subtitle": "തുടരാൻ നിങ്ങളുടെ user, provider, അല്ലെങ്കിൽ admin അക്കൗണ്ട് ഉപയോഗിക്കുക.",
        "email": "ഇമെയിൽ",
        "password": "പാസ്‌വേഡ്",
        "login_button": "ലോഗിൻ",
        "admin": "അഡ്മിൻ",
        "user": "ഉപയോക്താവ്",
        "provider": "പ്രൊവൈഡർ",
    },
    "ta": {
        "nav_home": "முகப்பு",
        "nav_find_services": "சேவைகளை தேடு",
        "nav_transport": "போக்குவரத்து",
        "nav_rentals": "வாடகைகள்",
        "nav_emergency": "அவசரம்",
        "nav_user_dashboard": "பயனர் டாஷ்போர்டு",
        "nav_provider_dashboard": "வழங்குநர் டாஷ்போர்டு",
        "nav_admin_panel": "அட்மின் பேனல்",
        "nav_hi": "வணக்கம்",
        "nav_logout": "வெளியேறு",
        "nav_user_register": "பயனர் பதிவு",
        "nav_provider_register": "வழங்குநர் பதிவு",
        "nav_login": "உள்நுழை",
        "language_label": "மொழி",
        "footer_tagline": "உள்ளூர் சமூகங்களை நம்பகமான சேவை வழங்குநர்களுடன் இணைக்கிறது.",
        "footer_built_with": "Flask, SQLite, HTML, CSS மற்றும் JavaScript கொண்டு உருவாக்கப்பட்டது",
        "login_title": "HelpHub-க்கு உள்நுழைக",
        "login_subtitle": "தொடர உங்கள் பயனர், வழங்குநர் அல்லது அட்மின் கணக்கைப் பயன்படுத்தவும்.",
        "email": "மின்னஞ்சல்",
        "password": "கடவுச்சொல்",
        "login_button": "உள்நுழை",
        "admin": "அட்மின்",
        "user": "பயனர்",
        "provider": "வழங்குநர்",
    },
    "kn": {
        "nav_home": "ಮುಖಪುಟ",
        "nav_find_services": "ಸೇವೆಗಳನ್ನು ಹುಡುಕಿ",
        "nav_transport": "ಸಾರಿಗೆ",
        "nav_rentals": "ಬಾಡಿಗೆಗಳು",
        "nav_emergency": "ತುರ್ತು",
        "nav_user_dashboard": "ಬಳಕೆದಾರ ಡ್ಯಾಶ್‌ಬೋರ್ಡ್",
        "nav_provider_dashboard": "ಪೂರೈಕೆದಾರ ಡ್ಯಾಶ್‌ಬೋರ್ಡ್",
        "nav_admin_panel": "ನಿರ್ವಹಣಾ ಫಲಕ",
        "nav_hi": "ನಮಸ್ಕಾರ",
        "nav_logout": "ಲಾಗ್‌ಔಟ್",
        "nav_user_register": "ಬಳಕೆದಾರ ನೋಂದಣಿ",
        "nav_provider_register": "ಪೂರೈಕೆದಾರ ನೋಂದಣಿ",
        "nav_login": "ಲಾಗಿನ್",
        "language_label": "ಭಾಷೆ",
        "footer_tagline": "ಸ್ಥಳೀಯ ಸಮುದಾಯಗಳನ್ನು ವಿಶ್ವಾಸಾರ್ಹ ಸೇವಾ ಪೂರೈಕೆದಾರರೊಂದಿಗೆ ಸಂಪರ್ಕಿಸುವುದು.",
        "footer_built_with": "Flask, SQLite, HTML, CSS ಮತ್ತು JavaScript ನೊಂದಿಗೆ ನಿರ್ಮಿಸಲಾಗಿದೆ",
        "login_title": "HelpHub ಗೆ ಲಾಗಿನ್ ಮಾಡಿ",
        "login_subtitle": "ಮುಂದುವರಿಸಲು ನಿಮ್ಮ ಬಳಕೆದಾರ, ಪೂರೈಕೆದಾರ ಅಥವಾ ನಿರ್ವಾಹಕ ಖಾತೆಯನ್ನು ಬಳಸಿ.",
        "email": "ಇಮೇಲ್",
        "password": "ಪಾಸ್ವರ್ಡ್",
        "login_button": "ಲಾಗಿನ್",
        "admin": "ನಿರ್ವಾಹಕ",
        "user": "ಬಳಕೆದಾರ",
        "provider": "ಪೂರೈಕೆದಾರ",
    },
    "te": {
        "nav_home": "హోమ్",
        "nav_find_services": "సేవలను కనుగొనండి",
        "nav_transport": "రవాణా",
        "nav_rentals": "అద్దెలు",
        "nav_emergency": "అత్యవసరం",
        "nav_user_dashboard": "యూజర్ డ్యాష్‌బోర్డ్",
        "nav_provider_dashboard": "ప్రొవైడర్ డ్యాష్‌బోర్డ్",
        "nav_admin_panel": "అడ్మిన్ ప్యానెల్",
        "nav_hi": "హాయ్",
        "nav_logout": "లాగౌట్",
        "nav_user_register": "యూజర్ రిజిస్టర్",
        "nav_provider_register": "ప్రొవైడర్ రిజిస్టర్",
        "nav_login": "లాగిన్",
        "language_label": "భాష",
        "footer_tagline": "స్థానిక సమాజాలను నమ్మదగిన సేవాదారులతో కలుపుతుంది.",
        "footer_built_with": "Flask, SQLite, HTML, CSS మరియు JavaScript తో నిర్మించబడింది",
        "login_title": "HelpHub లో లాగిన్ అవ్వండి",
        "login_subtitle": "కొనసాగడానికి మీ యూజర్, ప్రొవైడర్ లేదా అడ్మిన్ ఖాతాను ఉపయోగించండి.",
        "email": "ఇమెయిల్",
        "password": "పాస్‌వర్డ్",
        "login_button": "లాగిన్",
        "admin": "అడ్మిన్",
        "user": "యూజర్",
        "provider": "ప్రొవైడర్",
    },
    "bn": {
        "nav_home": "হোম",
        "nav_find_services": "সেবা খুঁজুন",
        "nav_transport": "পরিবহন",
        "nav_rentals": "ভাড়া",
        "nav_emergency": "জরুরি",
        "nav_user_dashboard": "ইউজার ড্যাশবোর্ড",
        "nav_provider_dashboard": "প্রোভাইডার ড্যাশবোর্ড",
        "nav_admin_panel": "অ্যাডমিন প্যানেল",
        "nav_hi": "হাই",
        "nav_logout": "লগআউট",
        "nav_user_register": "ইউজার রেজিস্টার",
        "nav_provider_register": "প্রোভাইডার রেজিস্টার",
        "nav_login": "লগইন",
        "language_label": "ভাষা",
        "footer_tagline": "স্থানীয় সম্প্রদায়কে বিশ্বস্ত সেবা প্রদানকারীর সাথে সংযুক্ত করা।",
        "footer_built_with": "Flask, SQLite, HTML, CSS এবং JavaScript দিয়ে তৈরি",
        "login_title": "HelpHub এ লগইন করুন",
        "login_subtitle": "চালিয়ে যেতে আপনার ইউজার, প্রোভাইডার বা অ্যাডমিন অ্যাকাউন্ট ব্যবহার করুন।",
        "email": "ইমেইল",
        "password": "পাসওয়ার্ড",
        "login_button": "লগইন",
        "admin": "অ্যাডমিন",
        "user": "ইউজার",
        "provider": "প্রোভাইডার",
    },
    "mr": {
        "nav_home": "मुख्यपृष्ठ",
        "nav_find_services": "सेवा शोधा",
        "nav_transport": "वाहतूक",
        "nav_rentals": "भाडे",
        "nav_emergency": "आपत्कालीन",
        "nav_user_dashboard": "वापरकर्ता डॅशबोर्ड",
        "nav_provider_dashboard": "प्रदाता डॅशबोर्ड",
        "nav_admin_panel": "अॅडमिन पॅनेल",
        "nav_hi": "नमस्कार",
        "nav_logout": "लॉगआउट",
        "nav_user_register": "वापरकर्ता नोंदणी",
        "nav_provider_register": "प्रदाता नोंदणी",
        "nav_login": "लॉगिन",
        "language_label": "भाषा",
        "footer_tagline": "स्थानिक समुदायांना विश्वासार्ह सेवा प्रदात्यांशी जोडणे.",
        "footer_built_with": "Flask, SQLite, HTML, CSS आणि JavaScript सह तयार केले",
        "login_title": "HelpHub मध्ये लॉगिन करा",
        "login_subtitle": "पुढे जाण्यासाठी तुमचे वापरकर्ता, प्रदाता किंवा अॅडमिन खाते वापरा.",
        "email": "ईमेल",
        "password": "पासवर्ड",
        "login_button": "लॉगिन",
        "admin": "अॅडमिन",
        "user": "वापरकर्ता",
        "provider": "प्रदाता",
    },
    "gu": {
        "nav_home": "હોમ",
        "nav_find_services": "સેવાઓ શોધો",
        "nav_transport": "પરિવહન",
        "nav_rentals": "ભાડે",
        "nav_emergency": "આપત્તિ",
        "nav_user_dashboard": "વપરાશકર્તા ડેશબોર્ડ",
        "nav_provider_dashboard": "પ્રોવાઇડર ડેશબોર્ડ",
        "nav_admin_panel": "એડમિન પેનલ",
        "nav_hi": "નમસ્તે",
        "nav_logout": "લોગઆઉટ",
        "nav_user_register": "વપરાશકર્તા નોંધણી",
        "nav_provider_register": "પ્રોવાઇડર નોંધણી",
        "nav_login": "લોગિન",
        "language_label": "ભાષા",
        "footer_tagline": "સ્થાનિક સમુદાયોને વિશ્વસનીય સેવા પ્રદાતાઓ સાથે જોડે છે.",
        "footer_built_with": "Flask, SQLite, HTML, CSS અને JavaScript સાથે બનાવેલ",
        "login_title": "HelpHub માં લોગિન કરો",
        "login_subtitle": "આગળ વધવા માટે તમારું યુઝર, પ્રોવાઇડર અથવા એડમિન એકાઉન્ટ વાપરો.",
        "email": "ઈમેઈલ",
        "password": "પાસવર્ડ",
        "login_button": "લોગિન",
        "admin": "એડમિન",
        "user": "યૂઝર",
        "provider": "પ્રોવાઇડર",
    },
    "pa": {
        "nav_home": "ਘਰ",
        "nav_find_services": "ਸੇਵਾਵਾਂ ਲੱਭੋ",
        "nav_transport": "ਆਵਾਜਾਈ",
        "nav_rentals": "ਕਿਰਾਏ",
        "nav_emergency": "ਐਮਰਜੈਂਸੀ",
        "nav_user_dashboard": "ਯੂਜ਼ਰ ਡੈਸ਼ਬੋਰਡ",
        "nav_provider_dashboard": "ਪ੍ਰੋਵਾਈਡਰ ਡੈਸ਼ਬੋਰਡ",
        "nav_admin_panel": "ਐਡਮਿਨ ਪੈਨਲ",
        "nav_hi": "ਸਤ ਸ੍ਰੀ ਅਕਾਲ",
        "nav_logout": "ਲੌਗਆਉਟ",
        "nav_user_register": "ਯੂਜ਼ਰ ਰਜਿਸਟਰ",
        "nav_provider_register": "ਪ੍ਰੋਵਾਈਡਰ ਰਜਿਸਟਰ",
        "nav_login": "ਲੌਗਿਨ",
        "language_label": "ਭਾਸ਼ਾ",
        "footer_tagline": "ਸਥਾਨਕ ਭਾਈਚਾਰਿਆਂ ਨੂੰ ਭਰੋਸੇਯੋਗ ਸੇਵਾ ਪ੍ਰਦਾਤਾਵਾਂ ਨਾਲ ਜੋੜਨਾ।",
        "footer_built_with": "Flask, SQLite, HTML, CSS ਅਤੇ JavaScript ਨਾਲ ਬਣਾਇਆ ਗਿਆ",
        "login_title": "HelpHub ਵਿੱਚ ਲੌਗਿਨ ਕਰੋ",
        "login_subtitle": "ਜਾਰੀ ਰੱਖਣ ਲਈ ਆਪਣਾ ਯੂਜ਼ਰ, ਪ੍ਰੋਵਾਈਡਰ ਜਾਂ ਐਡਮਿਨ ਖਾਤਾ ਵਰਤੋ।",
        "email": "ਈਮੇਲ",
        "password": "ਪਾਸਵਰਡ",
        "login_button": "ਲੌਗਿਨ",
        "admin": "ਐਡਮਿਨ",
        "user": "ਯੂਜ਼ਰ",
        "provider": "ਪ੍ਰੋਵਾਈਡਰ",
    },
    "or": {
        "nav_home": "ମୁଖ୍ୟପୃଷ୍ଠା",
        "nav_find_services": "ସେବା ଖୋଜନ୍ତୁ",
        "nav_transport": "ପରିବହନ",
        "nav_rentals": "ଭଡା",
        "nav_emergency": "ଜରୁରୀ",
        "nav_user_dashboard": "ଉପଯୋଗକର୍ତ୍ତା ଡାଶବୋର୍ଡ",
        "nav_provider_dashboard": "ପ୍ରୋଭାଇଡର ଡାଶବୋର୍ଡ",
        "nav_admin_panel": "ଏଡମିନ ପ୍ୟାନେଲ",
        "nav_hi": "ନମସ୍କାର",
        "nav_logout": "ଲଗଆଉଟ",
        "nav_user_register": "ଉପଯୋଗକର୍ତ୍ତା ନିବନ୍ଧନ",
        "nav_provider_register": "ପ୍ରୋଭାଇଡର ନିବନ୍ଧନ",
        "nav_login": "ଲଗଇନ",
        "language_label": "ଭାଷା",
        "footer_tagline": "ସ୍ଥାନୀୟ ସମୁଦାୟଙ୍କୁ ବିଶ୍ୱସନୀୟ ସେବାଦାତାଙ୍କ ସହିତ ଯୋଡ଼େ।",
        "footer_built_with": "Flask, SQLite, HTML, CSS ଏବଂ JavaScript ସହିତ ନିର୍ମିତ",
        "login_title": "HelpHub ରେ ଲଗଇନ କରନ୍ତୁ",
        "login_subtitle": "ଆଗକୁ ବଢ଼ିବା ପାଇଁ ଆପଣଙ୍କର ଉପଯୋଗକର୍ତ୍ତା, ପ୍ରୋଭାଇଡର କିମ୍ବା ଏଡମିନ ଖାତା ବ୍ୟବହାର କରନ୍ତୁ।",
        "email": "ଇମେଲ୍",
        "password": "ପାସୱାର୍ଡ",
        "login_button": "ଲଗଇନ",
        "admin": "ଏଡମିନ",
        "user": "ଉପଯୋଗକର୍ତ୍ତା",
        "provider": "ପ୍ରୋଭାଇଡର",
    },
}


def get_language():
    """Language support disabled: always use English."""
    return "en"


def t(key):
    """Translate a key for the active language with English fallback."""
    language = get_language()
    return TRANSLATIONS.get(language, {}).get(key, TRANSLATIONS["en"].get(key, key))


UI_PHRASE_TRANSLATIONS = {
    "hi": {
        "Book a Ride": "राइड बुक करें",
        "Find Nearby Drivers": "पास के ड्राइवर खोजें",
        "My Location": "मेरा स्थान",
        "Looking for nearby drivers…": "पास के ड्राइवर खोजे जा रहे हैं…",
        "No providers found": "कोई प्रदाता नहीं मिला",
        "No bookings yet": "अभी तक कोई बुकिंग नहीं",
        "No reviews yet.": "अभी तक कोई समीक्षा नहीं।",
        "No complaints submitted.": "कोई शिकायत दर्ज नहीं की गई।",
        "No rental items found.": "कोई रेंटल आइटम नहीं मिला।",
        "No emergency contacts found.": "कोई आपातकालीन संपर्क नहीं मिला।",
        "No service bookings yet.": "अभी तक कोई सेवा बुकिंग नहीं।",
        "No rental bookings yet.": "अभी तक कोई रेंटल बुकिंग नहीं।",
        "No approved providers yet": "अभी तक कोई अनुमोदित प्रदाता नहीं",
        "No provider profiles found.": "कोई प्रदाता प्रोफाइल नहीं मिला।",
        "Search": "खोजें",
        "Details": "विवरण",
        "Call": "कॉल",
        "Call Now": "अभी कॉल करें",
        "Book": "बुक करें",
        "Pay": "भुगतान",
        "Pay Now": "अभी भुगतान करें",
        "Submit": "जमा करें",
        "Close": "बंद करें",
        "Resolved": "समाधान हुआ",
        "Pending": "लंबित",
        "Approved": "स्वीकृत",
        "Verified": "सत्यापित",
        "Yes": "हाँ",
        "No": "नहीं",
    },
    "ml": {
        "Book a Ride": "റൈഡ് ബുക്ക് ചെയ്യുക",
        "Find Nearby Drivers": "സമീപത്തെ ഡ്രൈവർമാരെ കണ്ടെത്തുക",
        "My Location": "എന്റെ സ്ഥലം",
        "Looking for nearby drivers…": "സമീപത്തെ ഡ്രൈവർമാരെ തേടുന്നു…",
        "No providers found": "പ്രൊവൈഡർമാരെ കണ്ടെത്താനായില്ല",
        "No bookings yet": "ഇനിയും ബുക്കിംഗുകളില്ല",
        "No reviews yet.": "ഇനിയും അവലോകനങ്ങളില്ല.",
        "No complaints submitted.": "പരാതികൾ സമർപ്പിച്ചിട്ടില്ല.",
        "No rental items found.": "വാടക ഇനങ്ങളൊന്നും കണ്ടെത്താനായില്ല.",
        "No emergency contacts found.": "അടിയന്തര കോൺടാക്റ്റുകൾ കണ്ടെത്താനായില്ല.",
        "No service bookings yet.": "സേവന ബുക്കിംഗുകളൊന്നുമില്ല.",
        "No rental bookings yet.": "വാടക ബുക്കിംഗുകളൊന്നുമില്ല.",
        "No approved providers yet": "അംഗീകരിച്ച പ്രൊവൈഡർമാർ ഇനിയും ഇല്ല",
        "No provider profiles found.": "പ്രൊവൈഡർ പ്രൊഫൈലുകൾ കണ്ടെത്താനായില്ല.",
        "Search": "തിരയുക",
        "Details": "വിശദാംശങ്ങൾ",
        "Call": "വിളിക്കുക",
        "Call Now": "ഇപ്പോൾ വിളിക്കുക",
        "Book": "ബുക്ക് ചെയ്യുക",
        "Pay": "പണം അടയ്ക്കുക",
        "Pay Now": "ഇപ്പോൾ പണമടയ്ക്കുക",
        "Submit": "സമർപ്പിക്കുക",
        "Close": "അടയ്ക്കുക",
        "Resolved": "പരിഹരിച്ചു",
        "Pending": "കാത്തിരിക്കുന്നു",
        "Approved": "അംഗീകരിച്ചു",
        "Verified": "സ്ഥിരീകരിച്ചു",
        "Yes": "അതെ",
        "No": "ഇല്ല",
    },
    "ta": {
        "Book a Ride": "பயணத்தை பதிவு செய்",
        "Find Nearby Drivers": "அருகிலுள்ள டிரைவர்களை கண்டுபிடி",
        "My Location": "என் இருப்பிடம்",
        "Looking for nearby drivers…": "அருகிலுள்ள டிரைவர்களை தேடுகிறது…",
        "No providers found": "வழங்குநர்கள் எவரும் கிடைக்கவில்லை",
        "No bookings yet": "இன்னும் முன்பதிவுகள் இல்லை",
        "No reviews yet.": "இன்னும் விமர்சனங்கள் இல்லை.",
        "No complaints submitted.": "புகார்கள் சமர்ப்பிக்கப்படவில்லை.",
        "No rental items found.": "வாடகை பொருட்கள் கிடைக்கவில்லை.",
        "No emergency contacts found.": "அவசர தொடர்புகள் கிடைக்கவில்லை.",
        "No service bookings yet.": "சேவை முன்பதிவுகள் இன்னும் இல்லை.",
        "No rental bookings yet.": "வாடகை முன்பதிவுகள் இன்னும் இல்லை.",
        "No approved providers yet": "அங்கீகரிக்கப்பட்ட வழங்குநர்கள் இன்னும் இல்லை",
        "No provider profiles found.": "வழங்குநர் சுயவிவரங்கள் கிடைக்கவில்லை.",
        "Search": "தேடு",
        "Details": "விவரங்கள்",
        "Call": "அழை",
        "Call Now": "இப்போது அழை",
        "Book": "பதிவு செய்",
        "Pay": "செலுத்து",
        "Pay Now": "இப்போது செலுத்து",
        "Submit": "சமர்ப்பி",
        "Close": "மூடு",
        "Resolved": "தீர்வு செய்யப்பட்டது",
        "Pending": "நிலுவையில்",
        "Approved": "அங்கீகரிக்கப்பட்டது",
        "Verified": "சரிபார்க்கப்பட்டது",
        "Yes": "ஆம்",
        "No": "இல்லை",
    },
    "es": {
        "Book a Ride": "Reservar un viaje",
        "Find Nearby Drivers": "Buscar conductores cercanos",
        "My Location": "Mi ubicación",
        "Looking for nearby drivers…": "Buscando conductores cercanos…",
        "No providers found": "No se encontraron proveedores",
        "No bookings yet": "Aún no hay reservas",
        "No reviews yet.": "Aún no hay reseñas.",
        "No complaints submitted.": "No se enviaron quejas.",
        "No rental items found.": "No se encontraron artículos de alquiler.",
        "No emergency contacts found.": "No se encontraron contactos de emergencia.",
        "No service bookings yet.": "Aún no hay reservas de servicio.",
        "No rental bookings yet.": "Aún no hay reservas de alquiler.",
        "No approved providers yet": "Aún no hay proveedores aprobados",
        "No provider profiles found.": "No se encontraron perfiles de proveedores.",
        "Search": "Buscar",
        "Details": "Detalles",
        "Call": "Llamar",
        "Call Now": "Llamar ahora",
        "Book": "Reservar",
        "Pay": "Pagar",
        "Pay Now": "Pagar ahora",
        "Submit": "Enviar",
        "Close": "Cerrar",
        "Resolved": "Resuelto",
        "Pending": "Pendiente",
        "Approved": "Aprobado",
        "Verified": "Verificado",
        "Yes": "Sí",
        "No": "No",
    },
}

UI_TOKEN_TRANSLATIONS = {
    "hi": {
        "home": "होम",
        "dashboard": "डैशबोर्ड",
        "user": "यूज़र",
        "provider": "प्रोवाइडर",
        "admin": "एडमिन",
        "service": "सेवा",
        "services": "सेवाएँ",
        "booking": "बुकिंग",
        "bookings": "बुकिंग्स",
        "rental": "किराया",
        "rentals": "किराए",
        "transport": "परिवहन",
        "emergency": "आपातकाल",
        "complaint": "शिकायत",
        "complaints": "शिकायतें",
        "payment": "भुगतान",
        "payments": "भुगतान",
        "category": "श्रेणी",
        "categories": "श्रेणियाँ",
        "location": "स्थान",
        "phone": "फ़ोन",
        "email": "ईमेल",
        "password": "पासवर्ड",
        "status": "स्थिति",
        "rating": "रेटिंग",
        "trust": "विश्वास",
        "score": "स्कोर",
        "search": "खोजें",
        "register": "रजिस्टर",
        "login": "लॉगिन",
        "logout": "लॉगआउट",
        "submit": "जमा करें",
        "update": "अपडेट",
        "delete": "हटाएँ",
        "approve": "स्वीकृत करें",
        "reject": "अस्वीकार करें",
        "pending": "लंबित",
        "approved": "स्वीकृत",
        "verified": "सत्यापित",
        "yes": "हाँ",
        "no": "नहीं",
        "close": "बंद करें",
        "new": "नया",
        "details": "विवरण",
        "call": "कॉल",
        "book": "बुक करें",
        "pay": "भुगतान",
    },
    "ml": {
        "home": "ഹോം",
        "dashboard": "ഡാഷ്ബോർഡ്",
        "user": "ഉപയോക്താവ്",
        "provider": "പ്രൊവൈഡർ",
        "admin": "അഡ്മിൻ",
        "service": "സേവനം",
        "services": "സേവനങ്ങൾ",
        "booking": "ബുക്കിംഗ്",
        "bookings": "ബുക്കിംഗുകൾ",
        "rental": "വാടക",
        "rentals": "വാടകകൾ",
        "transport": "ഗതാഗതം",
        "emergency": "അടിയന്തിരം",
        "complaint": "പരാതി",
        "complaints": "പരാതികൾ",
        "payment": "പേയ്മെന്റ്",
        "payments": "പേയ്മെന്റുകൾ",
        "category": "വിഭാഗം",
        "categories": "വിഭാഗങ്ങൾ",
        "location": "സ്ഥലം",
        "phone": "ഫോൺ",
        "email": "ഇമെയിൽ",
        "password": "പാസ്‌വേഡ്",
        "status": "സ്ഥിതി",
        "rating": "റേറ്റിംഗ്",
        "trust": "വിശ്വാസം",
        "score": "സ്കോർ",
        "search": "തിരയുക",
        "register": "രജിസ്റ്റർ",
        "login": "ലോഗിൻ",
        "logout": "ലോഗ്ഔട്ട്",
        "submit": "സമർപ്പിക്കുക",
        "update": "അപ്‌ഡേറ്റ്",
        "delete": "ഇല്ലാതാക്കുക",
        "approve": "അംഗീകരിക്കുക",
        "reject": "നിരസിക്കുക",
        "pending": "കാത്തിരിക്കുന്നു",
        "approved": "അംഗീകരിച്ചു",
        "verified": "സ്ഥിരീകരിച്ചു",
        "yes": "അതെ",
        "no": "ഇല്ല",
        "close": "അടയ്ക്കുക",
        "new": "പുതിയത്",
        "details": "വിശദാംശങ്ങൾ",
        "call": "വിളിക്കുക",
        "book": "ബുക്ക് ചെയ്യുക",
        "pay": "പണം അടയ്ക്കുക",
    },
    "ta": {
        "home": "முகப்பு",
        "dashboard": "டாஷ்போர்டு",
        "user": "பயனர்",
        "provider": "வழங்குநர்",
        "admin": "அட்மின்",
        "service": "சேவை",
        "services": "சேவைகள்",
        "booking": "முன்பதிவு",
        "bookings": "முன்பதிவுகள்",
        "rental": "வாடகை",
        "rentals": "வாடகைகள்",
        "transport": "போக்குவரத்து",
        "emergency": "அவசரம்",
        "complaint": "புகார்",
        "complaints": "புகார்கள்",
        "payment": "கட்டணம்",
        "payments": "கட்டணங்கள்",
        "category": "வகை",
        "categories": "வகைகள்",
        "location": "இடம்",
        "phone": "தொலைபேசி",
        "email": "மின்னஞ்சல்",
        "password": "கடவுச்சொல்",
        "status": "நிலை",
        "rating": "மதிப்பீடு",
        "trust": "நம்பிக்கை",
        "score": "மதிப்பெண்",
        "search": "தேடு",
        "register": "பதிவு",
        "login": "உள்நுழை",
        "logout": "வெளியேறு",
        "submit": "சமர்ப்பி",
        "update": "புதுப்பி",
        "delete": "நீக்கு",
        "approve": "அங்கீகரி",
        "reject": "நிராகரி",
        "pending": "நிலுவை",
        "approved": "அங்கீகரிக்கப்பட்ட",
        "verified": "சரிபார்க்கப்பட்ட",
        "yes": "ஆம்",
        "no": "இல்லை",
        "close": "மூடு",
        "new": "புதிய",
        "details": "விவரங்கள்",
        "call": "அழை",
        "book": "பதிவு",
        "pay": "செலுத்து",
    },
    "es": {
        "home": "inicio",
        "dashboard": "panel",
        "user": "usuario",
        "provider": "proveedor",
        "admin": "admin",
        "service": "servicio",
        "services": "servicios",
        "booking": "reserva",
        "bookings": "reservas",
        "rental": "alquiler",
        "rentals": "alquileres",
        "transport": "transporte",
        "emergency": "emergencia",
        "complaint": "queja",
        "complaints": "quejas",
        "payment": "pago",
        "payments": "pagos",
        "category": "categoría",
        "categories": "categorías",
        "location": "ubicación",
        "phone": "teléfono",
        "email": "correo",
        "password": "contraseña",
        "status": "estado",
        "rating": "calificación",
        "trust": "confianza",
        "score": "puntaje",
        "search": "buscar",
        "register": "registrar",
        "login": "iniciar sesión",
        "logout": "cerrar sesión",
        "submit": "enviar",
        "update": "actualizar",
        "delete": "eliminar",
        "approve": "aprobar",
        "reject": "rechazar",
        "pending": "pendiente",
        "approved": "aprobado",
        "verified": "verificado",
        "yes": "sí",
        "no": "no",
        "close": "cerrar",
        "new": "nuevo",
        "details": "detalles",
        "call": "llamar",
        "book": "reservar",
        "pay": "pagar",
    },
}

UI_PHRASE_TRANSLATIONS.update(
    {
        "kn": {
            "Book a Ride": "ರೈಡ್ ಬುಕ್ ಮಾಡಿ",
            "Find Nearby Drivers": "ಹತ್ತಿರದ ಡ್ರೈವರ್‌ಗಳನ್ನು ಹುಡುಕಿ",
            "My Location": "ನನ್ನ ಸ್ಥಳ",
            "No providers found": "ಯಾವುದೇ ಪೂರೈಕೆದಾರರು ಕಂಡುಬಂದಿಲ್ಲ",
            "Search": "ಹುಡುಕಿ",
            "Call": "ಕರೆ",
            "Call Now": "ಈಗ ಕರೆ ಮಾಡಿ",
            "Book": "ಬುಕ್ ಮಾಡಿ",
            "Pay": "ಪಾವತಿಸಿ",
            "Pay Now": "ಈಗ ಪಾವತಿಸಿ",
            "Submit": "ಸಲ್ಲಿಸಿ",
            "Close": "ಮುಚ್ಚಿ",
            "Pending": "ಬಾಕಿ",
            "Approved": "ಅನುಮೋದಿತ",
            "Verified": "ದೃಢೀಕರಿಸಲಾಗಿದೆ",
        },
        "te": {
            "Book a Ride": "రైడ్ బుక్ చేయండి",
            "Find Nearby Drivers": "సమీప డ్రైవర్లను కనుగొనండి",
            "My Location": "నా స్థానం",
            "No providers found": "ప్రొవైడర్లు కనబడలేదు",
            "Search": "శోధించండి",
            "Call": "కాల్",
            "Call Now": "ఇప్పుడే కాల్ చేయండి",
            "Book": "బుక్ చేయండి",
            "Pay": "చెల్లించండి",
            "Pay Now": "ఇప్పుడే చెల్లించండి",
            "Submit": "సమర్పించండి",
            "Close": "మూసివేయండి",
            "Pending": "పెండింగ్",
            "Approved": "ఆమోదించబడింది",
            "Verified": "ధృవీకరించబడింది",
        },
        "bn": {
            "Book a Ride": "রাইড বুক করুন",
            "Find Nearby Drivers": "কাছাকাছি ড্রাইভার খুঁজুন",
            "My Location": "আমার অবস্থান",
            "No providers found": "কোনও প্রোভাইডার পাওয়া যায়নি",
            "Search": "খুঁজুন",
            "Call": "কল",
            "Call Now": "এখনই কল করুন",
            "Book": "বুক করুন",
            "Pay": "পে করুন",
            "Pay Now": "এখনই পে করুন",
            "Submit": "জমা দিন",
            "Close": "বন্ধ করুন",
            "Pending": "মুলতুবি",
            "Approved": "অনুমোদিত",
            "Verified": "যাচাইকৃত",
        },
        "mr": {
            "Book a Ride": "राईड बुक करा",
            "Find Nearby Drivers": "जवळचे ड्रायव्हर शोधा",
            "My Location": "माझे स्थान",
            "No providers found": "कोणतेही प्रदाते सापडले नाहीत",
            "Search": "शोधा",
            "Call": "कॉल",
            "Call Now": "आता कॉल करा",
            "Book": "बुक करा",
            "Pay": "पे करा",
            "Pay Now": "आता पे करा",
            "Submit": "सबमिट करा",
            "Close": "बंद करा",
            "Pending": "प्रलंबित",
            "Approved": "मंजूर",
            "Verified": "सत्यापित",
        },
        "gu": {
            "Book a Ride": "રાઇડ બુક કરો",
            "Find Nearby Drivers": "નજીકના ડ્રાઈવરો શોધો",
            "My Location": "મારું સ્થાન",
            "No providers found": "કોઈ પ્રોવાઇડર મળ્યા નથી",
            "Search": "શોધો",
            "Call": "કૉલ",
            "Call Now": "હવે કૉલ કરો",
            "Book": "બુક કરો",
            "Pay": "ચુકવો",
            "Pay Now": "હવે ચૂકવો",
            "Submit": "સબમિટ કરો",
            "Close": "બંધ કરો",
            "Pending": "બાકી",
            "Approved": "મંજૂર",
            "Verified": "ચકાસેલ",
        },
        "pa": {
            "Book a Ride": "ਰਾਈਡ ਬੁੱਕ ਕਰੋ",
            "Find Nearby Drivers": "ਨਜ਼ਦੀਕੀ ਡਰਾਈਵਰ ਲੱਭੋ",
            "My Location": "ਮੇਰੀ ਲੋਕੇਸ਼ਨ",
            "No providers found": "ਕੋਈ ਪ੍ਰੋਵਾਈਡਰ ਨਹੀਂ ਮਿਲੇ",
            "Search": "ਖੋਜੋ",
            "Call": "ਕਾਲ",
            "Call Now": "ਹੁਣੇ ਕਾਲ ਕਰੋ",
            "Book": "ਬੁੱਕ ਕਰੋ",
            "Pay": "ਭੁਗਤਾਨ ਕਰੋ",
            "Pay Now": "ਹੁਣੇ ਭੁਗਤਾਨ ਕਰੋ",
            "Submit": "ਸਬਮਿਟ ਕਰੋ",
            "Close": "ਬੰਦ ਕਰੋ",
            "Pending": "ਬਕਾਇਆ",
            "Approved": "ਮਨਜ਼ੂਰ",
            "Verified": "ਪ੍ਰਮਾਣਿਤ",
        },
        "or": {
            "Book a Ride": "ରାଇଡ୍ ବୁକ୍ କରନ୍ତୁ",
            "Find Nearby Drivers": "ନିକଟର ଡ୍ରାଇଭର ଖୋଜନ୍ତୁ",
            "My Location": "ମୋ ଅବସ୍ଥାନ",
            "No providers found": "କୌଣସି ପ୍ରୋଭାଇଡର ମିଳିଲା ନାହିଁ",
            "Search": "ଖୋଜନ୍ତୁ",
            "Call": "କଲ୍",
            "Call Now": "ଏବେ କଲ୍ କରନ୍ତୁ",
            "Book": "ବୁକ୍ କରନ୍ତୁ",
            "Pay": "ପେ କରନ୍ତୁ",
            "Pay Now": "ଏବେ ପେ କରନ୍ତୁ",
            "Submit": "ଦାଖଲ କରନ୍ତୁ",
            "Close": "ବନ୍ଦ କରନ୍ତୁ",
            "Pending": "ବକେୟା",
            "Approved": "ଅନୁମୋଦିତ",
            "Verified": "ସତ୍ୟାପିତ",
        },
    }
)

UI_TOKEN_TRANSLATIONS.update(
    {
        "kn": {
            "home": "ಮುಖಪುಟ",
            "dashboard": "ಡ್ಯಾಶ್‌ಬೋರ್ಡ್",
            "user": "ಬಳಕೆದಾರ",
            "provider": "ಪೂರೈಕೆದಾರ",
            "admin": "ನಿರ್ವಾಹಕ",
            "service": "ಸೇವೆ",
            "services": "ಸೇವೆಗಳು",
            "booking": "ಬುಕ್ಕಿಂಗ್",
            "bookings": "ಬುಕ್ಕಿಂಗ್‌ಗಳು",
            "rental": "ಬಾಡಿಗೆ",
            "rentals": "ಬಾಡಿಗೆಗಳು",
            "transport": "ಸಾರಿಗೆ",
            "emergency": "ತುರ್ತು",
            "complaint": "ದೂರು",
            "payment": "ಪಾವತಿ",
            "category": "ವರ್ಗ",
            "location": "ಸ್ಥಳ",
            "phone": "ಫೋನ್",
            "email": "ಇಮೇಲ್",
            "password": "ಪಾಸ್ವರ್ಡ್",
            "status": "ಸ್ಥಿತಿ",
            "rating": "ರೇಟಿಂಗ್",
            "trust": "ವಿಶ್ವಾಸ",
            "score": "ಅಂಕ",
            "search": "ಹುಡುಕಿ",
            "register": "ನೋಂದಣಿ",
            "login": "ಲಾಗಿನ್",
            "logout": "ಲಾಗ್‌ಔಟ್",
            "submit": "ಸಲ್ಲಿಸಿ",
            "update": "ನವೀಕರಿಸಿ",
            "delete": "ಅಳಿಸಿ",
            "approve": "ಅನುಮೋದಿಸಿ",
            "reject": "ತಿರಸ್ಕರಿಸಿ",
            "pending": "ಬಾಕಿ",
            "approved": "ಅನುಮೋದಿತ",
            "verified": "ದೃಢೀಕರಿಸಲಾಗಿದೆ",
            "details": "ವಿವರಗಳು",
            "call": "ಕರೆ",
            "book": "ಬುಕ್",
            "pay": "ಪಾವತಿಸಿ",
        },
        "te": {
            "home": "హోమ్",
            "dashboard": "డ్యాష్‌బోర్డ్",
            "user": "యూజర్",
            "provider": "ప్రొవైడర్",
            "admin": "అడ్మిన్",
            "service": "సేవ",
            "services": "సేవలు",
            "booking": "బుకింగ్",
            "bookings": "బుకింగ్స్",
            "rental": "అద్దె",
            "rentals": "అద్దెలు",
            "transport": "రవాణా",
            "emergency": "అత్యవసరం",
            "complaint": "ఫిర్యాదు",
            "payment": "చెల్లింపు",
            "category": "వర్గం",
            "location": "ప్రాంతం",
            "phone": "ఫోన్",
            "email": "ఇమెయిల్",
            "password": "పాస్‌వర్డ్",
            "status": "స్థితి",
            "rating": "రేటింగ్",
            "trust": "నమ్మకం",
            "score": "స్కోర్",
            "search": "శోధించండి",
            "register": "నమోదు",
            "login": "లాగిన్",
            "logout": "లాగౌట్",
            "submit": "సమర్పించండి",
            "update": "నవీకరించండి",
            "delete": "తొలగించండి",
            "approve": "ఆమోదించండి",
            "reject": "తిరస్కరించండి",
            "pending": "పెండింగ్",
            "approved": "ఆమోదించబడింది",
            "verified": "ధృవీకరించబడింది",
            "details": "వివరాలు",
            "call": "కాల్",
            "book": "బుక్",
            "pay": "చెల్లించండి",
        },
        "bn": {
            "home": "হোম",
            "dashboard": "ড্যাশবোর্ড",
            "user": "ইউজার",
            "provider": "প্রোভাইডার",
            "admin": "অ্যাডমিন",
            "service": "সেবা",
            "services": "সেবাসমূহ",
            "booking": "বুকিং",
            "bookings": "বুকিংসমূহ",
            "rental": "ভাড়া",
            "rentals": "ভাড়াসমূহ",
            "transport": "পরিবহন",
            "emergency": "জরুরি",
            "complaint": "অভিযোগ",
            "payment": "পেমেন্ট",
            "category": "ক্যাটাগরি",
            "location": "লোকেশন",
            "phone": "ফোন",
            "email": "ইমেইল",
            "password": "পাসওয়ার্ড",
            "status": "স্ট্যাটাস",
            "search": "খুঁজুন",
            "register": "রেজিস্টার",
            "login": "লগইন",
            "logout": "লগআউট",
            "submit": "জমা দিন",
            "details": "বিস্তারিত",
            "call": "কল",
            "book": "বুক",
            "pay": "পে",
        },
        "mr": {
            "home": "मुख्यपृष्ठ",
            "dashboard": "डॅशबोर्ड",
            "user": "वापरकर्ता",
            "provider": "प्रदाता",
            "admin": "अॅडमिन",
            "service": "सेवा",
            "services": "सेवा",
            "booking": "बुकिंग",
            "bookings": "बुकिंग्स",
            "rental": "भाडे",
            "rentals": "भाडे",
            "transport": "वाहतूक",
            "emergency": "आपत्कालीन",
            "complaint": "तक्रार",
            "payment": "पेमेंट",
            "category": "श्रेणी",
            "location": "ठिकाण",
            "phone": "फोन",
            "email": "ईमेल",
            "password": "पासवर्ड",
            "status": "स्थिती",
            "search": "शोधा",
            "register": "नोंदणी",
            "login": "लॉगिन",
            "logout": "लॉगआउट",
            "submit": "सबमिट",
            "details": "तपशील",
            "call": "कॉल",
            "book": "बुक",
            "pay": "पे",
        },
        "gu": {
            "home": "હોમ",
            "dashboard": "ડેશબોર્ડ",
            "user": "વપરાશકર્તા",
            "provider": "પ્રોવાઇડર",
            "admin": "એડમિન",
            "service": "સેવા",
            "services": "સેવાઓ",
            "booking": "બુકિંગ",
            "bookings": "બુકિંગ્સ",
            "rental": "ભાડે",
            "rentals": "ભાડે",
            "transport": "પરિવહન",
            "emergency": "આપત્તિ",
            "complaint": "ફરિયાદ",
            "payment": "ચુકવણી",
            "category": "વર્ગ",
            "location": "સ્થાન",
            "phone": "ફોન",
            "email": "ઈમેઈલ",
            "password": "પાસવર્ડ",
            "status": "સ્થિતિ",
            "search": "શોધો",
            "register": "નોંધણી",
            "login": "લોગિન",
            "logout": "લોગઆઉટ",
            "submit": "સબમિટ",
            "details": "વિગતો",
            "call": "કૉલ",
            "book": "બુક",
            "pay": "ચુકવો",
        },
        "pa": {
            "home": "ਘਰ",
            "dashboard": "ਡੈਸ਼ਬੋਰਡ",
            "user": "ਯੂਜ਼ਰ",
            "provider": "ਪ੍ਰੋਵਾਈਡਰ",
            "admin": "ਐਡਮਿਨ",
            "service": "ਸੇਵਾ",
            "services": "ਸੇਵਾਵਾਂ",
            "booking": "ਬੁਕਿੰਗ",
            "bookings": "ਬੁਕਿੰਗਾਂ",
            "rental": "ਕਿਰਾਇਆ",
            "rentals": "ਕਿਰਾਏ",
            "transport": "ਆਵਾਜਾਈ",
            "emergency": "ਐਮਰਜੈਂਸੀ",
            "complaint": "ਸ਼ਿਕਾਇਤ",
            "payment": "ਭੁਗਤਾਨ",
            "category": "ਸ਼੍ਰੇਣੀ",
            "location": "ਸਥਾਨ",
            "phone": "ਫੋਨ",
            "email": "ਈਮੇਲ",
            "password": "ਪਾਸਵਰਡ",
            "status": "ਸਥਿਤੀ",
            "search": "ਖੋਜੋ",
            "register": "ਰਜਿਸਟਰ",
            "login": "ਲੌਗਿਨ",
            "logout": "ਲੌਗਆਉਟ",
            "submit": "ਸਬਮਿਟ",
            "details": "ਵੇਰਵਾ",
            "call": "ਕਾਲ",
            "book": "ਬੁੱਕ",
            "pay": "ਭੁਗਤਾਨ",
        },
        "or": {
            "home": "ମୁଖ୍ୟପୃଷ୍ଠା",
            "dashboard": "ଡାଶବୋର୍ଡ",
            "user": "ଉପଯୋଗକର୍ତ୍ତା",
            "provider": "ପ୍ରୋଭାଇଡର",
            "admin": "ଏଡମିନ",
            "service": "ସେବା",
            "services": "ସେବାଗୁଡ଼ିକ",
            "booking": "ବୁକିଂ",
            "bookings": "ବୁକିଂଗୁଡ଼ିକ",
            "rental": "ଭଡା",
            "rentals": "ଭଡା",
            "transport": "ପରିବହନ",
            "emergency": "ଜରୁରୀ",
            "complaint": "ଅଭିଯୋଗ",
            "payment": "ପେମେଣ୍ଟ",
            "category": "ଶ୍ରେଣୀ",
            "location": "ସ୍ଥାନ",
            "phone": "ଫୋନ",
            "email": "ଇମେଲ",
            "password": "ପାସୱାର୍ଡ",
            "status": "ସ୍ଥିତି",
            "search": "ଖୋଜନ୍ତୁ",
            "register": "ନିବନ୍ଧନ",
            "login": "ଲଗଇନ",
            "logout": "ଲଗଆଉଟ",
            "submit": "ଦାଖଲ",
            "details": "ବିବରଣୀ",
            "call": "କଲ୍",
            "book": "ବୁକ୍",
            "pay": "ପେ",
        },
    }
)


def translate_ui_text(text):
    """Translate generic UI text and flash messages with phrase+token fallback."""
    if not isinstance(text, str):
        return text

    language = get_language()
    if language == "en":
        return text

    phrase_map = UI_PHRASE_TRANSLATIONS.get(language, {})
    if text in phrase_map:
        return phrase_map[text]

    token_map = UI_TOKEN_TRANSLATIONS.get(language, {})
    if not token_map:
        return text

    def _replace_token(match):
        word = match.group(0)
        return token_map.get(word.lower(), word)

    return re.sub(r"[A-Za-z]+(?:'[A-Za-z]+)?", _replace_token, text)


TRANSLATION_API_ENDPOINTS = [
    os.getenv("HELPHUB_TRANSLATE_URL", "https://translate.argosopentech.com/translate"),
    "https://libretranslate.com/translate",
]

TRANSLATION_CODE_MAP = {
    "en": "en",
    "ml": "ml",
    "hi": "hi",
    "kn": "kn",
    "ta": "ta",
    "te": "te",
    "bn": "bn",
    "mr": "mr",
    "gu": "gu",
    "pa": "pa",
    "or": "or",
}

TRANSLATION_CACHE = {}


def should_machine_translate(text):
    """Return True when text is suitable for machine translation."""
    if not isinstance(text, str):
        return False
    cleaned = text.strip()
    if not cleaned:
        return False
    if len(cleaned) > 280:
        return False
    if "@" in cleaned:
        return False
    if re.fullmatch(r"[0-9\s\-–—_.,:/%()]+", cleaned):
        return False
    return bool(re.search(r"[A-Za-z]", cleaned))


def machine_translate_text(text, language):
    """Translate text using external service with in-memory cache and safe fallback."""
    if language == "en":
        return text

    target = TRANSLATION_CODE_MAP.get(language)
    if not target or not should_machine_translate(text):
        return text

    cache_key = (language, text)
    if cache_key in TRANSLATION_CACHE:
        return TRANSLATION_CACHE[cache_key]

    for endpoint in TRANSLATION_API_ENDPOINTS:
        payload = {
            "q": text,
            "source": "en",
            "target": target,
            "format": "text",
        }
        body = json.dumps(payload).encode("utf-8")
        http_request = urllib_request.Request(
            endpoint,
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urllib_request.urlopen(http_request, timeout=4.0) as response:
                raw = response.read().decode("utf-8")
                data = json.loads(raw)
                translated = data.get("translatedText")
                if isinstance(translated, str) and translated.strip():
                    TRANSLATION_CACHE[cache_key] = translated
                    return translated
        except (URLError, HTTPError, TimeoutError, ValueError):
            continue

    return text


UI_PHRASE_TRANSLATIONS.update(
    {
        "hi": {
            "Find Local Service Providers": "स्थानीय सेवा प्रदाताओं को खोजें",
            "Search approved providers by category and location.": "श्रेणी और स्थान के अनुसार स्वीकृत प्रदाताओं को खोजें।",
            "Module": "मॉड्यूल",
            "All modules": "सभी मॉड्यूल",
            "Household": "घरेलू",
            "Rural": "ग्रामीण",
            "Service Bookings": "सेवा बुकिंग्स",
            "Rental Bookings": "रेंटल बुकिंग्स",
            "New Complaint": "नई शिकायत",
            "Provider Dashboard": "प्रोवाइडर डैशबोर्ड",
            "User Dashboard": "यूज़र डैशबोर्ड",
            "Admin Panel": "एडमिन पैनल",
            "Payment": "भुगतान",
            "Submit Complaint": "शिकायत दर्ज करें",
            "Emergency & Public Services": "आपातकालीन और सार्वजनिक सेवाएँ",
            "Vehicle & Equipment Rentals": "वाहन और उपकरण किराया",
            "Book Rental": "रेंटल बुक करें",
            "Confirm Rental Booking": "रेंटल बुकिंग की पुष्टि करें",
            "Book Service": "सेवा बुक करें",
            "Back to Services": "सेवाओं पर वापस जाएँ",
            "Contact Options": "संपर्क विकल्प",
            "Recent Reviews": "हाल की समीक्षाएँ",
            "Update Profile": "प्रोफाइल अपडेट करें",
            "Incoming Bookings": "आने वाली बुकिंग्स",
            "Add Service Category": "सेवा श्रेणी जोड़ें",
            "Worker Verification": "वर्कर सत्यापन",
            "Recent Bookings": "हाल की बुकिंग्स",
            "No provider profiles found.": "कोई प्रदाता प्रोफाइल नहीं मिला।",
            "No bookings yet.": "अभी तक कोई बुकिंग नहीं।",
            "No service bookings yet.": "अभी तक कोई सेवा बुकिंग नहीं।",
            "No rental bookings yet.": "अभी तक कोई रेंटल बुकिंग नहीं।",
            "No complaints submitted.": "कोई शिकायत दर्ज नहीं की गई।",
        },
        "ml": {
            "Find Local Service Providers": "പ്രാദേശിക സേവനദാതാക്കളെ കണ്ടെത്തുക",
            "Search approved providers by category and location.": "വിഭാഗവും സ്ഥലവും അടിസ്ഥാനമാക്കി അംഗീകൃത സേവനദാതാക്കളെ തിരയുക.",
            "Module": "മോഡ്യൂൾ",
            "All modules": "എല്ലാ മോഡ്യൂളുകളും",
            "Household": "ഗൃഹം",
            "Rural": "ഗ്രാമീണം",
            "Service Bookings": "സേവന ബുക്കിംഗുകൾ",
            "Rental Bookings": "വാടക ബുക്കിംഗുകൾ",
            "New Complaint": "പുതിയ പരാതി",
            "Provider Dashboard": "പ്രൊവൈഡർ ഡാഷ്ബോർഡ്",
            "User Dashboard": "ഉപയോക്തൃ ഡാഷ്ബോർഡ്",
            "Admin Panel": "അഡ്മിൻ പാനൽ",
            "Payment": "പേയ്മെന്റ്",
            "Submit Complaint": "പരാതി സമർപ്പിക്കുക",
            "Emergency & Public Services": "അടിയന്തരവും പൊതുസേവനങ്ങളും",
            "Vehicle & Equipment Rentals": "വാഹനവും ഉപകരണ വാടകയും",
            "Book Rental": "വാടക ബുക്ക് ചെയ്യുക",
            "Confirm Rental Booking": "വാടക ബുക്കിംഗ് സ്ഥിരീകരിക്കുക",
            "Book Service": "സേവനം ബുക്ക് ചെയ്യുക",
            "Back to Services": "സേവനങ്ങളിലേക്ക് മടങ്ങുക",
            "Contact Options": "ബന്ധപ്പെടാനുള്ള മാർഗങ്ങൾ",
            "Recent Reviews": "സമീപകാല അവലോകനങ്ങൾ",
            "Update Profile": "പ്രൊഫൈൽ അപ്‌ഡേറ്റ് ചെയ്യുക",
            "Incoming Bookings": "വരുന്ന ബുക്കിംഗുകൾ",
            "Add Service Category": "സേവന വിഭാഗം ചേർക്കുക",
            "Worker Verification": "പ്രവർത്തക സ്ഥിരീകരണം",
            "Recent Bookings": "സമീപകാല ബുക്കിംഗുകൾ",
            "No provider profiles found.": "പ്രൊവൈഡർ പ്രൊഫൈലുകൾ കണ്ടെത്താനായില്ല.",
            "No bookings yet.": "ഇനിയും ബുക്കിംഗുകളില്ല.",
            "No service bookings yet.": "സേവന ബുക്കിംഗുകളൊന്നുമില്ല.",
            "No rental bookings yet.": "വാടക ബുക്കിംഗുകളൊന്നുമില്ല.",
            "No complaints submitted.": "പരാതികൾ സമർപ്പിച്ചിട്ടില്ല.",
        },
        "kn": {
            "Find Local Service Providers": "ಸ್ಥಳೀಯ ಸೇವಾ ಪೂರೈಕೆದಾರರನ್ನು ಹುಡುಕಿ",
            "Search approved providers by category and location.": "ವರ್ಗ ಮತ್ತು ಸ್ಥಳದ ಮೂಲಕ ಅನುಮೋದಿತ ಪೂರೈಕೆದಾರರನ್ನು ಹುಡುಕಿ.",
            "Module": "ಮಾಡ್ಯೂಲ್",
            "All modules": "ಎಲ್ಲಾ ಮಾಡ್ಯೂಲ್‌ಗಳು",
            "Household": "ಗೃಹ",
            "Rural": "ಗ್ರಾಮೀಣ",
            "Service Bookings": "ಸೇವಾ ಬುಕ್ಕಿಂಗ್‌ಗಳು",
            "Rental Bookings": "ಬಾಡಿಗೆ ಬುಕ್ಕಿಂಗ್‌ಗಳು",
            "New Complaint": "ಹೊಸ ದೂರು",
            "Provider Dashboard": "ಪೂರೈಕೆದಾರ ಡ್ಯಾಶ್‌ಬೋರ್ಡ್",
            "User Dashboard": "ಬಳಕೆದಾರ ಡ್ಯಾಶ್‌ಬೋರ್ಡ್",
            "Admin Panel": "ನಿರ್ವಹಣಾ ಫಲಕ",
            "Payment": "ಪಾವತಿ",
            "Submit Complaint": "ದೂರು ಸಲ್ಲಿಸಿ",
            "Emergency & Public Services": "ತುರ್ತು ಮತ್ತು ಸಾರ್ವಜನಿಕ ಸೇವೆಗಳು",
            "Vehicle & Equipment Rentals": "ವಾಹನ ಮತ್ತು ಉಪಕರಣ ಬಾಡಿಗೆ",
            "Book Rental": "ಬಾಡಿಗೆ ಬುಕ್ ಮಾಡಿ",
            "Confirm Rental Booking": "ಬಾಡಿಗೆ ಬುಕ್ಕಿಂಗ್ ದೃಢೀಕರಿಸಿ",
            "Book Service": "ಸೇವೆ ಬುಕ್ ಮಾಡಿ",
            "Back to Services": "ಸೇವೆಗಳಿಗೆ ಹಿಂದಿರುಗಿ",
            "Contact Options": "ಸಂಪರ್ಕ ಆಯ್ಕೆಗಳು",
            "Recent Reviews": "ಇತ್ತೀಚಿನ ವಿಮರ್ಶೆಗಳು",
            "Update Profile": "ಪ್ರೊಫೈಲ್ ನವೀಕರಿಸಿ",
            "Incoming Bookings": "ಬರುವ ಬುಕ್ಕಿಂಗ್‌ಗಳು",
            "Add Service Category": "ಸೇವಾ ವರ್ಗ ಸೇರಿಸಿ",
            "Worker Verification": "ಕಾರ್ಮಿಕ ಪರಿಶೀಲನೆ",
            "Recent Bookings": "ಇತ್ತೀಚಿನ ಬುಕ್ಕಿಂಗ್‌ಗಳು",
            "No provider profiles found.": "ಯಾವುದೇ ಪೂರೈಕೆದಾರ ಪ್ರೊಫೈಲ್ ಕಂಡುಬಂದಿಲ್ಲ.",
            "No bookings yet.": "ಇನ್ನೂ ಯಾವುದೇ ಬುಕ್ಕಿಂಗ್‌ಗಳಿಲ್ಲ.",
            "No service bookings yet.": "ಇನ್ನೂ ಸೇವಾ ಬುಕ್ಕಿಂಗ್‌ಗಳಿಲ್ಲ.",
            "No rental bookings yet.": "ಇನ್ನೂ ಬಾಡಿಗೆ ಬುಕ್ಕಿಂಗ್‌ಗಳಿಲ್ಲ.",
            "No complaints submitted.": "ಯಾವುದೇ ದೂರುಗಳು ಸಲ್ಲಿಸಲಾಗಿಲ್ಲ.",
        },
        "ta": {
            "Find Local Service Providers": "உள்ளூர் சேவை வழங்குநர்களைக் கண்டுபிடிக்கவும்",
            "Search approved providers by category and location.": "வகை மற்றும் இடம் அடிப்படையில் அங்கீகரிக்கப்பட்ட வழங்குநர்களை தேடுங்கள்.",
            "Module": "தொகுதி",
            "All modules": "அனைத்து தொகுதிகள்",
            "Household": "வீட்டு",
            "Rural": "கிராமப்புற",
            "Service Bookings": "சேவை முன்பதிவுகள்",
            "Rental Bookings": "வாடகை முன்பதிவுகள்",
            "New Complaint": "புதிய புகார்",
            "Provider Dashboard": "வழங்குநர் டாஷ்போர்டு",
            "User Dashboard": "பயனர் டாஷ்போர்டு",
            "Admin Panel": "அட்மின் பேனல்",
            "Payment": "கட்டணம்",
            "Submit Complaint": "புகார் சமர்ப்பிக்கவும்",
            "Emergency & Public Services": "அவசர மற்றும் பொது சேவைகள்",
            "Vehicle & Equipment Rentals": "வாகன மற்றும் உபகரண வாடகை",
            "Book Rental": "வாடகை பதிவு",
            "Confirm Rental Booking": "வாடகை முன்பதிவை உறுதிப்படுத்து",
            "Book Service": "சேவை பதிவு",
            "Back to Services": "சேவைகளுக்கு திரும்பு",
            "Contact Options": "தொடர்பு விருப்பங்கள்",
            "Recent Reviews": "சமீபத்திய விமர்சனங்கள்",
            "Update Profile": "சுயவிவரம் புதுப்பிக்கவும்",
            "Incoming Bookings": "வரும் முன்பதிவுகள்",
            "Add Service Category": "சேவை வகை சேர்க்கவும்",
            "Worker Verification": "பணியாளர் சரிபார்ப்பு",
            "Recent Bookings": "சமீபத்திய முன்பதிவுகள்",
            "No provider profiles found.": "வழங்குநர் சுயவிவரங்கள் எதுவும் கிடைக்கவில்லை.",
            "No bookings yet.": "இன்னும் முன்பதிவுகள் இல்லை.",
            "No service bookings yet.": "இன்னும் சேவை முன்பதிவுகள் இல்லை.",
            "No rental bookings yet.": "இன்னும் வாடகை முன்பதிவுகள் இல்லை.",
            "No complaints submitted.": "புகார்கள் சமர்ப்பிக்கப்படவில்லை.",
        },
        "te": {
            "Find Local Service Providers": "స్థానిక సేవా ప్రొవైడర్లను కనుగొనండి",
            "Search approved providers by category and location.": "కేటగిరీ మరియు ప్రాంతం ద్వారా ఆమోదించబడిన ప్రొవైడర్లను శోధించండి.",
            "Module": "మాడ్యూల్",
            "All modules": "అన్ని మాడ్యూల్స్",
            "Household": "ఇంటి సేవలు",
            "Rural": "గ్రామీణ",
            "Service Bookings": "సేవ బుకింగ్స్",
            "Rental Bookings": "అద్దె బుకింగ్స్",
            "New Complaint": "కొత్త ఫిర్యాదు",
            "Provider Dashboard": "ప్రొవైడర్ డ్యాష్‌బోర్డ్",
            "User Dashboard": "యూజర్ డ్యాష్‌బోర్డ్",
            "Admin Panel": "అడ్మిన్ ప్యానెల్",
            "Payment": "చెల్లింపు",
            "Submit Complaint": "ఫిర్యాదు సమర్పించండి",
            "Emergency & Public Services": "అత్యవసర మరియు ప్రజా సేవలు",
            "Vehicle & Equipment Rentals": "వాహన మరియు పరికర అద్దెలు",
            "Book Rental": "అద్దె బుక్ చేయండి",
            "Confirm Rental Booking": "అద్దె బుకింగ్ నిర్ధారించండి",
            "Book Service": "సేవ బుక్ చేయండి",
            "Back to Services": "సేవలకు తిరిగి వెళ్ళండి",
            "Contact Options": "సంప్రదింపు ఎంపికలు",
            "Recent Reviews": "ఇటీవలి సమీక్షలు",
            "Update Profile": "ప్రొఫైల్ నవీకరించండి",
            "Incoming Bookings": "వచ్చే బుకింగ్స్",
            "Add Service Category": "సేవ వర్గాన్ని జోడించండి",
            "Worker Verification": "కార్మిక ధృవీకరణ",
            "Recent Bookings": "ఇటీవలి బుకింగ్స్",
            "No provider profiles found.": "ప్రొవైడర్ ప్రొఫైల్స్ కనబడలేదు.",
            "No bookings yet.": "ఇంకా బుకింగ్స్ లేవు.",
            "No service bookings yet.": "ఇంకా సేవ బుకింగ్స్ లేవు.",
            "No rental bookings yet.": "ఇంకా అద్దె బుకింగ్స్ లేవు.",
            "No complaints submitted.": "ఫిర్యాదులు సమర్పించబడలేదు.",
        },
    }
)


# -----------------------------------------------------------------------------
# Utility functions
# -----------------------------------------------------------------------------
def save_upload(file_obj, sub_dir):
    """Save uploaded files into static/uploads and return relative path."""
    if not file_obj or not file_obj.filename:
        return None

    safe_name = f"{datetime.utcnow().strftime('%Y%m%d%H%M%S')}_{secure_filename(file_obj.filename)}"
    folder = os.path.join(app.config["UPLOAD_FOLDER"], sub_dir)
    os.makedirs(folder, exist_ok=True)
    file_path = os.path.join(folder, safe_name)
    file_obj.save(file_path)
    return f"uploads/{sub_dir}/{safe_name}"


def recalculate_provider_metrics(provider):
    """Recalculate rating and trust score from reviews/jobs/verification state."""
    review_count = len(provider.reviews)
    if review_count:
        avg_rating = sum(review.rating for review in provider.reviews) / review_count
    else:
        avg_rating = 0.0

    provider.rating = round(avg_rating, 2)
    provider.total_reviews = review_count

    completed_jobs = provider.completed_jobs or 0
    verified = bool(provider.verified)

    # Trust score formula (0-100):
    # 50% from rating, 30% from completed jobs, 20% from verification.
    rating_component = (provider.rating / 5.0) * 50
    job_component = min(completed_jobs, 20) / 20 * 30
    verification_component = 20 if verified else 0
    provider.trust_score = round(rating_component + job_component + verification_component, 1)


def get_default_service_charge(category_name=None, module_name=None):
    """Return a sensible default service charge for a provider."""
    category_defaults = {
        "House Help": 500.0,
        "Electrician": 700.0,
        "Plumber": 650.0,
        "Carpenter": 700.0,
        "Babysitter": 550.0,
        "Elderly Care": 800.0,
        "Coconut Tree Climber": 900.0,
        "Tree Cutting": 1200.0,
        "Well Cleaning": 1500.0,
        "Farm Labour": 700.0,
        "Tractor Services": 1800.0,
        "Auto Driver": 30.0,
        "Taxi": 45.0,
        "Bike Taxi": 20.0,
        "Goods Vehicle": 60.0,
    }
    module_defaults = {
        "household": 600.0,
        "rural": 1000.0,
        "transport": 35.0,
    }

    if category_name in category_defaults:
        return category_defaults[category_name]
    if module_name in module_defaults:
        return module_defaults[module_name]
    return 500.0


# -----------------------------------------------------------------------------
# Authentication and authorization helpers
# -----------------------------------------------------------------------------
def get_current_user():
    """Return the currently logged-in user based on session data."""
    user_id = session.get("user_id")
    if not user_id:
        return None
    return db.session.get(User, user_id)


@app.context_processor
def inject_current_user():
    """Make current_user available in every template."""
    return {
        "current_user": get_current_user(),
        "now": datetime.utcnow(),
        "tr": t,
        "tr_text": translate_ui_text,
        "current_language": get_language(),
        "supported_languages": SUPPORTED_LANGUAGES,
        "supported_language_icons": SUPPORTED_LANGUAGE_ICONS,
        "ui_phrase_map": UI_PHRASE_TRANSLATIONS.get(get_language(), {}),
        "ui_token_map": UI_TOKEN_TRANSLATIONS.get(get_language(), {}),
    }


def login_required(view_func):
    """Protect routes that require a logged-in account."""

    @wraps(view_func)
    def wrapper(*args, **kwargs):
        if not get_current_user():
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return view_func(*args, **kwargs)

    return wrapper


def role_required(*allowed_roles):
    """Protect routes that require a specific user role."""

    def decorator(view_func):
        @wraps(view_func)
        def wrapper(*args, **kwargs):
            user = get_current_user()
            if not user:
                flash("Please log in to continue.", "warning")
                return redirect(url_for("login"))
            if user.role not in allowed_roles:
                flash("You do not have permission to access that page.", "danger")
                return redirect(url_for("index"))
            return view_func(*args, **kwargs)

        return wrapper

    return decorator


def owner_or_admin_required(view_func):
    """Allow access only to admin or booking owner user."""

    @wraps(view_func)
    def wrapper(booking_id, *args, **kwargs):
        current_user = get_current_user()
        if not current_user:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))

        booking = db.session.get(Booking, booking_id)
        if not booking:
            flash("Booking not found.", "danger")
            return redirect(url_for("user_dashboard"))

        if current_user.role != "admin" and booking.user_id != current_user.id:
            flash("You are not authorized to access that booking.", "danger")
            return redirect(url_for("index"))

        return view_func(booking_id, *args, **kwargs)

    return wrapper


# -----------------------------------------------------------------------------
# Database initialization and dummy data
# -----------------------------------------------------------------------------
def seed_dummy_data():
    """Insert starter categories, accounts, providers, and a sample booking."""

    category_data = [
        ("House Help", "household", "House cleaning, cooking, and household support services."),
        ("Electrician", "household", "Repairs, fittings, and electrical maintenance."),
        ("Plumber", "household", "Pipe repairs, water connection, and fittings."),
        ("Carpenter", "household", "Furniture installation and wood work."),
        ("Babysitter", "household", "Child care support at home."),
        ("Elderly Care", "household", "Companion and support care for elders."),
        ("Coconut Tree Climber", "rural", "Tree climbing and coconut harvesting services."),
        ("Tree Cutting", "rural", "Safe tree cutting and debris cleanup."),
        ("Well Cleaning", "rural", "Well maintenance and cleaning services."),
        ("Farm Labour", "rural", "Seasonal agricultural labour services."),
        ("Tractor Services", "rural", "Tractor-assisted farm operations."),
        ("Auto Driver", "transport", "Local auto-rickshaw transport services."),
        ("Taxi", "transport", "On-demand taxi and city rides."),
        ("Bike Taxi", "transport", "Quick bike ride services."),
        ("Goods Vehicle", "transport", "Small goods transport services."),
    ]

    if ServiceCategory.query.count() == 0:
        for name, module, description in category_data:
            db.session.add(ServiceCategory(name=name, module=module, description=description))
        db.session.commit()

    if not User.query.filter_by(email="admin@helphub.local").first():
        admin_user = User(
            name="Admin",
            phone="9000000001",
            email="admin@helphub.local",
            password_hash=generate_password_hash("admin123"),
            role="admin",
            location="Kochi",
        )
        db.session.add(admin_user)

    if not User.query.filter_by(email="user@helphub.local").first():
        sample_user = User(
            name="Sample User",
            phone="9000000002",
            email="user@helphub.local",
            password_hash=generate_password_hash("user123"),
            role="user",
            location="Kochi",
        )
        db.session.add(sample_user)

    db.session.commit()

    category_map = {category.name: category for category in ServiceCategory.query.all()}

    provider_seed = [
        {
            "account_name": "Anita House Help",
            "account_email": "anita@helphub.local",
            "provider_name": "Anita Joseph",
            "phone": "9876543210",
            "location": "Kochi",
            "availability": "Available Today",
            "category": "House Help",
            "description": "Experienced in home cleaning, cooking assistance, and elder support.",
            "approved": True,
            "verified": True,
            "latitude": 9.9312,
            "longitude": 76.2673,
        },
        {
            "account_name": "Ravi Electrician",
            "account_email": "ravi@helphub.local",
            "provider_name": "Ravi Kumar",
            "phone": "9895012345",
            "location": "Thrissur",
            "availability": "Available in 2 hours",
            "category": "Electrician",
            "description": "Handles wiring, switchboard repairs, and appliance installation.",
            "approved": True,
            "verified": True,
            "latitude": 10.5276,
            "longitude": 76.2144,
        },
        {
            "account_name": "Suresh Plumber",
            "account_email": "suresh@helphub.local",
            "provider_name": "Suresh Babu",
            "phone": "9847123456",
            "location": "Kottayam",
            "availability": "Available Tomorrow",
            "category": "Plumber",
            "description": "Specialist in leak fixing, bathroom fittings, and drainage maintenance.",
            "approved": True,
            "verified": True,
            "latitude": 9.5916,
            "longitude": 76.5221,
        },
        {
            "account_name": "Manoj Cab",
            "account_email": "manoj@helphub.local",
            "provider_name": "Manoj Das",
            "phone": "9747001122",
            "location": "Kochi",
            "availability": "Available Now",
            "category": "Taxi",
            "description": "Airport pickup, city travel, and family trip cab services.",
            "approved": True,
            "verified": True,
            "latitude": 9.9387,
            "longitude": 76.2605,
            "vehicle_type": "Taxi",
            "vehicle_number": "KL 07 AB 1234",
        },
        {
            "account_name": "Biju Tree Climber",
            "account_email": "biju@helphub.local",
            "provider_name": "Biju Mathew",
            "phone": "9562500001",
            "location": "Alappuzha",
            "availability": "Available on weekends",
            "category": "Coconut Tree Climber",
            "description": "Safe coconut tree climbing, harvesting, and tree cleaning service.",
            "approved": False,
            "verified": False,
            "latitude": 9.4981,
            "longitude": 76.3388,
        },
        # --- Transport providers with GPS coordinates around Kochi ---
        {
            "account_name": "Arjun Auto",
            "account_email": "arjun.auto@helphub.local",
            "provider_name": "Arjun Nair",
            "phone": "9876540001",
            "location": "Kochi",
            "availability": "Available Now",
            "category": "Auto Driver",
            "description": "Fast auto-rickshaw for city commute within Kochi.",
            "approved": True,
            "verified": True,
            "latitude": 9.9412,
            "longitude": 76.2740,
            "vehicle_type": "Auto",
            "vehicle_number": "KL 07 AC 5501",
        },
        {
            "account_name": "Priya Bike Taxi",
            "account_email": "priya.bike@helphub.local",
            "provider_name": "Priya Menon",
            "phone": "9876540002",
            "location": "Kochi",
            "availability": "Available Now",
            "category": "Bike Taxi",
            "description": "Quick bike rides to beat traffic in Kochi.",
            "approved": True,
            "verified": True,
            "latitude": 9.9285,
            "longitude": 76.2621,
            "vehicle_type": "Bike",
            "vehicle_number": "KL 07 BK 3302",
        },
        {
            "account_name": "Vineeth Taxi",
            "account_email": "vineeth.taxi@helphub.local",
            "provider_name": "Vineeth Mohan",
            "phone": "9876540003",
            "location": "Kochi",
            "availability": "Available in 5 min",
            "category": "Taxi",
            "description": "AC taxi for all city and outstation rides.",
            "approved": True,
            "verified": True,
            "latitude": 9.9351,
            "longitude": 76.2693,
            "vehicle_type": "Taxi",
            "vehicle_number": "KL 07 CF 8891",
        },
        {
            "account_name": "Sajan Goods",
            "account_email": "sajan.goods@helphub.local",
            "provider_name": "Sajan Thomas",
            "phone": "9876540004",
            "location": "Kochi",
            "availability": "Available Today",
            "category": "Goods Vehicle",
            "description": "Mini-truck for home shifting and goods transport.",
            "approved": True,
            "verified": True,
            "latitude": 9.9445,
            "longitude": 76.2780,
            "vehicle_type": "Goods Van",
            "vehicle_number": "KL 07 GV 2200",
        },
        {
            "account_name": "Rahul Auto",
            "account_email": "rahul.auto@helphub.local",
            "provider_name": "Rahul Dev",
            "phone": "9876540005",
            "location": "Kochi",
            "availability": "Available Now",
            "category": "Auto Driver",
            "description": "Day and night auto service covering all Kochi zones.",
            "approved": True,
            "verified": True,
            "latitude": 9.9322,
            "longitude": 76.2558,
            "vehicle_type": "Auto",
            "vehicle_number": "KL 07 AC 7741",
        },
        {
            "account_name": "Deepa Cab",
            "account_email": "deepa.cab@helphub.local",
            "provider_name": "Deepa Chandran",
            "phone": "9876540006",
            "location": "Kochi",
            "availability": "Available Now",
            "category": "Taxi",
            "description": "Women-only taxi service, safe and comfortable rides.",
            "approved": True,
            "verified": True,
            "latitude": 9.9489,
            "longitude": 76.2630,
            "vehicle_type": "Taxi",
            "vehicle_number": "KL 07 DD 4415",
        },
        {
            "account_name": "Jijo Bike Rider",
            "account_email": "jijo.bike@helphub.local",
            "provider_name": "Jijo George",
            "phone": "9876540007",
            "location": "Kochi",
            "availability": "Available Now",
            "category": "Bike Taxi",
            "description": "Rapid bike rides for single passengers.",
            "approved": True,
            "verified": False,
            "latitude": 9.9271,
            "longitude": 76.2715,
            "vehicle_type": "Bike",
            "vehicle_number": "KL 07 BJ 1123",
        },
    ]

    for item in provider_seed:
        existing_user = User.query.filter_by(email=item["account_email"]).first()
        if existing_user:
            continue

        provider_user = User(
            name=item["account_name"],
            phone=item["phone"],
            email=item["account_email"],
            password_hash=generate_password_hash("provider123"),
            role="provider",
            location=item["location"],
        )
        db.session.add(provider_user)
        db.session.flush()

        provider_profile = ServiceProvider(
            user_id=provider_user.id,
            service_category_id=category_map[item["category"]].id,
            name=item["provider_name"],
            phone=item["phone"],
            location=item["location"],
            availability=item["availability"],
            description=item["description"],
            service_charge=item.get("service_charge") or get_default_service_charge(item["category"], category_map[item["category"]].module),
            is_approved=item["approved"],
            verified=item["verified"],
            phone_verified=True,
            latitude=item.get("latitude"),
            longitude=item.get("longitude"),
            vehicle_type=item.get("vehicle_type"),
            vehicle_number=item.get("vehicle_number"),
        )
        recalculate_provider_metrics(provider_profile)
        db.session.add(provider_profile)

    db.session.commit()

    sample_user = User.query.filter_by(email="user@helphub.local").first()
    approved_provider = ServiceProvider.query.filter_by(is_approved=True).first()
    if sample_user and approved_provider and Booking.query.count() == 0:
        booking = Booking(
            user_id=sample_user.id,
            provider_id=approved_provider.id,
            preferred_time="Tomorrow at 10:00 AM",
            booking_date=datetime.utcnow(),
            service=approved_provider.category.name,
            message="Need help for home cleaning.",
            status="Completed",
        )
        db.session.add(booking)
        db.session.commit()

        payment = Payment(
            booking_id=booking.id,
            amount=650,
            payment_method="UPI",
            payment_status="Paid",
            paid_at=datetime.utcnow(),
        )
        db.session.add(payment)

        review = Review(
            user_id=sample_user.id,
            worker_id=approved_provider.id,
            rating=5,
            comment="Quick and reliable service.",
        )
        db.session.add(review)

        approved_provider.completed_jobs = 1
        approved_provider.earnings = 650
        recalculate_provider_metrics(approved_provider)
        db.session.commit()

    if RentalItem.query.count() == 0:
        first_provider = ServiceProvider.query.filter_by(is_approved=True).first()
        rental_items = [
            RentalItem(
                name="City Car Rental",
                rental_type="Car Rental",
                location="Kochi",
                price_per_day=2200,
                availability="Available",
                description="Compact car with AC and daily rental plans.",
                owner_provider_id=first_provider.id if first_provider else None,
            ),
            RentalItem(
                name="Farm Tractor Rental",
                rental_type="Tractor",
                location="Kottayam",
                price_per_day=3500,
                availability="Available",
                description="Tractor for agricultural and rural utility work.",
                owner_provider_id=first_provider.id if first_provider else None,
            ),
        ]
        db.session.add_all(rental_items)

    if EmergencyContact.query.count() == 0:
        emergency_data = [
            ("City Ambulance", "Ambulance", "108", "Kochi", "24x7 emergency ambulance"),
            ("Police Control Room", "Police", "100", "Kochi", "Nearest police station assistance"),
            ("Fire Station Central", "Fire Station", "101", "Thrissur", "Fire and rescue services"),
            ("General Hospital", "Hospital", "0484-2233445", "Kochi", "Multi-speciality emergency care"),
            ("Night Pharmacy", "Pharmacy", "0481-3355667", "Kottayam", "24-hour pharmacy support"),
        ]
        for name, contact_type, phone, location, details in emergency_data:
            db.session.add(
                EmergencyContact(
                    name=name,
                    contact_type=contact_type,
                    phone=phone,
                    location=location,
                    details=details,
                )
            )

    db.session.commit()


def initialize_database():
    """Initialize schema and recover automatically if old schema is incompatible."""
    db.create_all()
    try:
        # Triggers column introspection for old/new schema compatibility.
        ServiceProvider.query.first()
        RentalItem.query.first()
        EmergencyContact.query.first()
    except SQLAlchemyError:
        db.session.rollback()
        db.drop_all()
        db.create_all()

    seed_dummy_data()


with app.app_context():
    initialize_database()


# -----------------------------------------------------------------------------
# Public routes
# -----------------------------------------------------------------------------
@app.route("/")
def index():
    """Show the home page with categories and highlighted providers."""
    categories = ServiceCategory.query.order_by(ServiceCategory.name).all()
    featured_providers = (
        ServiceProvider.query.filter_by(is_approved=True)
        .order_by(ServiceProvider.created_at.desc())
        .limit(6)
        .all()
    )
    return render_template(
        "index.html",
        categories=categories,
        featured_providers=featured_providers,
        provider_count=ServiceProvider.query.filter_by(is_approved=True).count(),
        booking_count=Booking.query.count(),
    )


@app.route("/register", methods=["GET", "POST"])
def register():
    """Register a normal user account."""
    if get_current_user():
        return redirect(url_for("index"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        phone = request.form.get("phone", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        location = request.form.get("location", "").strip()

        if not all([name, phone, email, password, confirm_password, location]):
            flash("All fields are required.", "danger")
        elif password != confirm_password:
            flash("Passwords do not match.", "danger")
        elif User.query.filter_by(email=email).first():
            flash("An account with that email already exists.", "warning")
        else:
            user = User(
                name=name,
                phone=phone,
                email=email,
                password_hash=generate_password_hash(password),
                role="user",
                location=location,
            )
            db.session.add(user)
            db.session.commit()
            flash("Registration successful. Please log in.", "success")
            return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/provider/register", methods=["GET", "POST"])
def provider_register():
    """Register a service provider account and provider profile."""
    if get_current_user():
        return redirect(url_for("index"))

    categories = ServiceCategory.query.order_by(ServiceCategory.name).all()

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        provider_name = request.form.get("provider_name", "").strip()
        phone = request.form.get("phone", "").strip()
        location = request.form.get("location", "").strip()
        availability = request.form.get("availability", "").strip()
        category_id = request.form.get("category_id", type=int)
        description = request.form.get("description", "").strip()
        service_charge = request.form.get("service_charge", type=float)
        id_document = request.files.get("id_document")
        police_clearance = request.files.get("police_clearance")
        profile_photo = request.files.get("profile_photo")

        if not all([name, email, password, confirm_password, provider_name, phone, location, availability, category_id]):
            flash("Please complete all required fields.", "danger")
        elif password != confirm_password:
            flash("Passwords do not match.", "danger")
        elif User.query.filter_by(email=email).first():
            flash("An account with that email already exists.", "warning")
        elif not police_clearance or not police_clearance.filename:
            flash("Police clearance certificate is required.", "danger")
        else:
            category = db.session.get(ServiceCategory, category_id)
            final_charge = service_charge if service_charge and service_charge > 0 else get_default_service_charge(
                category.name if category else None,
                category.module if category else None,
            )

            provider_user = User(
                name=name,
                phone=phone,
                email=email,
                password_hash=generate_password_hash(password),
                role="provider",
                location=location,
            )
            db.session.add(provider_user)
            db.session.flush()

            id_document_path = save_upload(id_document, "ids")
            police_clearance_path = save_upload(police_clearance, "police_clearance")
            profile_photo_path = save_upload(profile_photo, "profiles")

            provider_profile = ServiceProvider(
                user_id=provider_user.id,
                service_category_id=category_id,
                name=provider_name,
                phone=phone,
                location=location,
                availability=availability,
                description=description,
                service_charge=final_charge,
                is_approved=False,
                verified=False,
                phone_verified=True,
                id_document_path=id_document_path,
                police_clearance_path=police_clearance_path,
                profile_photo_path=profile_photo_path,
            )
            recalculate_provider_metrics(provider_profile)
            db.session.add(provider_profile)
            db.session.commit()
            flash("Provider registration submitted. Admin approval is required before listing.", "success")
            return redirect(url_for("login"))

    return render_template("provider_register.html", categories=categories)


@app.route("/login", methods=["GET", "POST"])
def login():
    """Authenticate a user and create a session."""
    if get_current_user():
        return redirect(url_for("index"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password_hash, password):
            session["user_id"] = user.id
            flash("Login successful.", "success")
            if user.role == "admin":
                return redirect(url_for("admin_dashboard"))
            if user.role == "provider":
                return redirect(url_for("provider_dashboard"))
            return redirect(url_for("index"))

        flash("Invalid email or password.", "danger")

    return render_template("login.html")


@app.route("/logout")
def logout():
    """Clear the current session."""
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("index"))


@app.route("/services")
def services():
    """Search providers by category and location."""
    categories = ServiceCategory.query.order_by(ServiceCategory.name).all()
    category_id = request.args.get("category", type=int)
    location = request.args.get("location", "").strip()
    module = request.args.get("module", "").strip()

    providers_query = ServiceProvider.query.filter_by(is_approved=True)

    if category_id:
        providers_query = providers_query.filter_by(service_category_id=category_id)

    if location:
        providers_query = providers_query.filter(ServiceProvider.location.ilike(f"%{location}%"))

    if module:
        providers_query = providers_query.join(ServiceCategory).filter(ServiceCategory.module == module)

    providers = providers_query.order_by(ServiceProvider.name.asc()).all()
    return render_template(
        "services.html",
        categories=categories,
        providers=providers,
        selected_category=category_id,
        search_location=location,
        selected_module=module,
    )


@app.route("/transport")
def transport_services():
    """Show transport-focused providers on an Uber-like map interface."""
    location = request.args.get("location", "").strip()

    query = (
        ServiceProvider.query.join(ServiceCategory)
        .filter(ServiceProvider.is_approved.is_(True), ServiceCategory.module == "transport")
    )
    if location:
        query = query.filter(ServiceProvider.location.ilike(f"%{location}%"))

    providers = query.order_by(ServiceProvider.rating.desc(), ServiceProvider.name.asc()).all()

    # Build provider JSON for the map
    import json as _json
    providers_json = _json.dumps([
        {
            "id": p.id,
            "name": p.name,
            "phone": p.phone,
            "category": p.category.name,
            "vehicle_type": p.vehicle_type or p.category.name,
            "vehicle_number": p.vehicle_number or "—",
            "availability": p.availability,
            "service_charge": p.service_charge,
            "rating": p.rating,
            "trust_score": p.trust_score,
            "verified": p.verified,
            "latitude": p.latitude,
            "longitude": p.longitude,
            "book_url": url_for("transport_book", provider_id=p.id),
        }
        for p in providers if p.latitude and p.longitude
    ])

    return render_template(
        "transport.html",
        providers=providers,
        providers_json=providers_json,
        search_location=location,
    )


@app.route("/rentals")
def rentals():
    """Show available rental vehicles and equipment."""
    location = request.args.get("location", "").strip()
    rental_type = request.args.get("rental_type", "").strip()

    query = RentalItem.query
    if location:
        query = query.filter(RentalItem.location.ilike(f"%{location}%"))
    if rental_type:
        query = query.filter(RentalItem.rental_type.ilike(f"%{rental_type}%"))

    items = query.order_by(RentalItem.created_at.desc()).all()
    return render_template("rentals.html", items=items, search_location=location, rental_type=rental_type)


@app.route("/rentals/book/<int:item_id>", methods=["GET", "POST"])
@role_required("user")
def rental_book(item_id):
    """Create rental booking for a selected rental item."""
    rental_item = db.session.get(RentalItem, item_id)
    if not rental_item:
        flash("Rental item not found.", "danger")
        return redirect(url_for("rentals"))

    current_user = get_current_user()

    if request.method == "POST":
        pickup_location = request.form.get("pickup_location", "").strip()
        booking_date_str = request.form.get("booking_date", "").strip()
        duration_days = request.form.get("duration_days", type=int)

        if not all([pickup_location, booking_date_str, duration_days]):
            flash("Please provide all booking details.", "danger")
            return render_template("rental_book.html", item=rental_item)

        try:
            booking_date = datetime.strptime(booking_date_str, "%Y-%m-%dT%H:%M")
        except ValueError:
            flash("Invalid date and time format.", "danger")
            return render_template("rental_book.html", item=rental_item)
        booking = RentalBooking(
            user_id=current_user.id,
            rental_item_id=rental_item.id,
            pickup_location=pickup_location,
            booking_date=booking_date,
            duration_days=max(1, duration_days),
            status="Pending",
        )
        db.session.add(booking)
        db.session.commit()
        flash("Rental booking request sent successfully.", "success")
        return redirect(url_for("user_dashboard"))

    return render_template("rental_book.html", item=rental_item)


@app.route("/emergency")
def emergency_contacts():
    """List emergency and public utility contact details."""
    location = request.args.get("location", "").strip()
    contact_type = request.args.get("type", "").strip()

    query = EmergencyContact.query
    if location:
        query = query.filter(EmergencyContact.location.ilike(f"%{location}%"))
    if contact_type:
        query = query.filter(EmergencyContact.contact_type.ilike(f"%{contact_type}%"))

    contacts = query.order_by(EmergencyContact.contact_type.asc()).all()
    return render_template("emergency.html", contacts=contacts, search_location=location, contact_type=contact_type)


@app.route("/providers/<int:provider_id>")
def provider_details(provider_id):
    """Display full provider information."""
    provider = db.session.get(ServiceProvider, provider_id)
    if not provider:
        flash("Provider not found.", "danger")
        return redirect(url_for("services"))

    current_user = get_current_user()
    can_view_unapproved = (
        current_user
        and (current_user.role == "admin" or current_user.id == provider.user_id)
    )

    if not provider.is_approved and not can_view_unapproved:
        flash("This provider profile is not publicly available yet.", "warning")
        return redirect(url_for("services"))

    reviews = Review.query.filter_by(worker_id=provider.id).order_by(Review.created_at.desc()).all()
    return render_template("provider_details.html", provider=provider, reviews=reviews)


@app.route("/book/<int:provider_id>", methods=["GET", "POST"])
@login_required
def book_service(provider_id):
    """Create a booking request for a provider."""
    current_user = get_current_user()
    if current_user.role != "user":
        flash("Only normal users can create bookings.", "warning")
        return redirect(url_for("index"))

    provider = db.session.get(ServiceProvider, provider_id)
    if not provider or not provider.is_approved:
        flash("Provider not available for booking.", "danger")
        return redirect(url_for("services"))

    if request.method == "POST":
        preferred_time = request.form.get("preferred_time", "").strip()
        message = request.form.get("message", "").strip()
        service_name = request.form.get("service", provider.category.name).strip()

        booking = Booking(
            user_id=current_user.id,
            provider_id=provider.id,
            booking_date=datetime.utcnow(),
            service=service_name,
            module_type=provider.category.module,
            preferred_time=preferred_time,
            message=message,
            status="Pending",
        )
        db.session.add(booking)
        db.session.commit()
        flash("Booking request submitted successfully.", "success")
        return redirect(url_for("provider_details", provider_id=provider.id))

    return render_template("book_service.html", provider=provider)


@app.route("/review/<int:provider_id>", methods=["POST"])
@role_required("user")
def add_review(provider_id):
    """Allow users to rate providers after completed jobs."""
    current_user = get_current_user()
    provider = db.session.get(ServiceProvider, provider_id)
    if not provider:
        flash("Provider not found.", "danger")
        return redirect(url_for("services"))

    completed_booking = Booking.query.filter_by(
        user_id=current_user.id,
        provider_id=provider_id,
        status="Completed",
    ).first()
    if not completed_booking:
        flash("You can review only after a completed service.", "warning")
        return redirect(url_for("provider_details", provider_id=provider_id))

    rating = request.form.get("rating", type=int)
    comment = request.form.get("comment", "").strip()
    if not rating or rating < 1 or rating > 5:
        flash("Rating should be between 1 and 5.", "danger")
        return redirect(url_for("provider_details", provider_id=provider_id))

    db.session.add(
        Review(
            user_id=current_user.id,
            worker_id=provider_id,
            rating=rating,
            comment=comment,
        )
    )
    db.session.flush()
    recalculate_provider_metrics(provider)
    db.session.commit()
    flash("Thanks for your review.", "success")
    return redirect(url_for("provider_details", provider_id=provider_id))


@app.route("/payment/<int:booking_id>", methods=["GET", "POST"])
@owner_or_admin_required
def payment_page(booking_id):
    """Payment page for service bookings."""
    booking = db.session.get(Booking, booking_id)
    amount = round(booking.provider.service_charge or 500, 2)

    if request.method == "POST":
        payment_method = request.form.get("payment_method", "Cash")
        amount = request.form.get("amount", type=float) or 0.0
        if amount <= 0:
            flash("Amount must be greater than 0.", "danger")
            return render_template("payment.html", booking=booking, suggested_amount=round(booking.provider.service_charge or 500, 2))

        payment = Payment(
            booking_id=booking.id,
            amount=amount,
            payment_method=payment_method,
            payment_status="Paid",
            paid_at=datetime.utcnow(),
        )
        booking.status = "Paid"
        booking.provider.earnings += amount
        db.session.add(payment)
        db.session.commit()
        flash("Payment processed successfully.", "success")
        return redirect(url_for("user_dashboard"))

    return render_template("payment.html", booking=booking, suggested_amount=amount)


@app.route("/dashboard/user")
@role_required("user")
def user_dashboard():
    """User dashboard for bookings, rentals, and complaints."""
    current_user = get_current_user()
    bookings = Booking.query.filter_by(user_id=current_user.id).order_by(Booking.booking_time.desc()).all()
    rental_bookings = RentalBooking.query.filter_by(user_id=current_user.id).order_by(RentalBooking.created_at.desc()).all()
    complaints = Complaint.query.filter_by(user_id=current_user.id).order_by(Complaint.created_at.desc()).all()
    return render_template(
        "user_dashboard.html",
        bookings=bookings,
        rental_bookings=rental_bookings,
        complaints=complaints,
    )


@app.route("/complaints/new", methods=["GET", "POST"])
@role_required("user")
def complaint_new():
    """Allow users to submit complaints to admin."""
    if request.method == "POST":
        subject = request.form.get("subject", "").strip()
        message = request.form.get("message", "").strip()
        if not all([subject, message]):
            flash("Subject and message are required.", "danger")
            return render_template("complaint.html")

        db.session.add(Complaint(user_id=get_current_user().id, subject=subject, message=message))
        db.session.commit()
        flash("Complaint submitted.", "success")
        return redirect(url_for("user_dashboard"))

    return render_template("complaint.html")


# -----------------------------------------------------------------------------
# Provider dashboard
# -----------------------------------------------------------------------------
@app.route("/dashboard/provider", methods=["GET", "POST"])
@role_required("provider")
def provider_dashboard():
    """Allow providers to manage their profile and view bookings."""
    current_user = get_current_user()
    provider = current_user.service_provider
    categories = ServiceCategory.query.order_by(ServiceCategory.name).all()

    if request.method == "POST":
        provider.name = request.form.get("provider_name", provider.name).strip()
        provider.phone = request.form.get("phone", provider.phone).strip()
        provider.location = request.form.get("location", provider.location).strip()
        provider.availability = request.form.get("availability", provider.availability).strip()
        provider.service_category_id = request.form.get("category_id", type=int) or provider.service_category_id
        provider.description = request.form.get("description", provider.description or "").strip()
        service_charge = request.form.get("service_charge", type=float)
        if service_charge and service_charge > 0:
            provider.service_charge = service_charge

        id_document = request.files.get("id_document")
        police_clearance = request.files.get("police_clearance")
        profile_photo = request.files.get("profile_photo")
        if id_document and id_document.filename:
            provider.id_document_path = save_upload(id_document, "ids")
            provider.verified = False
            provider.is_approved = False
        if police_clearance and police_clearance.filename:
            provider.police_clearance_path = save_upload(police_clearance, "police_clearance")
            provider.verified = False
            provider.is_approved = False
        if profile_photo and profile_photo.filename:
            provider.profile_photo_path = save_upload(profile_photo, "profiles")

        recalculate_provider_metrics(provider)
        db.session.commit()
        flash("Provider details updated successfully.", "success")
        return redirect(url_for("provider_dashboard"))

    bookings = (
        Booking.query.filter_by(provider_id=provider.id)
        .order_by(Booking.booking_time.desc())
        .all()
    )
    return render_template(
        "provider_dashboard.html",
        provider=provider,
        categories=categories,
        bookings=bookings,
    )


@app.route("/dashboard/provider/booking/<int:booking_id>/status", methods=["POST"])
@role_required("provider")
def provider_update_booking_status(booking_id):
    """Allow provider to accept/reject/complete booking requests."""
    current_user = get_current_user()
    provider = current_user.service_provider
    booking = db.session.get(Booking, booking_id)
    if not booking or booking.provider_id != provider.id:
        flash("Booking not found.", "danger")
        return redirect(url_for("provider_dashboard"))

    new_status = request.form.get("status", "Pending")
    allowed = {"Accepted", "Rejected", "Completed"}
    if new_status not in allowed:
        flash("Invalid status update.", "danger")
        return redirect(url_for("provider_dashboard"))

    if new_status == "Completed" and booking.status != "Completed":
        provider.completed_jobs += 1

    booking.status = new_status
    recalculate_provider_metrics(provider)
    db.session.commit()
    flash("Booking status updated.", "success")
    return redirect(url_for("provider_dashboard"))


# -----------------------------------------------------------------------------
# Admin dashboard
# -----------------------------------------------------------------------------
@app.route("/dashboard/admin")
@role_required("admin")
def admin_dashboard():
    """Show all providers and allow approval management."""
    providers = ServiceProvider.query.order_by(ServiceProvider.created_at.desc()).all()
    bookings = Booking.query.order_by(Booking.booking_time.desc()).limit(20).all()
    complaints = Complaint.query.order_by(Complaint.created_at.desc()).limit(20).all()
    stats = {
        "users": User.query.filter_by(role="user").count(),
        "workers": ServiceProvider.query.count(),
        "active_bookings": Booking.query.filter(Booking.status.in_(["Pending", "Accepted"])).count(),
        "earnings": round(db.session.query(db.func.coalesce(db.func.sum(Payment.amount), 0)).scalar() or 0, 2),
        "complaints": Complaint.query.count(),
    }
    return render_template("admin_panel.html", providers=providers, bookings=bookings, complaints=complaints, stats=stats)


@app.route("/dashboard/admin/provider/<int:provider_id>/approve", methods=["POST"])
@role_required("admin")
def approve_provider(provider_id):
    """Approve a provider profile so it becomes visible publicly."""
    provider = db.session.get(ServiceProvider, provider_id)
    if provider:
        provider.is_approved = True
        provider.verified = True
        recalculate_provider_metrics(provider)
        db.session.commit()
        flash(f"{provider.name} has been approved.", "success")
    return redirect(url_for("admin_dashboard"))


@app.route("/dashboard/admin/provider/<int:provider_id>/reject", methods=["POST"])
@role_required("admin")
def reject_provider(provider_id):
    """Set a provider profile back to pending state."""
    provider = db.session.get(ServiceProvider, provider_id)
    if provider:
        provider.is_approved = False
        provider.verified = False
        recalculate_provider_metrics(provider)
        db.session.commit()
        flash(f"{provider.name} has been marked as pending.", "warning")
    return redirect(url_for("admin_dashboard"))


@app.route("/dashboard/admin/provider/<int:provider_id>/delete", methods=["POST"])
@role_required("admin")
def delete_provider(provider_id):
    """Remove a provider account and its related profile."""
    provider = db.session.get(ServiceProvider, provider_id)
    if provider:
        owner = provider.user
        db.session.delete(provider)
        if owner:
            db.session.delete(owner)
        db.session.commit()
        flash("Provider deleted successfully.", "info")
    return redirect(url_for("admin_dashboard"))


@app.route("/dashboard/admin/complaint/<int:complaint_id>/close", methods=["POST"])
@role_required("admin")
def close_complaint(complaint_id):
    """Close complaint from admin dashboard."""
    complaint = db.session.get(Complaint, complaint_id)
    if complaint:
        complaint.status = "Closed"
        db.session.commit()
        flash("Complaint marked as closed.", "success")
    return redirect(url_for("admin_dashboard"))


@app.route("/dashboard/admin/category", methods=["POST"])
@role_required("admin")
def add_category():
    """Add new service categories from admin panel."""
    name = request.form.get("name", "").strip()
    module = request.form.get("module", "household").strip()
    description = request.form.get("description", "").strip()

    if not name:
        flash("Category name is required.", "danger")
        return redirect(url_for("admin_dashboard"))

    exists = ServiceCategory.query.filter(db.func.lower(ServiceCategory.name) == name.lower()).first()
    if exists:
        flash("Category already exists.", "warning")
        return redirect(url_for("admin_dashboard"))

    db.session.add(ServiceCategory(name=name, module=module, description=description))
    db.session.commit()
    flash("Category added successfully.", "success")
    return redirect(url_for("admin_dashboard"))


# -----------------------------------------------------------------------------
# JSON APIs (simple backend API design)
# -----------------------------------------------------------------------------
@app.route("/api/providers")
def api_providers():
    """Return approved providers with optional location/category filters."""
    location = request.args.get("location", "").strip()
    category = request.args.get("category", "").strip()

    query = ServiceProvider.query.filter_by(is_approved=True)
    if location:
        query = query.filter(ServiceProvider.location.ilike(f"%{location}%"))
    if category:
        query = query.join(ServiceCategory).filter(ServiceCategory.name.ilike(f"%{category}%"))

    providers = query.all()
    return jsonify(
        [
            {
                "id": provider.id,
                "name": provider.name,
                "phone": provider.phone,
                "location": provider.location,
                "availability": provider.availability,
                "category": provider.category.name,
                "service_charge": provider.service_charge,
                "rating": provider.rating,
                "trust_score": provider.trust_score,
            }
            for provider in providers
        ]
    )


@app.route("/api/bookings", methods=["POST"])
@role_required("user")
def api_create_booking():
    """Create booking via JSON payload."""
    data = request.get_json(silent=True) or {}
    provider_id = data.get("provider_id")
    preferred_time = data.get("preferred_time", "")
    message = data.get("message", "")

    provider = db.session.get(ServiceProvider, provider_id)
    if not provider or not provider.is_approved:
        return jsonify({"error": "Invalid provider"}), 400

    booking = Booking(
        user_id=get_current_user().id,
        provider_id=provider.id,
        booking_date=datetime.utcnow(),
        service=provider.category.name,
        module_type=provider.category.module,
        preferred_time=preferred_time,
        message=message,
        status="Pending",
    )
    db.session.add(booking)
    db.session.commit()
    return jsonify({"message": "Booking created", "booking_id": booking.id}), 201


@app.route("/api/emergency")
def api_emergency():
    """Return emergency contacts."""
    location = request.args.get("location", "").strip()
    query = EmergencyContact.query
    if location:
        query = query.filter(EmergencyContact.location.ilike(f"%{location}%"))

    contacts = query.all()
    return jsonify(
        [
            {
                "name": contact.name,
                "type": contact.contact_type,
                "phone": contact.phone,
                "location": contact.location,
                "details": contact.details,
            }
            for contact in contacts
        ]
    )


@app.route("/api/rentals")
def api_rentals():
    """Return rental item catalog."""
    items = RentalItem.query.all()
    return jsonify(
        [
            {
                "id": item.id,
                "name": item.name,
                "type": item.rental_type,
                "location": item.location,
                "price_per_day": item.price_per_day,
                "availability": item.availability,
            }
            for item in items
        ]
    )


@app.route("/api/transport/nearby")
def api_transport_nearby():
    """Return transport providers as GeoJSON-like list for the live map.

    Accepts optional ?lat=&lng=&radius= (km) query params.
    If provider has no stored coords, it is still returned but lat/lng will be null.
    """
    import math

    user_lat = request.args.get("lat", type=float)
    user_lng = request.args.get("lng", type=float)
    radius_km = request.args.get("radius", 20.0, type=float)
    vehicle_filter = request.args.get("vehicle", "").strip().lower()

    providers = (
        ServiceProvider.query.join(ServiceCategory)
        .filter(ServiceProvider.is_approved.is_(True), ServiceCategory.module == "transport")
        .all()
    )

    def haversine(lat1, lng1, lat2, lng2):
        R = 6371  # Earth radius km
        phi1, phi2 = math.radians(lat1), math.radians(lat2)
        dphi = math.radians(lat2 - lat1)
        dlambda = math.radians(lng2 - lng1)
        a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
        return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    result = []
    for p in providers:
        if vehicle_filter and p.vehicle_type and vehicle_filter not in p.vehicle_type.lower():
            continue

        distance = None
        if user_lat and user_lng and p.latitude and p.longitude:
            distance = round(haversine(user_lat, user_lng, p.latitude, p.longitude), 2)
            if distance > radius_km:
                continue

        result.append({
            "id": p.id,
            "name": p.name,
            "phone": p.phone,
            "category": p.category.name,
            "vehicle_type": p.vehicle_type or p.category.name,
            "vehicle_number": p.vehicle_number,
            "availability": p.availability,
            "service_charge": p.service_charge,
            "rating": p.rating,
            "trust_score": p.trust_score,
            "verified": p.verified,
            "location": p.location,
            "latitude": p.latitude,
            "longitude": p.longitude,
            "distance_km": distance,
            "book_url": url_for("provider_details", provider_id=p.id),
        })

    result.sort(key=lambda x: (x["distance_km"] or 999))
    return jsonify(result)


@app.route("/transport/book/<int:provider_id>", methods=["GET", "POST"])
@login_required
def transport_book(provider_id):
    """Dedicated transport booking page with route map."""
    current_user = get_current_user()
    if current_user.role != "user":
        flash("Only users can book transport.", "warning")
        return redirect(url_for("transport_services"))

    provider = db.session.get(ServiceProvider, provider_id)
    if not provider or not provider.is_approved:
        flash("Transport provider not available.", "danger")
        return redirect(url_for("transport_services"))

    if request.method == "POST":
        pickup = request.form.get("pickup", "").strip()
        dropoff = request.form.get("dropoff", "").strip()
        preferred_time = request.form.get("preferred_time", "Now").strip()
        message = f"Pickup: {pickup} | Dropoff: {dropoff}"

        booking = Booking(
            user_id=current_user.id,
            provider_id=provider.id,
            booking_date=datetime.utcnow(),
            service=provider.category.name,
            module_type="transport",
            preferred_time=preferred_time,
            message=message,
            status="Pending",
        )
        db.session.add(booking)
        db.session.commit()
        flash(f"Ride requested! {provider.name} will confirm shortly.", "success")
        return redirect(url_for("user_dashboard"))

    return render_template("transport_book.html", provider=provider)


if __name__ == "__main__":
    app.run(debug=True)
