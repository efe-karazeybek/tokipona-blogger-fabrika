import os
import sys
import subprocess
import re
import json
import base64
import random
import time
import urllib.request
from datetime import datetime, timezone

try:
    from fontTools.ttLib import TTFont
    from fontTools.pens.svgPathPen import SVGPathPen
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "fonttools"])
    from fontTools.ttLib import TTFont
    from fontTools.pens.svgPathPen import SVGPathPen

from google import genai
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

# 120 Klasik pu Kelimesi
PU_KELIMELER = [
    "a", "akesi", "ala", "alasa", "ale", "anpa", "ante", "anu", "awen", "e",
    "en", "esun", "ijo", "ike", "ilo", "insa", "jaki", "jan", "jelo", "jo",
    "kala", "kalama", "kama", "kasi", "ken", "kepeken", "kili", "kiwen", "ko",
    "kon", "kule", "kulupu", "kute", "la", "lape", "laso", "lawa", "len", "lete",
    "li", "lili", "linja", "lipu", "loje", "lon", "luka", "lukin", "lupa", "ma",
    "mama", "mani", "meli", "mi", "mije", "moku", "moli", "monsi", "mu", "mun",
    "musi", "mute", "nanpa", "nasa", "nasin", "nena", "ni", "nimi", "noka", "o",
    "olin", "ona", "open", "pakala", "pali", "palisa", "pan", "pana", "pi", "pilin",
    "pimeja", "pini", "pipi", "poka", "poki", "pona", "pu", "sama", "seli", "selo",
    "seme", "sewi", "sijelo", "sike", "sin", "sina", "sinpin", "sitelen", "sona",
    "soweli", "suli", "suno", "supa", "suwi", "tan", "taso", "tawa", "telo", "tenpo",
    "toki", "tomo", "tu", "unpa", "uta", "utala", "walo", "wan", "waso", "wawa",
    "weka", "wile"
]

# Genişletilmiş Sözlük (nimi ku suli + yaygın nimi sin / Linku listesi)
GENISLETILMIS_KELIMELER = [
    "tonsi", "kin", "namako", "kipisi", "leko", "monsuta", "jasima",
    "kijetesantakalu", "soko", "meso", "epiku", "kokosila", "lanpan",
    "n", "misikeke", "ku", "majuna", "powe", "apeja", "pake", "po",
    "san", "soto", "teje", "unu", "wa", "linluwi", "su", "oke",
    "kapesi", "mulapisu", "pata", "peto", "polinpin", "samu", "taki",
    "te", "to", "usawi", "wekama", "yupekosi"
]

TUM_SOZLUK = PU_KELIMELER + GENISLETILMIS_KELIMELER

# UCSUR Resmi Sitelen Pona Unicode Kod Noktaları
UCSUR_KODLARI = {
    "a": 0xF1900, "akesi": 0xF1901, "ala": 0xF1902, "alasa": 0xF1903, "ale": 0xF1904, "ali": 0xF1904,
    "anpa": 0xF1905, "ante": 0xF1906, "anu": 0xF1907, "awen": 0xF1908, "e": 0xF1909, "en": 0xF190A,
    "esun": 0xF190B, "ijo": 0xF190C, "ike": 0xF190D, "ilo": 0xF190E, "insa": 0xF190F, "jaki": 0xF1910,
    "jan": 0xF1911, "jelo": 0xF1912, "jo": 0xF1913, "kala": 0xF1914, "kalama": 0xF1915, "kama": 0xF1916,
    "kasi": 0xF1917, "ken": 0xF1918, "kepeken": 0xF1919, "kili": 0xF191A, "kiwen": 0xF191B, "ko": 0xF191C,
    "kon": 0xF191D, "kule": 0xF191E, "kulupu": 0xF191F, "kute": 0xF1920, "la": 0xF1921, "lape": 0xF1922,
    "laso": 0xF1923, "lawa": 0xF1924, "len": 0xF1925, "lete": 0xF1926, "li": 0xF1927, "lili": 0xF1928,
    "linja": 0xF1929, "lipu": 0xF192A, "loje": 0xF192B, "lon": 0xF192C, "luka": 0xF192D, "lukin": 0xF192E,
    "lupa": 0xF192F, "ma": 0xF1930, "mama": 0xF1931, "mani": 0xF1932, "meli": 0xF1933, "mi": 0xF1934,
    "mije": 0xF1935, "moku": 0xF1936, "moli": 0xF1937, "monsi": 0xF1938, "mu": 0xF1939, "mun": 0xF193A,
    "musi": 0xF193B, "mute": 0xF193C, "nanpa": 0xF193D, "nasa": 0xF193E, "nasin": 0xF193F, "nena": 0xF1940,
    "ni": 0xF1941, "nimi": 0xF1942, "noka": 0xF1943, "o": 0xF1944, "olin": 0xF1945, "ona": 0xF1946,
    "open": 0xF1947, "pakala": 0xF1948, "pali": 0xF1949, "palisa": 0xF194A, "pan": 0xF194B, "pana": 0xF194C,
    "pi": 0xF194D, "pilin": 0xF194E, "pimeja": 0xF194F, "pini": 0xF1950, "pipi": 0xF1951, "poka": 0xF1952,
    "poki": 0xF1953, "pona": 0xF1954, "pu": 0xF1955, "sama": 0xF1956, "seli": 0xF1957, "selo": 0xF1958,
    "seme": 0xF1959, "sewi": 0xF195A, "sijelo": 0xF195B, "sike": 0xF195C, "sin": 0xF195D, "sina": 0xF195E,
    "sinpin": 0xF195F, "sitelen": 0xF1960, "sona": 0xF1961, "soweli": 0xF1962, "suli": 0xF1963, "suno": 0xF1964,
    "supa": 0xF1965, "suwi": 0xF1966, "tan": 0xF1967, "taso": 0xF1968, "tawa": 0xF1969, "telo": 0xF196A,
    "tenpo": 0xF196B, "toki": 0xF196C, "tomo": 0xF196D, "tu": 0xF196E, "unpa": 0xF196F, "uta": 0xF1970,
    "utala": 0xF1971, "walo": 0xF1972, "wan": 0xF1973, "waso": 0xF1974, "wawa": 0xF1975, "weka": 0xF1976,
    "wile": 0xF1977, "namako": 0xF1978, "kin": 0xF1979, "oko": 0xF197A, "kipisi": 0xF197B, "leko": 0xF197C,
    "monsuta": 0xF197D, "tonsi": 0xF197E, "jasima": 0xF197F, "kijetesantakalu": 0xF1980, "soko": 0xF1981,
    "meso": 0xF1982, "epiku": 0xF1983, "kokosila": 0xF1984, "lanpan": 0xF1985, "n": 0xF1986,
    "misikeke": 0xF1987, "ku": 0xF1988, "pake": 0xF19A0, "apeja": 0xF19A1, "majuna": 0xF19A2, "powe": 0xF19A3
}

MODELLER = [
    "gemini-3.5-flash-lite",
    "gemini-3-flash-preview",
    "gemini-2.5-flash-lite"
]

KONU_KATEGORILERI = [
    "Günlük Yaşam ve Minimalizm Felsefesi",
    "Doğa, Hava Durumu ve Mevsimler",
    "Yemek Kültürü ve Mutfak Sohbetleri",
    "Bilim, Uzay ve Teknoloji Kavramları",
    "Seyahat, Yolculuk ve Yeni Yerler Keşfetmek",
    "Duygular, İnsan İlişkileri ve Empati",
    "Kısa Fabl ve Öğretici Hikayeler",
    "Zaman, Geçmiş ve Gelecek Üzerine Düşünceler",
    "Şehir Hayatı, Ulaşım ve Kalabalıklar",
    "Öğrenmek, Bilgi ve Bilgelik",
    "Sanat, Müzik ve Yaratıcılık",
    "Sağlık, Beden ve Zihin Dengesi"
]

YAZI_FORMATLARI = [
    "İki Kişilik Günlük Diyalog (Soru-Cevap Akışlı)",
    "Kısa Öğretici Hikaye / Fabl",
    "Minimalist Felsefe ve Düşünce Denemesi",
    "Pratik Durum Rehberi ve Örnek Cümle Kalıpları"
]

ODAK_GRAMERLER = [
    "'li' edatı ile yüklem kurma ve çoklu yüklemler",
    "'e' edatı ile geçişli fiiller ve nesne kullanımı",
    "'pi' edatı ile tamlama gruplama",
    "'la' edatı ile koşul, zaman ve bağlam cümleleri",
    "'seme' ve 'ala' (fiil + ala + fiil) ile soru sorma",
    "Ön edatlar (tawa, lon, kepeken, tan, sama)",
    "Yardımcı fiiller (wile, ken, sona, kama, awen, lukin)",
    "Sıfat sıralaması ve çok anlamlı kelimelerin bağlamı"
]

STATE_FILE = "hafiza_durumu.json"
FONT_FILE = "sitelen_pona.ttf"
SVG_URI_CACHE = {}
_TTFONT = None

BLOG_STIL_SABLONU = """
<style>
  .sk-makale { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; line-height: 1.75; color: #1e293b; max-width: 100%; }
  .sk-rozet-bar { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 18px; }
  .sk-rozet { background: #e0f2fe; color: #0369a1; font-size: 0.82em; font-weight: 600; padding: 4px 10px; border-radius: 20px; }
  .sk-rozet-mor { background: #f3e8ff; color: #6b21a8; }
  .sk-rozet-yesil { background: #dcfce7; color: #15803d; }
  .sk-kart { background: #f8fafc; border: 1px solid #e2e8f0; border-left: 4px solid #0284c7; padding: 16px 20px; margin: 16px 0; border-radius: 8px; }
  .sk-sitelen { display: flex; flex-direction: column; gap: 14px; color: #0f172a; }
  .sk-sp-satir { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; min-height: 36px; }
  .sk-sp-img { display: inline-block; vertical-align: middle; border: none !important; background: transparent !important; padding: 0 !important; margin: 0 !important; box-shadow: none !important; }
  .sk-sp-kartus { display: inline-flex; align-items: center; gap: 3px; border: 2px solid #0f172a; border-radius: 10px; padding: 2px 7px; margin: 0 2px; background: #ffffff; }
  .sk-sp-kelime-yedek { font-family: monospace; font-size: 0.92em; font-weight: 700; padding: 2px 6px; background: #e2e8f0; border-radius: 4px; color: #0f172a; }
  .sk-latin { font-size: 1.08em; font-weight: 500; color: #1e293b; }
  .sk-tablo { width: 100%; border-collapse: collapse; margin: 14px 0; font-size: 0.95em; }
  .sk-tablo th { background: #0284c7; color: #ffffff; text-align: left; padding: 10px; }
  .sk-tablo td { border-bottom: 1px solid #e2e8f0; padding: 10px; vertical-align: middle; }
  .sk-tablo tr:nth-child(even) { background: #f8fafc; }
  .sk-etiket-pu { background: #e0f2fe; color: #0369a1; padding: 2px 6px; border-radius: 4px; font-size: 0.78em; font-weight: bold; }
  .sk-etiket-ku { background: #fef3c7; color: #b45309; padding: 2px 6px; border-radius: 4px; font-size: 0.78em; font-weight: bold; }
  .sk-quiz { background: #f1f5f9; padding: 16px; border-radius: 10px; margin-top: 20px; border: 1px solid #cbd5e1; }
  .sk-soru { margin-bottom: 14px; padding-bottom: 12px; border-bottom: 1px solid #cbd5e1; }
  .sk-soru:last-child { border-bottom: none; margin-bottom: 0; padding-bottom: 0; }
  .sk-quiz details summary { cursor: pointer; font-weight: 600; color: #0284c7; margin-top: 8px; user-select: none; }
  .sk-ilgili { background: #eff6ff; padding: 15px 18px; border-radius: 8px; margin-top: 22px; border: 1px solid #bfdbfe; }
  .sk-alt-bilgi { margin-top: 22px; padding: 12px; background: #f8fafc; border-top: 2px solid #e2e8f0; font-size: 0.85em; color: #475569; text-align: center; border-radius: 0 0 8px 8px; }
</style>
"""

def font_yukle():
    global _TTFONT
    if _TTFONT is not None:
        return _TTFONT

    if not os.path.exists(FONT_FILE):
        font_urlleri = [
            "https://github.com/kreativekorp/open-relay/raw/master/FairfaxHD/FairfaxHD.ttf",
            "https://github.com/ETBCOR/nasin-nanpa/raw/main/versions/nasin-nanpa-4.0.2.otf",
            "https://github.com/ETBCOR/nasin-nanpa/raw/main/versions/nasin-nanpa-3.1.0.otf",
            "https://github.com/janSame/linja-pona/raw/master/linja-pona-4.9.otf"
        ]
        for u in font_urlleri:
            try:
                req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=20) as resp:
                    veri = resp.read()
                    if len(veri) > 10000:
                        with open(FONT_FILE, "wb") as f:
                            f.write(veri)
                        print(f"Sitelen Pona fontu indirildi: {u}")
                        break
            except Exception as e:
                print(f"Font indirme denemesi başarısız ({u}): {e}")

    if os.path.exists(FONT_FILE):
        try:
            _TTFONT = TTFont(FONT_FILE)
        except Exception as e:
            print(f"Font okuma hatası: {e}")
    return _TTFONT

def sitelen_data_uri_getir(kelime):
    k = kelime.strip().lower()
    if k in SVG_URI_CACHE:
        return SVG_URI_CACHE[k]

    font = font_yukle()
    kod_noktasi = UCSUR_KODLARI.get(k)
    if font is None or kod_noktasi is None:
        SVG_URI_CACHE[k] = None
        return None

    try:
        cmap = font.getBestCmap()
        glif_adi = cmap.get(kod_noktasi)
        if not glif_adi:
            SVG_URI_CACHE[k] = None
            return None

        glif_seti = font.getGlyphSet()
        pen = SVGPathPen(glif_seti)
        glif_seti[glif_adi].draw(pen)
        d = pen.getCommands()
        if not d:
            SVG_URI_CACHE[k] = None
            return None

        upm = font["head"].unitsPerEm
        ascender = font["OS/2"].sTypoAscender if "OS/2" in font else int(upm * 0.8)
        descender = font["OS/2"].sTypoDescender if "OS/2" in font else -int(upm * 0.2)
        yukseklik = ascender - descender
        genislik = font["hmtx"][glif_adi][0] or upm

        svg = (
            f'<svg viewBox="0 0 {genislik} {yukseklik}" xmlns="http://www.w3.org/2000/svg">'
            f'<g transform="translate(0,{ascender}) scale(1,-1)">'
            f'<path d="{d}" fill="#0f172a"/>'
            f'</g></svg>'
        )
        b64 = base64.b64encode(svg.encode("utf-8")).decode("ascii")
        uri = f"data:image/svg+xml;base64,{b64}"
        SVG_URI_CACHE[k] = uri
        return uri
    except Exception as e:
        print(f"Glif çizim hatası ({k}): {e}")
        SVG_URI_CACHE[k] = None
        return None

def kelimeyi_glif_html_yap(kelime, boyut=32):
    uri = sitelen_data_uri_getir(kelime)
    if uri:
        return f'<img class="sk-sp-img" src="{uri}" alt="{kelime}" title="{kelime}" width="{boyut}" height="{boyut}" style="width:{boyut}px;height:{boyut}px;" />'
    return f'<span class="sk-sp-kelime-yedek">{kelime}</span>'

def sitelen_pona_svg_derle(ascii_metin):
    parcalar = re.split(r'<br\s*/?>|\n', ascii_metin, flags=re.IGNORECASE)
    satirlar_html = []

    for satir in parcalar:
        satir = satir.strip()
        if not satir:
            continue
        tokenlar = re.findall(r'\[[^\]]+\]|[a-zA-Z]+', satir)
        satir_oge_html = []
        for tok in tokenlar:
            if tok.startswith("[") and tok.endswith("]"):
                ic_kelimeler = re.findall(r'[a-zA-Z]+', tok[1:-1])
                if ic_kelimeler:
                    kartus_ici = "".join(kelimeyi_glif_html_yap(w, boyut=24) for w in ic_kelimeler)
                    satir_oge_html.append(f'<span class="sk-sp-kartus">{kartus_ici}</span>')
            else:
                satir_oge_html.append(kelimeyi_glif_html_yap(tok, boyut=32))
        if satir_oge_html:
            satirlar_html.append(f'<div class="sk-sp-satir">{"".join(satir_oge_html)}</div>')

    return "".join(satirlar_html)

def hafiza_yukle():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            veri = json.load(f)
            for w in TUM_SOZLUK:
                veri.setdefault("kelime_frekansi", {}).setdefault(w, 0)
            return veri
    return {
        "toplam_yazi": 0,
        "kategori_sayaclari": {k: 0 for k in KONU_KATEGORILERI},
        "gramer_sayaclari": {g: 0 for g in ODAK_GRAMERLER},
        "format_sayaclari": {fmt: 0 for fmt in YAZI_FORMATLARI},
        "kelime_frekansi": {w: 0 for w in TUM_SOZLUK},
        "arsiv": []
    }

def hafiza_kaydet(hafiza):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(hafiza, f, ensure_ascii=False, indent=2)

def en_az_islenen_sec(sayac_sozlugu, aday_listesi):
    for aday in aday_listesi:
        sayac_sozlugu.setdefault(aday, 0)
    min_deger = min(sayac_sozlugu[a] for a in aday_listesi)
    en_azlar = [a for a in aday_listesi if sayac_sozlugu[a] == min_deger]
    return random.choice(en_azlar)

def hedef_kelimeleri_sec(hafiza):
    frekanslar = hafiza.get("kelime_frekansi", {})
    sirali_pu = sorted(PU_KELIMELER, key=lambda w: (frekanslar.get(w, 0), random.random()))
    sirali_genis = sorted(GENISLETILMIS_KELIMELER, key=lambda w: (frekanslar.get(w, 0), random.random()))
    return sirali_pu[:3] + sirali_genis[:2]

def gemini_cagir(prompt, json_modu=True):
    anahtarlar = [
        os.environ.get("GEMINI_API_KEY"),
        os.environ.get("GEMINI_API_KEY_2")
    ]
    anahtarlar = [k for k in anahtarlar if k]
    if not anahtarlar:
        raise RuntimeError("Hiçbir GEMINI_API_KEY tanımlanmamış!")

    son_hata = None
    for anahtar in anahtarlar:
        client = genai.Client(api_key=anahtar)
        for model_adi in MODELLER:
            for deneme in range(2):
                try:
                    config = {"response_mime_type": "application/json"} if json_modu else {}
                    response = client.models.generate_content(
                        model=model_adi,
                        contents=prompt,
                        config=config
                    )
                    print(f"Başarılı üretim -> Model: {model_adi}")
                    return response.text
                except Exception as e:
                    son_hata = e
                    print(f"[{model_adi}] Deneme {deneme+1} hatası: {e}")
                    if "404" in str(e) or "NOT_FOUND" in str(e):
                        break
                    time.sleep(10)
    raise RuntimeError(f"Tüm model ve API anahtarları başarısız oldu: {son_hata}")

def makale_uret_ve_denetle(hafiza):
    kategori = en_az_islenen_sec(hafiza["kategori_sayaclari"], KONU_KATEGORILERI)
    odak_gramer = en_az_islenen_sec(hafiza["gramer_sayaclari"], ODAK_GRAMERLER)
    yazi_formati = en_az_islenen_sec(hafiza["format_sayaclari"], YAZI_FORMATLARI)
    hedef_kelimeler = hedef_kelimeleri_sec(hafiza)
    son_basliklar = [y["baslik"] for y in hafiza["arsiv"][-45:]]

    yazar_prompt = f"""
    Sen uzman bir Toki Pona dilbilimcisi, sitelen pona eğitmeni ve 'Serbest Kürsü' blog yazarısın.
    Bu, serinin {hafiza['toplam_yazi'] + 1}. yazısıdır.

    Parametreler:
    - Kategori: {kategori}
    - Yazı Formatı: {yazi_formati}
    - Özel Gramer Odağı: {odak_gramer}
    - Metinde Mutlaka Geçmesi Gereken 5 Hedef Kelime (3 klasik pu + 2 genişletilmiş nimi ku/sin): {hedef_kelimeler}
    - Daha Önce İşlenen Başlıklar (kesinlikle tekrar etme): {son_basliklar}

    Kurallar:
    1. Toki Pona (pu + nimi ku suli + Linku yaygın nimi sin) dilbilgisine %100 sadık kal. Özel isimler dışında büyük harf kullanma.
    2. Verilen 5 hedef kelimenin TAMAMINI metinde doğal ve doğru dilbilgisiyle kullan.
    3. Diyalog formatı seçildiyse konuşmacıları 'jan A:' ve 'jan B:' şeklinde ayır.
    4. 'sitelen_pona_ascii' alanına Toki Pona metninin tamamını SADECE küçük harflerle, noktalama işareti OLMADAN yaz (satır başları için <br> kullan, özel isim varsa [t e l i] gibi köşeli parantez içinde her harf için geçerli bir Toki Pona kelimesi kullan).
    5. 'sozluk_ve_gramer' tablosunda SADECE metinde bizzat geçen kelimeleri açıkla; metinde hiç geçmeyen bir kelimeyi tabloya koyma. 'katman' alanına klasik 120 kelimedeyse 'pu', dışındaysa 'nimi ku / sin' yaz.
    6. 'mini_test' bölümünde 3 adet öğretici, çeldiricileri mantıklı çoktan seçmeli soru üret.

    SADECE aşağıdaki JSON şemasını döndür:
    {{
      "baslik": "Dikkat Çekici Türkçe ve Toki Pona Başlık",
      "etiketler": ["Toki Pona", "Sitelen Pona", "Dil Öğrenimi", "{kategori.split()[0]}"],
      "giris_turkce": "Okuru içine çeken 2-3 cümlelik Türkçe giriş ve yazının gramer/kelime hedefi.",
      "toki_pona_latin": "Noktalama işaretli, akıcı 3 paragraflık Toki Pona metni (HTML <br> ile paragraf ayır).",
      "sitelen_pona_ascii": "toki_pona_latin metninin noktalama isaretsiz, tamamen kucuk harfli hali (HTML <br> ile paragraf ayır).",
      "turkce_ceviri": "Metnin doğal ve akıcı Türkçe tam çevirisi (HTML <br> ile paragraf ayır).",
      "cumle_analizi": [
        {{"cumle": "Metinden seçilen kritik bir Toki Pona cümlesi", "cozumleme": "Özne / Edat / Yüklem / Nesne kırılımı ve Türkçe mantığı"}}
      ],
      "sozluk_ve_gramer": [
        {{"kelime": "kelime", "katman": "pu veya nimi ku / sin", "tur": "İsim / Fiil / Sıfat / Edat", "anlam": "Türkçe anlamı"}}
      ],
      "mini_test": [
        {{
          "soru": "Soru metni",
          "secenekler": ["A) ...", "B) ...", "C) ..."],
          "dogru_cevap": "B) ...",
          "aciklama": "Neden doğru olduğunun kısa açıklaması."
        }}
      ]
    }}
    """
    taslak_metin = gemini_cagir(yazar_prompt, json_modu=True)

    denetci_prompt = f"""
    Sen titiz bir Toki Pona (pu + ku + Linku sözlüğü) baş editörü ve sitelen pona kalite kontrol uzmanısın.
    Aşağıdaki JSON taslağını denetle ve hataları sessizce düzelt:
    1. Toki Pona metninde eksik 'li' veya 'e' edatı, yanlış 'pi' kullanımı veya cümle dizilimi hatası varsa düzelt. Hedef kelimelerin ({hedef_kelimeler}) hepsinin metinde geçtiğinden emin ol.
    2. 'sitelen_pona_ascii' alanında nokta, virgül, soru işareti, ünlem, iki nokta veya büyük harf kalmışsa hepsini temizle. Kartuş [...] içinde sadece geçerli Toki Pona kelimeleri bulunsun.
    3. 'sozluk_ve_gramer' tablosunda metinde geçmeyen herhangi bir kelime varsa çıkar.
    4. 'mini_test' içindeki 'dogru_cevap' alanının 'secenekler' listesindeki şıklardan biriyle birebir aynı olduğunu doğrula.
    5. Türkçe anlatım bozukluklarını akıcı hale getir.

    Taslak JSON:
    {taslak_metin}

    Düzeltilmiş son JSON çıktısını SADECE geçerli JSON olarak döndür.
    """
    final_metin = gemini_cagir(denetci_prompt, json_modu=True)
    veri = json.loads(final_metin)

    veri["_secilen_kategori"] = kategori
    veri["_secilen_gramer"] = odak_gramer
    veri["_secilen_format"] = yazi_formati
    veri["_hedef_kelimeler"] = hedef_kelimeler
    return veri

def ilgili_yazilar_html(hafiza, mevcut_kategori):
    adaylar = [y for y in hafiza["arsiv"] if y.get("url")]
    if not adaylar:
        return ""
    ayni_kategori = [y for y in adaylar if y.get("kategori") == mevcut_kategori]
    secilenler = random.sample(ayni_kategori, min(2, len(ayni_kategori)))
    if len(secilenler) < 2:
        kalanlar = [y for y in adaylar if y not in secilenler]
        secilenler += random.sample(kalanlar, min(2 - len(secilenler), len(kalanlar)))
    linkler = "".join(
        f"<li><a href='{y['url']}' target='_blank'>{y['baslik']}</a></li>"
        for y in secilenler
    )
    return f"""
    <div class="sk-ilgili">
      <h4>🔗 Serbest Kürsü'de Okumaya Devam Et</h4>
      <ul>{linkler}</ul>
    </div>
    """

def html_derle(veri, hafiza):
    sozluk_satirlari = ""
    for item in veri.get("sozluk_ve_gramer", []):
        kelime_str = item.get("kelime", "").strip()
        saf_kelime = kelime_str.lower().split()[0] if kelime_str else ""
        glif_ikon = kelimeyi_glif_html_yap(saf_kelime, boyut=24) if saf_kelime else ""
        if saf_kelime in PU_KELIMELER:
            etiket = '<span class="sk-etiket-pu">pu</span>'
        else:
            etiket = '<span class="sk-etiket-ku">nimi ku / sin</span>'
        sozluk_satirlari += (
            f"<tr><td>{glif_ikon} <b>{kelime_str}</b> {etiket}</td>"
            f"<td><i>{item.get('tur','')}</i></td>"
            f"<td>{item.get('anlam','')}</td></tr>"
        )

    cumle_satirlari = "".join(
        f"<li><b>{c.get('cumle','')}</b><br><span style='color:#475569;'>↳ {c.get('cozumleme','')}</span></li>"
        for c in veri.get("cumle_analizi", [])
    )

    quiz_html = ""
    for i, q in enumerate(veri.get("mini_test", []), 1):
        secenekler_str = "<br>".join(q.get("secenekler", []))
        quiz_html += f"""
        <div class="sk-soru">
          <p><b>Soru {i}:</b> {q['soru']}</p>
          <p>{secenekler_str}</p>
          <details>
            <summary>Cevabı ve Açıklamayı Göster</summary>
            <p style="margin-top:6px; color:#15803d;"><b>Doğru Cevap:</b> {q['dogru_cevap']}<br><i>{q['aciklama']}</i></p>
          </details>
        </div>
        """

    sitelen_svg_blok = sitelen_pona_svg_derle(veri['sitelen_pona_ascii'])
    islenen_kelime_sayisi = sum(1 for v in hafiza["kelime_frekansi"].values() if v > 0)
    kapsam_yuzdesi = min(100, round((islenen_kelime_sayisi / len(TUM_SOZLUK)) * 100))
    ic_linkler = ilgili_yazilar_html(hafiza, veri["_secilen_kategori"])

    return f"""
    {BLOG_STIL_SABLONU}
    <div class="sk-makale">
      <div class="sk-rozet-bar">
        <span class="sk-rozet">📂 {veri['_secilen_kategori']}</span>
        <span class="sk-rozet sk-rozet-mor">🧩 {veri['_secilen_format']}</span>
        <span class="sk-rozet sk-rozet-yesil">🎯 Odak (pu + ku): {', '.join(veri['_hedef_kelimeler'])}</span>
      </div>

      <p>{veri['giris_turkce']}</p>

      <h3>✍️ Sitelen Pona (Hiyeroglif Yazım)</h3>
      <div class="sk-kart">
        <div class="sk-sitelen">{sitelen_svg_blok}</div>
      </div>

      <h3>📖 Toki Pona (Latin Alfabesi)</h3>
      <div class="sk-kart sk-latin">
        <p>{veri['toki_pona_latin']}</p>
      </div>

      <h3>🇹🇷 Türkçe Çevirisi</h3>
      <p>{veri['turkce_ceviri']}</p>

      <h3>🔍 Cümle Yapısı Çözümlemesi</h3>
      <ul>
        {cumle_satirlari}
      </ul>

      <h3>📚 Kelime ve Gramer Tablosu</h3>
      <table class="sk-tablo">
        <thead>
          <tr><th>Kelime</th><th>Tür</th><th>Anlamı</th></tr>
        </thead>
        <tbody>
          {sozluk_satirlari}
        </tbody>
      </table>

      <h3>🧠 Kendini Test Et (Mini Alıştırma)</h3>
      <div class="sk-quiz">
        {quiz_html}
      </div>

      {ic_linkler}

      <div class="sk-alt-bilgi">
        Serbest Kürsü Toki Pona Külliyatı • Bölüm #{hafiza['toplam_yazi'] + 1} • Genişletilmiş Sözlük Kapsamı: %{kapsam_yuzdesi} ({islenen_kelime_sayisi}/{len(TUM_SOZLUK)} kelime)
      </div>
    </div>
    """

def blogger_yayinla(makale, hafiza):
    creds = Credentials(
        token=None,
        refresh_token=os.environ["BLOGGER_REFRESH_TOKEN"],
        token_uri="https://oauth2.googleapis.com/token",
        client_id=os.environ["BLOGGER_CLIENT_ID"],
        client_secret=os.environ["BLOGGER_CLIENT_SECRET"]
    )
    service = build("blogger", "v3", credentials=creds)

    kat = makale["_secilen_kategori"]
    grm = makale["_secilen_gramer"]
    fmt = makale["_secilen_format"]

    for k in makale.get("_hedef_kelimeler", []):
        hafiza["kelime_frekansi"][k] = hafiza["kelime_frekansi"].get(k, 0) + 1
    for item in makale.get("sozluk_ve_gramer", []):
        kelime = item.get("kelime", "").strip().lower().split()[0]
        if kelime:
            hafiza["kelime_frekansi"][kelime] = hafiza["kelime_frekansi"].get(kelime, 0) + 1

    html_govde = html_derle(makale, hafiza)

    post_body = {
        "kind": "blogger#post",
        "title": makale["baslik"],
        "content": html_govde,
        "labels": makale["etiketler"]
    }

    sonuc = service.posts().insert(
        blogId=os.environ["BLOGGER_BLOG_ID"],
        body=post_body,
        isDraft=False
    ).execute()

    yayin_url = sonuc.get("url", "")
    print(f"Başarıyla yayınlandı: {yayin_url}")

    hafiza["toplam_yazi"] += 1
    hafiza["kategori_sayaclari"][kat] = hafiza["kategori_sayaclari"].get(kat, 0) + 1
    hafiza["gramer_sayaclari"][grm] = hafiza["gramer_sayaclari"].get(grm, 0) + 1
    hafiza["format_sayaclari"][fmt] = hafiza["format_sayaclari"].get(fmt, 0) + 1

    hafiza["arsiv"].append({
        "no": hafiza["toplam_yazi"],
        "tarih": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "kategori": kat,
        "format": fmt,
        "gramer": grm,
        "baslik": makale["baslik"],
        "url": yayin_url
    })
    hafiza_kaydet(hafiza)

if __name__ == "__main__":
    mevcut_hafiza = hafiza_yukle()
    yeni_makale = makale_uret_ve_denetle(mevcut_hafiza)
    blogger_yayinla(yeni_makale, mevcut_hafiza)
