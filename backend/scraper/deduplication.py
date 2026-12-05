import hashlib
import re
import unicodedata
from typing import Tuple, Optional, List, Any
from .config import Competition


def normalize_text(text: Any) -> str:
    """Metni küçük harfe çevirir, Türkçe karakterleri ve aksanları temizler, alfanümerik slug üretir."""
    if callable(text):
        return ""
    if not isinstance(text, str):
        text = str(text or "")
    if not text:
        return ""
    text = text.replace("İ", "I").replace("ı", "i")
    text = unicodedata.normalize("NFKD", text).encode("ASCII", "ignore").decode("utf-8")
    text = re.sub(r"[^a-zA-Z0-9\s-]", "", text)
    text = re.sub(r"\s+", "-", text.strip().lower())
    return text


CITY_ALIAS_MAP = {
    "tartto": "tartu",
    "tarton": "tartu",
    "iskodra": "shkoder",
    "shkodra": "shkoder",
    "katanya": "catania",
    "selanik": "thessaloniki",
    "londra": "london",
    "atina": "athens",
    "varsova": "warsaw",
    "warszawa": "warsaw",
    "bukres": "bucharest",
    "bucuresti": "bucharest",
    "viyana": "vienna",
    "wien": "vienna",
    "prag": "prague",
    "praha": "prague",
    "kopenhag": "copenhagen",
    "kobenhavn": "copenhagen",
    "bruksel": "brussels",
    "bruxelles": "brussels",
    "lizbon": "lisbon",
    "lisboa": "lisbon",
    "roma": "rome",
    "milano": "milan",
    "cenevre": "geneva",
    "geneve": "geneva",
    "goteborg": "gothenburg",
    "deauge": "daegu",
    "luzern": "lucerne",
    "munih": "munich",
    "munchen": "munich",
    "koln": "cologne",
    "zuri": "zurich",
    "zurih": "zurich",
    "belgrad": "belgrade",
    "beograd": "belgrade",
    "sofya": "sofia",
    "budapeste": "budapest",
    "yas": "iasi",
    "nijvel": "nivelles",
}


def extract_primary_city_slug(city: str, country_name: str = "") -> str:
    """Şehir bilgisinden parantez içi tesis adlarını ve geçersiz yer tutucuları temizler, eşanlamlı şehirleri standartlaştırır."""
    if not city or not isinstance(city, str):
        return ""
    c_clean = re.sub(r"\(.*?\)", "", city).strip()
    if "," in c_clean:
        parts = [p.strip() for p in c_clean.split(",") if p.strip()]
        if parts:
            c_clean = (
                parts[-1]
                if any(w in parts[0].lower() for w in ["centre", "center", "stadium", "arena", "athletics", "park"])
                else parts[0]
            )
    c_clean = re.split(r"[\-\/]", c_clean)[0].strip()
    slug = normalize_text(c_clean)
    slug = CITY_ALIAS_MAP.get(slug, slug)
    invalid_slugs = {
        "", "na", "n-a", "none", "null", "tbd", "tbc", "tba", "ybd", "unknown",
        "belirlenecek", "belirsiz", "to-be-determined", "to-be-announced", "to-be-confirmed",
        "not-specified", "unspecified", "not-announced", "various", "multiple",
        "a-determiner", "por-determinar", "da-definire", "avrupa", "uluslararasi",
        "italya", "italia", "italy", "ispanya", "espana", "spain", "almanya", "germany",
        "deutschland", "danimarka", "denmark", "fransa", "france", "portekiz", "portugal",
        normalize_text(country_name),
    }
    return "" if slug in invalid_slugs else slug


def is_valid_competition_title(title: str) -> bool:
    """
    Başlığın gerçek bir 35+ Masterlar yarışmasına ait olduğunu doğrular.
    Elit/Büyükler, U14-U23, Olimpik Deneme, TOHM, SEM ve alt döküman başlıklarını reddeder.
    """
    if not title or not isinstance(title, str) or len(title.strip()) < 4:
        return False

    t_lower = title.strip().lower()
    t_norm = normalize_text(title)

    junk_phrases = [
        "technical manual", "timetable", "schedule", "preliminary schedule",
        "registration", "registrations", "regulations", "entry form",
        "hotel", "hotels", "accommodation", "members", "council",
        "records", "medals", "photos", "bulletin", "circular",
        "call for", "general info", "general information", "results book"
    ]
    for jp in junk_phrases:
        if jp in t_lower:
            if any(doc_word in t_lower for doc_word in ["technical manual", "timetable", "registrations", "preliminary schedule", "registration", "entry form"]):
                return False
            if t_lower == jp or t_lower.startswith(jp + " ") or t_lower.endswith(" " + jp):
                return False

    strict_blocked_phrases = [
        "olimpik deneme", "salon olimpik", "tohm", "sem-thom", "sem deneme", "sem atletizm",
        "u12", "u14", "u16", "u18", "u20", "u23", "küçükler", "yıldızlar", "gençler",
        "meb okullar", "okul-sgm", "anadolu yıldızlar", "gençlik kupası", "para-atlet", "paralimpik",
        "24 hour", "24-hour", "24h ", "24 ore", "km 100", "100 km", "100km",
        "km 50", "50 km", "50km", "100 mile", "100-mile", "50 mile", "50-mile",
        "1^ prova", "2^ prova", "3^ prova", "trofeo delle regioni"
    ]
    if any(sbp in t_lower for sbp in strict_blocked_phrases):
        return False

    master_indicators = [
        "master", "veteran", "vétéran", "veterani", "veteranos", "veteraner", "veterán",
        "veterane", "veterāniem", "veteranide", "senioren", "szenior", "35+", "m35", "w35",
        "emacs", "emaci", "emacns", "emmtrc", "emamrc", "emorrc",
        "bamacs", "bamaci", "bamam", "wma", "wmacs", "wmaci", "wmg", "wwmg", "ema", "bmaf", "imaa",
        "anav", "saul", "pma", "pzlam", "aikuis", "sm-hallit", "sm-yleisurheilu", "sm-maasto", "nmaci",
        "cma", "nzma", "jma", "mmaa", "ctma", "abram", "cavra", "femachi",
        "asudama", "afma", "nccma", "oma", "sama", "tvaa", "tmac", "slma", "smtfa", "ama",
        "สูงอายุ", "マスターズ", "마스터즈"
    ]
    if not any(m in t_lower or m in t_norm for m in master_indicators):
        return False

    return True


is_valid_masters_competition = is_valid_competition_title


def _detect_discipline_subtype(title_norm: str) -> str:
    """Yarışma başlığından (kişi veya şehir adına bağımlı olmadan) branş/mesafe alt türünü belirler."""
    is_indoor = any(
        w in title_norm
        for w in [
            "indoor", "salon", "salle", "halle", "cubierta", "coberta", "curta",
            "short-track", "al-coperto", "halowe", "halove", "inomhus", "innendors", "indendors",
            "halli", "v-hale", "fedett", "invernale", "invernali", "invierno", "inverno",
            "hiver", "hivern", "kis-atma", "winter", "emaci", "bamaci", "wmaci"
        ]
    )
    if "part-1" in title_norm or "teil-1" in title_norm:
        return "ACIK-SAHA-PART-1"
    if "part-2" in title_norm or "teil-2" in title_norm:
        return "ACIK-SAHA-PART-2"
    if "non-stadia" in title_norm or "emacns" in title_norm:
        return "NON-STADIA"
    if any(w in title_norm for w in ["world-masters-games", "open-masters-games", "european-masters-games", "pan-american-masters-games", "asia-pacific-masters-games", "masters-games", "wmg", "wwmg"]):
        if "winter" in title_norm or "wwmg" in title_norm:
            return "WINTER-WMG"
        if "pan-american" in title_norm:
            return "PANAM-WMG"
        if "asia-pacific" in title_norm:
            return "APMG-WMG"
        return "WMG"
    if any(w in title_norm for w in ["cross", "kros", "veldloop", "terrang", "terreng", "maasto", "campo-a-traves", "corta-mato", "campestre", "przelaj", "krosu", "kross"]):
        return "CROSS-RELAY" if any(r in title_norm for r in ["relay", "relais", "staffel", "stafett", "relevos", "staffette"]) else "CROSS"
    if any(w in title_norm for w in ["prove-multiple", "combin", "coklu", "decathlon", "heptathlon", "indoor-pentathlon", "pentathlon-indoor", "hallen-mehrkampf", "mehrkampf-halle", "viceboj"]):
        return "INDOOR-COMBINEES" if is_indoor else "COMBINEES"
    if any(w in title_norm for w in ["throw", "atma", "winterwurf", "wurf", "lancer", "lanzamiento", "lanci", "hammer", "marteau", "martillo", "martello", "rzut", "lancamentos", "kastmangkamp", "kastemangekamp"]):
        is_main_indoor_champ = is_indoor and any(
            m in title_norm for m in ["indoor-master", "master-indoor", "halle-und-winterwurf", "hallen-und-winterwurf", "halle-winterwurf", "hallen-winterwurf"]
        ) and not any(p in title_norm for p in ["pentathlon", "pentatlo", "pentatlon", "wurf-mehrkampf"])
        if not is_main_indoor_champ:
            return "WINTER-THROWS" if is_indoor else "THROWS"
    if any(w in title_norm for w in ["mehrkampf", "pentathlon", "pentatlo", "pentatlon"]):
        return "INDOOR-COMBINEES" if is_indoor else "COMBINEES"
    if any(w in title_norm for w in ["marche", "walk", "yuruyus", "gehen", "bahngehen", "strassengehen", "marcha", "marcia", "chod", "chuzi", "chuze"]):
        return "INDOOR-MARCHE" if is_indoor else "MARCHE"
    if any(w in title_norm for w in ["24h", "24-hour", "24-ore", "100km", "km-100", "50km", "km-50", "50-mile", "50mile", "100-mile", "ultra"]):
        return "ULTRA-ROAD"
    if re.search(r"(?:^|-)(5k|5-km|5km|km-5)(?:$|-)", title_norm):
        return "5K-ROAD"
    if re.search(r"(?:^|-)(10k|10-km|10km|km-10)(?:$|-)", title_norm):
        return "10K-ROAD"
    if any(w in title_norm for w in ["10-mile", "10m-road"]):
        return "10M-ROAD"
    if any(w in title_norm for w in ["10000m", "10-000m", "10000-m", "festa-dei-10000"]):
        return "10000M-TRACK"
    if any(w in title_norm for w in ["milla", "1-mile", "mile-road", "road-mile"]):
        return "1M-ROAD"
    if any(w in title_norm for w in ["half-marathon", "halbmarathon", "halve-marathon", "meia-maratona", "media-maraton", "maratonina", "semi-marathon", "mezza-maratona", "21k"]):
        return "HALF-MARATHON"
    if any(w in title_norm for w in ["road-relay", "relais-sur-route", "strassenstaffel"]) or ("relay" in title_norm and "road" in title_norm):
        return "ROAD-RELAY"
    if any(w in title_norm for w in ["mountain", "trail", "dag", "berg", "montagna", "montana", "fell", "emmtr", "emamr", "emorr", "off-road", "do-vrchu"]):
        return "MOUNTAIN-TRAIL"
    if any(w in title_norm for w in ["marathon", "maraton", "maratona", "maratonie", "maratonu", "42k", "yol-kosusu", "road", "yol", "strada", "ruta", "estrada"]):
        return "MARATHON-ROAD"
    if any(w in title_norm for w in ["team-dm", "team-championship", "club-championship", "interclubs", "societari", "cds-master", "c-d-s", "clubes"]):
        return "TEAM"
    if any(w in title_norm for w in ["relay", "relais", "staffel", "staffette", "relevos"]):
        return "TRACK-RELAY"
    if is_indoor:
        return "SALON"
    return "ACIK-SAHA"


def get_canonical_key(title_or_comp: Any, start_date: str = "", country: str = "", city: str = "") -> str:
    """
    Sabit şehir veya kişi adına bağımlı olmadan; yarışmanın kapsamı (Dünya, Avrupa, Balkan, Ulusal,
    EMA Ligi/Bölgesel), yılı, ülkesi ve branş alt türü üzerinden deterministik tekil anahtar üretir.
    """
    if isinstance(title_or_comp, Competition):
        title = title_or_comp.title or ""
        start_date = title_or_comp.start_date or ""
        country = title_or_comp.country or ""
        city = title_or_comp.city or ""
    else:
        title = str(title_or_comp or "")

    date_part = (start_date or "")[:10]
    country_part = (country or "INT").upper()[:3]
    city_core = extract_primary_city_slug(city or "")
    title_norm = normalize_text(title or "")
    year = date_part[:4] if len(date_part) >= 4 else "2026"
    subtype = _detect_discipline_subtype(title_norm)

    if subtype in ("WMG", "WINTER-WMG", "PANAM-WMG", "APMG-WMG"):
        if "european" in title_norm or "como" in title_norm or "como" in city_core or (year == "2027" and country_part == "IT"):
            return f"EUROPE-{year}-WMG"
        return f"WORLD-{year}-{subtype}"

    if any(w in title_norm for w in [
        "world-masters", "wma-", "-wma", "wmg", "dunya-master",
        "mistrzostwa-swiata", "mistrovstvi-sveta", "weltmeisterschaft",
        "championnats-du-monde", "campeonato-mundial", "campionati-mondiali"
    ]):
        if subtype == "ACIK-SAHA" and ("gainesville" in city_core or "gainesville" in title_norm or date_part.startswith("2027-03")):
            subtype = "SALON"
        return f"WORLD-{year}-{subtype}"

    is_ema_league = any(w in title_norm for w in [
        "ema-league", "ema-ligi", "ema-liiga", "ema-circuit",
        "meeting-europeen", "speed-masters", "kevek-open", "amber-spikes", "etna-masters"
    ])
    if not is_ema_league and any(
        w in title_norm
        for w in [
            "european-masters", "european-stadia", "avrupa-master",
            "mistrzostwa-europy", "mistrovstvi-evropy", "europameisterschaft",
            "championnats-deurope", "championnat-deurope", "campeonato-de-europa", "campionati-europei",
            "emaci", "emacs", "emacns", "emmtrc", "emamrc", "emorrc",
            "ema-marathon", "ema-mountain", "ema-indoor", "ema-stadia", "ema-non-stadia", "ema-off-road", "ema-championship"
        ]
    ):
        return f"EUROPE-{year}-{subtype}"

    if any(w in title_norm for w in ["balkan-master", "balkan-veteran", "bamaci", "bamacs", "bamam"]):
        return f"BALKAN-{year}-{subtype}"

    if is_ema_league:
        loc_part = city_core.upper() if city_core else date_part
        if "tartu" in title_norm or "tartto" in title_norm or "tarton" in title_norm or "kevek" in title_norm:
            loc_part = "TARTU"
        elif "kingston" in title_norm or "weir-archer" in title_norm or "bob-lewis" in title_norm:
            loc_part = "KINGSTON"
        elif loc_part == "LONDON" and ("indoor" in title_norm or "salon" in title_norm or "lee-valley" in title_norm):
            loc_part = "LONDON-INDOOR"
        return f"{country_part}-{year}-EMA-LEAGUE-{loc_part}"

    if "nordic-masters" in title_norm:
        return f"NORDIC-{year}-{subtype}"
    if "baltic" in title_norm and "masters" in title_norm:
        return f"BALTIC-{year}-{subtype}"
    if "oceania-masters" in title_norm or "oma-" in title_norm:
        return f"OCEANIA-{year}-{subtype}"
    if any(w in title_norm for w in ["asia-masters", "asian-masters", "asya-master"]):
        return f"ASIA-{year}-{subtype}"
    if "sudamericano" in title_norm or "south-american-masters" in title_norm or "guney-amerika-master" in title_norm or "asudama" in title_norm:
        return f"SUDAMERICA-{year}-{subtype}"
    if ("african-masters" in title_norm and "south-african" not in title_norm) or "afrika-master" in title_norm or "afma" in title_norm:
        return f"AFRICA-{year}-{subtype}"
    if "nccma" in title_norm:
        return f"NCCMA-{year}-{subtype}"

    is_nat_champ = (
        country_part not in ["INT", "EU"]
        and any(
            w in title_norm
            for w in [
                "championship", "champs", "sampiyona", "championnat", "meisterschaft",
                "campeonato", "campionat", "mistrzostwa", "kampioenschap", "mesterskap",
                "masterskap", "mestaruuskilpailut", "prvenstvo", "bajnoksag", "ulusal",
                "national", "turkiye-master", "masterler-turkiye", "masterlar-salon-turkiye",
                "british-masters", "bmaf", "nk-masters",
                "nk-indoor", "sm-hallit", "sm-kilpailut", "sm-yleisurheilu", "sm-maasto",
                "masters-outdoor", "masters-indoor", "ism-veteraner", "sm-veteraner",
                "nm-veteraner", "nm-masters", "dm-masters", "mcr-veteranu", "mcr-a-msr",
                "mistrovstvi", "majstrovstva", "bk-cb-masters", "bk-indoor", "bk-masters",
                "bk-halve", "bk-marathon", "bk-veldlopen", "cds-master", "c-d-s"
            ]
        )
        and not any(
            w in title_norm
            for w in [
                "bw-", "baden", "norddeutsch", "westfal", "bayern", "hessen",
                "rheinland", "landes", "bolgesel", "regional", "north-island", "south-island",
                "vetrarmot", "selfossstokkmot", "stokkmot", "veteraniada", "meeting",
                "jumps-meet", "masters-meet", "cupa-", "memorial", "mezistatni-utkani",
                "virginia", "california", "new-york", "new-england", "mid-atlantic",
                "texas", "florida", "ohio", "georgia", "potomac", "open-and-masters"
            ]
        )
    )
    if is_nat_champ:
        return f"{country_part}-{year}-MASTERLAR-{subtype}"

    if city_core:
        return f"{country_part}-{date_part}-{city_core}-{subtype}"
    return f"{country_part}-{date_part}-{title_norm[:25]}"


def generate_competition_id(title: str, start_date: str = "", country: str = "", city: str = "") -> str:
    """Her yarışma için deterministik, benzersiz ve kanonik bir ID oluşturur."""
    canonical = get_canonical_key(title, start_date, country, city)
    return normalize_text(canonical)


def get_competition_group_prefix(comp_id: str) -> str:
    """
    Bir yarışma ID'sinden veya kanonik anahtarından branş alt türünü çıkararak
    (Kapsam/Ülke + Yıl) grup önekini döndürür.
    Örn:
      'world-2027-salon' -> 'world-2027'
      'world-2027-acik-saha' -> 'world-2027'
      'gb-2026-masterlar-5k-road' -> 'gb-2026-masterlar'
      'gb-2026-masterlar-acik-saha' -> 'gb-2026-masterlar'
    """
    cid = (comp_id or "").strip().lower()
    if not cid:
        return ""
    parts = cid.split("-")
    if len(parts) >= 3 and parts[2] == "masterlar":
        return f"{parts[0]}-{parts[1]}-masterlar"
    if len(parts) >= 2 and parts[0] in ("world", "europe", "balkan", "nordic", "baltic", "oceania", "asia", "sudamerica", "africa", "nccma"):
        return f"{parts[0]}-{parts[1]}"
    if cid.endswith("-acik-saha"):
        return cid[: -len("-acik-saha")]
    return ""


def is_generic_outdoor_duplicate_of_specific(
    generic_id: str,
    generic_start: str,
    generic_end: str,
    generic_city: str,
    specific_id: str,
    specific_start: str,
    specific_end: str,
    specific_city: str,
) -> bool:
    """
    Genel '-acik-saha' olarak sınıflandırılmış bir kaydın, aslında aynı organizasyonun
    spesifik bir şampiyonası (Salon, Kros, Yol, Dağ, Non-Stadia vb.) ile aynı yarışma
    olup olmadığını (tarih çakışması veya aynı ay + aynı şehir) kontrol eder.
    """
    gid = (generic_id or "").strip().lower()
    sid = (specific_id or "").strip().lower()
    if not gid.endswith("-acik-saha") or sid.endswith("-acik-saha") or gid == sid:
        return False

    g_prefix = get_competition_group_prefix(gid)
    s_prefix = get_competition_group_prefix(sid)
    if not g_prefix or g_prefix != s_prefix:
        return False

    gs = (generic_start or "")[:10]
    ge = (generic_end or gs)[:10] or gs
    ss = (specific_start or "")[:10]
    se = (specific_end or ss)[:10] or ss
    if not gs or not ss:
        return False

    # 1. Başlangıç tarihi aynıysa veya tarih aralıkları kesişiyorsa
    if gs == ss or (gs <= se and ss <= ge):
        return True

    # 2. Aynı yıl-ay içinde ve aynı şehirdeyse
    g_city = extract_primary_city_slug(generic_city)
    s_city = extract_primary_city_slug(specific_city)
    if gs[:7] == ss[:7] and g_city and s_city and g_city == s_city:
        return True

    return False


def deduplicate_competitions(competitions: List[Competition]) -> List[Competition]:
    """Taranan yarışmalar listesindeki kopyaları API kotası harcamadan deterministik olarak tekilleştirir."""
    unique_map: dict[str, Competition] = {}

    for comp in competitions:
        if not is_valid_competition_title(comp.title):
            continue

        key = get_canonical_key(comp)
        if key not in unique_map:
            comp.id = normalize_text(key)
            comp.content_hash = compute_content_hash(comp)
            unique_map[key] = comp
        else:
            existing = unique_map[key]
            ex_trust = int(getattr(existing, "trust_level", 2) or 2)
            in_trust = int(getattr(comp, "trust_level", 2) or 2)

            existing_is_range = bool(existing.end_date and existing.end_date > existing.start_date)
            incoming_is_range = bool(comp.end_date and comp.end_date > comp.start_date)
            ex_valid_city = extract_primary_city_slug(existing.city, existing.country_name)
            in_valid_city = extract_primary_city_slug(comp.city, comp.country_name)

            # Kaynak güvenilirlik hiyerarşisi (3 = Resmi API/PDF/OpenTrack > 2 = Federasyon Sayfası > 1 = Arama)
            if in_trust > ex_trust:
                existing.start_date = comp.start_date
                existing.end_date = comp.end_date
                existing.trust_level = in_trust
                if in_valid_city:
                    existing.city = comp.city
                    if comp.country and comp.country not in ("INT", "EU"):
                        existing.country = comp.country
                        existing.country_name = comp.country_name
            elif in_trust == ex_trust:
                if incoming_is_range and not existing_is_range:
                    existing.start_date = comp.start_date
                    existing.end_date = comp.end_date
                elif existing.start_date == comp.start_date and comp.end_date > existing.end_date:
                    existing.end_date = comp.end_date

                if in_valid_city and (not ex_valid_city or len(comp.city or "") > len(existing.city or "")):
                    existing.city = comp.city
                    if comp.country and comp.country not in ("INT", "EU"):
                        existing.country = comp.country
                        existing.country_name = comp.country_name
            else:
                # Daha düşük güven seviyeli kayıt yalnızca eksik bitiş tarihini veya eksik şehri tamamlayabilir
                if existing.start_date == comp.start_date and not existing_is_range and incoming_is_range:
                    existing.end_date = comp.end_date
                if in_valid_city and not ex_valid_city:
                    existing.city = comp.city

            if len(comp.website_url or "") > len(existing.website_url or ""):
                existing.website_url = comp.website_url
            if comp.regulations_url and not existing.regulations_url:
                existing.regulations_url = comp.regulations_url

            existing.content_hash = compute_content_hash(existing)
            unique_map[key] = existing

    # İkinci Aşama: Aynı başlangıç tarihine (start_date) ve aynı kapsama sahip olup,
    # bir tanesi başlıkta branş detayı ("Indoor" vb.) eksik yazıldığı için genel "-ACIK-SAHA"
    # anahtarına düşen ikiz kayıtları (örn. WORLD-2027-SALON ve WORLD-2027-ACIK-SAHA, 2027-03-18) birleştir.
    keys_to_remove = set()
    all_keys = list(unique_map.keys())
    for k in all_keys:
        if k.endswith("-ACIK-SAHA"):
            generic_comp = unique_map[k]
            for other_k in all_keys:
                if other_k != k and not other_k.endswith("-ACIK-SAHA"):
                    specific_comp = unique_map[other_k]
                    if is_generic_outdoor_duplicate_of_specific(
                        k, generic_comp.start_date, generic_comp.end_date, generic_comp.city,
                        other_k, specific_comp.start_date, specific_comp.end_date, specific_comp.city,
                    ):
                        if generic_comp.start_date == specific_comp.start_date and generic_comp.end_date > specific_comp.end_date:
                            specific_comp.end_date = generic_comp.end_date
                        if extract_primary_city_slug(generic_comp.city, generic_comp.country_name) and not extract_primary_city_slug(specific_comp.city, specific_comp.country_name):
                            specific_comp.city = generic_comp.city
                        specific_comp.content_hash = compute_content_hash(specific_comp)
                        keys_to_remove.add(k)
                        break

    for rk in keys_to_remove:
        unique_map.pop(rk, None)

    # Üçüncü Aşama: Aynı ülke ve aynı başlangıç tarihine (start_date) sahip olup
    # aynı başlığı veya aynı şehri paylaşan kayıtları (farklı kanonik anahtar üretilmiş olsa bile) tekilleştir.
    by_date_country: dict[tuple[str, str], List[str]] = {}
    for k, c in unique_map.items():
        dc_key = ((c.country or "").upper(), (c.start_date or "")[:10])
        by_date_country.setdefault(dc_key, []).append(k)

    extra_remove = set()
    for dc_key, k_list in by_date_country.items():
        if len(k_list) < 2:
            continue
        # Kanonik ulusal/uluslararası anahtarları (-MASTERLAR-, WORLD-, EUROPE-, BALKAN-, NORDIC-, BALTIC-) öncele
        k_list_sorted = sorted(
            k_list,
            key=lambda x: (
                0 if any(p in x for p in ("-MASTERLAR-", "WORLD-", "EUROPE-", "BALKAN-", "NORDIC-", "BALTIC-")) else 1,
                -(int(getattr(unique_map[x], "trust_level", 2) or 2)),
            ),
        )
        for i in range(len(k_list_sorted)):
            ki = k_list_sorted[i]
            if ki in extra_remove:
                continue
            ci = unique_map[ki]
            ti_norm = normalize_text(ci.title)
            city_i = extract_primary_city_slug(ci.city, ci.country_name)
            for j in range(i + 1, len(k_list_sorted)):
                kj = k_list_sorted[j]
                if kj in extra_remove:
                    continue
                cj = unique_map[kj]
                tj_norm = normalize_text(cj.title)
                city_j = extract_primary_city_slug(cj.city, cj.country_name)
                if ti_norm == tj_norm or (city_i and city_i == city_j):
                    extra_remove.add(kj)

    for rk in extra_remove:
        unique_map.pop(rk, None)

    return list(unique_map.values())


def compute_content_hash(comp: Competition) -> str:
    """Yarışmanın kritik alanlarının (Başlık, Tarihler, Şehir, Ülke, Kapsam, Durum) SHA-256 özetini üretir."""
    payload = f"{comp.title.strip()}|{comp.start_date}|{comp.end_date}|{comp.city.strip()}|{comp.country.strip()}|{comp.scope}|{comp.status}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def evaluate_change(existing: Optional[dict], incoming: Competition) -> Tuple[str, bool]:
    """Değişiklik analizi yapar ve kaynak güvenilirlik hiyerarşisini (trust_level) uygular."""
    if not existing:
        return "NEW", True

    ex_trust = int(existing.get("trust_level", 2) or 2)
    in_trust = int(getattr(incoming, "trust_level", 2) or 2)

    ex_start = existing.get("start_date", "")
    ex_end = existing.get("end_date", "")
    raw_ex_city = str(existing.get("city", "") or "")
    raw_ex_country = str(existing.get("country", "") or "").upper()
    title_low = (incoming.title or "").lower()

    # Eski kayıtta "kansai" olmayan bir Masters Games için yanlışlıkla Kansai/JP kalmışsa bunu koruma
    is_stale_kansai = (
        ("kansai" in raw_ex_city.lower() or raw_ex_country == "JP")
        and ("masters games" in title_low or "wmg" in title_low)
        and "kansai" not in title_low
    )
    ex_city = "" if is_stale_kansai else extract_primary_city_slug(raw_ex_city, existing.get("country_name", ""))
    in_city = extract_primary_city_slug(incoming.city, incoming.country_name)

    # Elle/resmi kaynaktan doğrulanmış kayıtlar (Firestore'da verified=True) kilitlidir:
    # tarama motoru tarih ve ülke bilgisini değiştiremez; yalnızca mevcut şehir ülke adı yer tutucusuysa ("İspanya" vb.) kesinleşen şehri tamamlayabilir.
    if existing.get("verified") is True:
        incoming.start_date = ex_start or incoming.start_date
        incoming.end_date = ex_end or ex_start or incoming.end_date
        if ex_city or not in_city:
            if raw_ex_city:
                incoming.city = raw_ex_city
        incoming.country = existing.get("country", incoming.country)
        incoming.country_name = existing.get("country_name", incoming.country_name)
        incoming.trust_level = max(ex_trust, 3)
        incoming.verified = True
        incoming.content_hash = compute_content_hash(incoming)
        if not ex_city and in_city:
            return "LOCATION_CHANGED", True
        return "UNCHANGED", False

    # Eğer veritabanındaki kayıt daha yüksek güven seviyesine sahipse (örn. trust_level=3 Resmi PDF/API/OpenTrack),
    # daha düşük güvenli bir kaynak (trust_level=1 veya 2) tarih veya konumu ezemez.
    if ex_trust > in_trust and not is_stale_kansai:
        if ex_start:
            incoming.start_date = ex_start
            incoming.end_date = ex_end or ex_start
        if ex_city:
            incoming.city = existing.get("city", incoming.city)
            incoming.country = existing.get("country", incoming.country)
            incoming.country_name = existing.get("country_name", incoming.country_name)
            in_city = ex_city
        incoming.trust_level = ex_trust
        incoming.content_hash = compute_content_hash(incoming)

    if ex_start == incoming.start_date and ex_end > ex_start and incoming.end_date == incoming.start_date:
        incoming.end_date = ex_end
        incoming.content_hash = compute_content_hash(incoming)

    # Mevcut kayıtta geçerli bir şehir varken yeni gelen kayıtta şehir belirtilmemişse mevcut konumu koru
    # ANCAK 2027+ İtalya (FIDAL Planning PDF) veya TAF Resmi PDF (trust_level=3, YBD) gibi resmi tabloda şehri
    # henüz açıklanmamış (in_city == "") ve mevcut kaydı verified=False olan yarışmalarda eski taslak şehrini koruma!
    is_unconfirmed_future_pdf_city = (
        not in_city
        and incoming.start_date >= "2027-01-01"
        and (
            (incoming.country == "IT" and ex_city not in ("como", "ancona", "taranto", "imperia", "notaresco", "catania"))
            or (incoming.country == "TR" and in_trust >= 3 and incoming.federation == "TAF")
        )
    )
    if ex_city and not in_city and not is_unconfirmed_future_pdf_city:
        incoming.city = existing.get("city", incoming.city)
        incoming.country = existing.get("country", incoming.country)
        incoming.country_name = existing.get("country_name", incoming.country_name)
        incoming.content_hash = compute_content_hash(incoming)
        in_city = ex_city

    # Mevcut kayıttaki şartname PDF bağlantısını veya daha detaylı web bağlantısını koru
    ex_reg = existing.get("regulations_url")
    if ex_reg and not incoming.regulations_url:
        incoming.regulations_url = ex_reg
    ex_web = str(existing.get("website_url", "") or "")
    if len(ex_web) > len(incoming.website_url or ""):
        incoming.website_url = ex_web

    existing_hash = existing.get("content_hash", "")
    new_hash = incoming.content_hash

    if existing_hash == new_hash:
        # Eğer sadece regulations_url eklendiyse sessiz güncelleme yap (bildirim atmadan)
        if incoming.regulations_url and incoming.regulations_url != ex_reg:
            return "UPDATED", False
        return "UNCHANGED", False

    date_changed = (
        existing.get("start_date") != incoming.start_date
        or existing.get("end_date") != incoming.end_date
    )

    location_changed = (
        existing.get("country") != incoming.country
        or (ex_city != in_city and bool(in_city))
    )

    if date_changed:
        return "DATE_CHANGED", True

    if location_changed:
        return "LOCATION_CHANGED", True

    return "UPDATED", False
