import os
import sys
import subprocess
import re
import json
import base64
import random
import time
import urllib.request
import urllib.parse
from datetime import datetime, timezone

try:
    from fontTools.ttLib import TTFont
    from fontTools.pens.svgPathPen import SVGPathPen
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "fonttools"])
    from fontTools.ttLib import TTFont
    from fontTools.pens.svgPathPen import SVGPathPen

from google import genai
from google.genai import types
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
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

GORSEL_TARZLARI = [
    "warm Studio Ghibli inspired watercolor and gouache storybook illustration, soft natural lighting, lush atmospheric details, no text",
    "minimalist geometric ukiyo-e and Moebius inspired editorial art, crisp ink lines, rich muted palette, atmospheric depth, no text",
    "cozy hand-painted digital fantasy concept art, glowing lanterns, misty landscapes, expressive brushwork, no text",
    "retro sci-fi and mystical botanical illustration, clean composition, cinematic color grading, no text"
]

EVREN_KARAKTERLERI = [
    {"ad": "jan Keli", "kartus": "[kasi epiku lili]", "rol": "Meraklı haritacı ve antik glif avcısı; sırt çantasında taş tabletler ve sıcak bitki çayı taşır."},
    {"ad": "soweli Pona", "kartus": "[pona olin nasa a]", "rol": "Sisli ormanların bilge kızıl tilkisi; kısa bilmecelerle konuşur ve yolunu kaybedenlere rehberlik eder."},
    {"ad": "jan Sona", "kartus": "[suno open nasin a]", "rol": "Yüksek dağ gözlemevinde yaşayan yıldız ve hava gözlemcisi; gökyüzündeki işaretleri okur."},
    {"ad": "kala Lupa", "kartus": "[lukin unpa pali a]", "rol": "Derin mercan mağaralarının gezgini; su altı kalıntılarından unutulmuş hikayeler çıkarır."},
    {"ad": "jan Tawa", "kartus": "[tawa awen wawa a]", "rol": "Rüzgar gemisiyle adalar arasında mektup ve nadir baharatlar taşıyan gezgin hikaye anlatıcısı."}
]

TUR_VE_ATMOSFERLER = [
    "Gizem ve Keşif Hikayesi (3 Sahneden Oluşan Soluksuz Anlatı)",
    "Bilim Kurgu ve Yıldızlararası Yolculuk Öyküsü (3 Sahneden Oluşan Atmosferik Bilim Kurgu)",
    "Doğa, Büyülü Gerçekçilik ve Masalsı Fabl (3 Sahneden Oluşan Derinlikli Masal)",
    "Felsefi Yolculuk ve İnsan Psikolojisi Hikayesi (3 Sahneden Oluşan Düşündürücü Anlatı)",
    "Günlük Yaşam, Zanaat ve Gizli Şehir Efsanesi (3 Sahneden Oluşan Sıcak Hikaye)"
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
  .sk-dergi { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; line-height: 1.8; color: #1e293b; max-width: 100%; }
  .sk-ust-etiketler { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 16px; }
  .sk-rozet { background: #e0f2fe; color: #0369a1; font-size: 0.82em; font-weight: 600; padding: 5px 12px; border-radius: 20px; }
  .sk-rozet-mor { background: #f3e8ff; color: #6b21a8; }
  .sk-rozet-yesil { background: #dcfce7; color: #15803d; }
  .sk-rozet-turuncu { background: #ffedd5; color: #c2410c; }

  .sk-kapak-kutu { position: relative; margin: 16px 0 24px 0; border-radius: 14px; overflow: hidden; box-shadow: 0 10px 25px rgba(15, 23, 42, 0.14); border: 1px solid #cbd5e1; background: #0f172a; }
  .sk-kapak-img { width: 100% !important; height: auto !important; display: block !important; margin: 0 !important; padding: 0 !important; border: none !important; }
  .sk-kapak-alt { background: #0f172a; color: #f8fafc; padding: 12px 18px; font-size: 0.9em; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; }

  .sk-onceki-ozet { background: linear-gradient(135deg, #fefce8 0%, #fef3c7 100%); border-left: 4px solid #d97706; padding: 14px 18px; border-radius: 8px; margin-bottom: 20px; font-size: 0.95em; color: #78350f; }
  .sk-giris { font-size: 1.08em; color: #334155; margin-bottom: 22px; }

  .sk-sahne { background: #ffffff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 20px; margin: 22px 0; box-shadow: 0 4px 12px rgba(15, 23, 42, 0.04); }
  .sk-sahne-baslik { font-size: 1.15em; font-weight: 700; color: #0369a1; margin: 0 0 14px 0; padding-bottom: 8px; border-bottom: 2px solid #e0f2fe; display: flex; align-items: center; gap: 8px; }

  .sk-interlinear-kutu { background: #f8fafc; border: 1px solid #cbd5e1; border-left: 4px solid #0284c7; border-radius: 8px; padding: 14px 16px; margin-bottom: 14px; }
  .sk-interlinear-etiket { font-size: 0.78em; font-weight: 700; text-transform: uppercase; letter-spacing: 0.6px; color: #0284c7; margin-bottom: 10px; }
  .sk-sp-satir { display: flex; flex-wrap: wrap; align-items: flex-end; gap: 8px 6px; margin-bottom: 10px; }
  .sk-sp-satir:last-child { margin-bottom: 0; }
  .sk-glif-hucre { display: inline-flex; flex-direction: column; align-items: center; justify-content: flex-end; padding: 3px 4px; border-radius: 6px; background: #ffffff; border: 1px solid #e2e8f0; min-width: 36px; }
  .sk-glif-alt-yazi { font-size: 0.72em; font-weight: 600; color: #475569; margin-top: 2px; line-height: 1.1; font-family: monospace; }
  .sk-sp-img { display: block !important; border: none !important; background: transparent !important; padding: 0 !important; margin: 0 !important; box-shadow: none !important; }
  .sk-sp-kartus { display: inline-flex; align-items: center; gap: 3px; border: 2px solid #0f172a; border-radius: 10px; padding: 2px 6px; background: #ffffff; }
  .sk-sp-kelime-yedek { font-family: monospace; font-size: 0.9em; font-weight: 700; padding: 4px 6px; background: #e2e8f0; border-radius: 4px; color: #0f172a; }

  .sk-latin-blok { font-size: 1.05em; font-weight: 600; color: #0f172a; background: #f1f5f9; padding: 12px 16px; border-radius: 8px; margin-bottom: 12px; }
  .sk-tr-blok { font-size: 1.02em; color: #1e293b; padding: 4px 2px; }

  .sk-siir-kutu { background: linear-gradient(135deg, #f5f3ff 0%, #ede9fe 100%); border: 1px solid #ddd6fe; border-left: 5px solid #7c3aed; border-radius: 12px; padding: 20px; margin: 24px 0; }
  .sk-siir-baslik { color: #5b21b6; font-weight: 700; font-size: 1.12em; margin: 0 0 12px 0; }

  .sk-senaryo-kutu { background: #f0fdf4; border: 1px solid #bbf7d0; border-left: 5px solid #16a34a; border-radius: 12px; padding: 20px; margin: 24px 0; }
  .sk-senaryo-secim { background: #ffffff; border: 1px solid #dcfce7; border-radius: 8px; padding: 10px 14px; margin-top: 10px; }
  .sk-senaryo-secim summary { cursor: pointer; font-weight: 700; color: #15803d; user-select: none; }

  .sk-muhur-kutu { text-align: center; background: #0f172a; color: #f8fafc; border-radius: 14px; padding: 24px 18px; margin: 26px 0; }
  .sk-muhur-cerceve { display: inline-flex; flex-wrap: wrap; justify-content: center; align-items: center; gap: 8px; background: #ffffff; padding: 14px 22px; border-radius: 14px; border: 3px solid #38bdf8; margin: 12px 0; }

  .sk-tablo { width: 100%; border-collapse: collapse; margin: 14px 0; font-size: 0.95em; }
  .sk-tablo th { background: #0284c7; color: #ffffff; text-align: left; padding: 10px; }
  .sk-tablo td { border-bottom: 1px solid #e2e8f0; padding: 10px; vertical-align: middle; }
  .sk-tablo tr:nth-child(even) { background: #f8fafc; }
  .sk-etiket-pu { background: #e0f2fe; color: #0369a1; padding: 2px 6px; border-radius: 4px; font-size: 0.78em; font-weight: bold; }
  .sk-etiket-ku { background: #fef3c7; color: #b45309; padding: 2px 6px; border-radius: 4px; font-size: 0.78em; font-weight: bold; }

  .sk-quiz { background: #f1f5f9; padding: 18px; border-radius: 12px; margin-top: 22px; border: 1px solid #cbd5e1; }
  .sk-soru { margin-bottom: 14px; padding-bottom: 12px; border-bottom: 1px solid #cbd5e1; }
  .sk-soru:last-child { border-bottom: none; margin-bottom: 0; padding-bottom: 0; }
  .sk-quiz details summary { cursor: pointer; font-weight: 600; color: #0284c7; margin-top: 8px; user-select: none; }

  .sk-gelecek-bolum { background: #eff6ff; border: 1px dashed #3b82f6; padding: 16px 18px; border-radius: 10px; margin-top: 22px; color: #1e3a8a; }
  .sk-ilgili { background: #f8fafc; padding: 15px 18px; border-radius: 10px; margin-top: 18px; border: 1px solid #e2e8f0; }
  .sk-alt-bilgi { margin-top: 24px; padding: 14px; background: #0f172a; color: #cbd5e1; font-size: 0.85em; text-align: center; border-radius: 10px; }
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

def kelimeyi_glif_html_yap(kelime, boyut=30, alt_yazi_goster=False):
    uri = sitelen_data_uri_getir(kelime)
    if uri:
        img = f'<img class="sk-sp-img" src="{uri}" alt="{kelime}" title="{kelime}" width="{boyut}" height="{boyut}" style="width:{boyut}px;height:{boyut}px;" />'
        if alt_yazi_goster:
            return f'<span class="sk-glif-hucre">{img}<span class="sk-glif-alt-yazi">{kelime.lower()}</span></span>'
        return img
    if alt_yazi_goster:
        return f'<span class="sk-glif-hucre"><span class="sk-sp-kelime-yedek">{kelime}</span></span>'
    return f'<span class="sk-sp-kelime-yedek">{kelime}</span>'

def sitelen_pona_interlinear_derle(ascii_metin, boyut=30, alt_yazi_goster=True):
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
                    kartus_ici = "".join(kelimeyi_glif_html_yap(w, boyut=22, alt_yazi_goster=False) for w in ic_kelimeler)
                    etiket = "".join(w[0].upper() for w in ic_kelimeler)
                    if alt_yazi_goster:
                        satir_oge_html.append(
                            f'<span class="sk-glif-hucre"><span class="sk-sp-kartus">{kartus_ici}</span>'
                            f'<span class="sk-glif-alt-yazi">[{etiket}]</span></span>'
                        )
                    else:
                        satir_oge_html.append(f'<span class="sk-sp-kartus">{kartus_ici}</span>')
            else:
                satir_oge_html.append(kelimeyi_glif_html_yap(tok, boyut=boyut, alt_yazi_goster=alt_yazi_goster))
        if satir_oge_html:
            satirlar_html.append(f'<div class="sk-sp-satir">{"".join(satir_oge_html)}</div>')

    return "".join(satirlar_html)

def blogger_medyaya_yukle(gorsel_bytes, dosya_adi, creds):
    try:
        if not creds.valid:
            creds.refresh(Request())
        upload_url = "https://picasaweb.google.com/data/feed/api/user/default/albumid/default"
        req = urllib.request.Request(
            upload_url,
            data=gorsel_bytes,
            headers={
                "Authorization": f"Bearer {creds.token}",
                "Content-Type": "image/jpeg",
                "Slug": dosya_adi,
                "GData-Version": "2"
            },
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=25) as resp:
            xml_cevap = resp.read().decode("utf-8", errors="ignore")
            eslesme = re.search(r'<media:content[^>]+url=["\']([^"\']+)["\']', xml_cevap)
            if not eslesme:
                eslesme = re.search(r'src=["\'](https://[^"\']+googleusercontent\.com[^"\']+)["\']', xml_cevap)
            if eslesme:
                kalici_url = eslesme.group(1)
                kalici_url = re.sub(r'/s\d+/', '/s1200/', kalici_url)
                print(f"Görsel Blogger sunucusuna kalıcı yüklendi: {kalici_url}")
                return kalici_url
    except Exception as e:
        print(f"Blogger medya yükleme hatası: {e}")
    return None

def gorsel_uret_ve_yukle(sahne_prompt, stil, creds, etiket="kapak", genislik=1280, yukseklik=720):
    tam_prompt = f"{sahne_prompt}, {stil}"
    gorsel_bytes = None

    anahtar = os.environ.get("GEMINI_API_KEY") or os.environ.get("GEMINI_API_KEY_2")
    if anahtar:
        try:
            client = genai.Client(api_key=anahtar)
            res = client.models.generate_images(
                model="imagen-3.0-generate-002",
                prompt=tam_prompt,
                config=types.GenerateImagesConfig(
                    number_of_images=1,
                    aspect_ratio="16:9",
                    output_mime_type="image/jpeg"
                )
            )
            if res.generated_images:
                gorsel_bytes = res.generated_images[0].image.image_bytes
                print(f"Imagen 3 görsel üretti ({etiket}).")
        except Exception as e:
            print(f"Imagen 3 atlandı ({etiket}): {e}")

    if not gorsel_bytes:
        try:
            seed = random.randint(1000, 999999)
            encoded = urllib.parse.quote(tam_prompt)
            url = f"https://image.pollinations.ai/prompt/{encoded}?width={genislik}&height={yukseklik}&seed={seed}&nologo=true&model=flux"
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=35) as resp:
                veri = resp.read()
                if len(veri) > 5000:
                    gorsel_bytes = veri
                    print(f"Pollinations görsel üretti ({etiket}).")
        except Exception as e:
            print(f"Pollinations görsel hatası ({etiket}): {e}")

    if not gorsel_bytes:
        return None

    kalici_url = blogger_medyaya_yukle(gorsel_bytes, f"serbest_kursu_{etiket}_{int(time.time())}.jpg", creds)
    if kalici_url:
        return kalici_url

    b64 = base64.b64encode(gorsel_bytes).decode("ascii")
    return f"data:image/jpeg;base64,{b64}"

def hafiza_yukle():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            veri = json.load(f)
            veri.setdefault("toplam_yazi", 0)
            veri.setdefault("tur_sayaclari", {t: 0 for t in TUR_VE_ATMOSFERLER})
            veri.setdefault("gramer_sayaclari", {g: 0 for g in ODAK_GRAMERLER})
            veri.setdefault("kelime_frekansi", {})
            for w in TUM_SOZLUK:
                veri["kelime_frekansi"].setdefault(w, 0)
            veri.setdefault("son_bolum_ozeti", "")
            veri.setdefault("gelecek_kanca", "")
            veri.setdefault("arsiv", [])
            return veri
    return {
        "toplam_yazi": 0,
        "tur_sayaclari": {t: 0 for t in TUR_VE_ATMOSFERLER},
        "gramer_sayaclari": {g: 0 for g in ODAK_GRAMERLER},
        "kelime_frekansi": {w: 0 for w in TUM_SOZLUK},
        "son_bolum_ozeti": "",
        "gelecek_kanca": "",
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
    return sirali_pu[:4] + sirali_genis[:2]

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
    tur = en_az_islenen_sec(hafiza["tur_sayaclari"], TUR_VE_ATMOSFERLER)
    odak_gramer = en_az_islenen_sec(hafiza["gramer_sayaclari"], ODAK_GRAMERLER)
    hedef_kelimeler = hedef_kelimeleri_sec(hafiza)
    secilen_karakterler = random.sample(EVREN_KARAKTERLERI, 2)
    son_basliklar = [y["baslik"] for y in hafiza["arsiv"][-40:]]
    onceki_ozet = hafiza.get("son_bolum_ozeti", "")
    onceki_kanca = hafiza.get("gelecek_kanca", "")

    yazar_prompt = f"""
    Sen ödüllü bir fantastik/edebi öykü yazarı, Toki Pona dilbilimcisi ve 'Serbest Kürsü' dergisinin başyazarısın.
    Bu, serinin {hafiza['toplam_yazi'] + 1}. bölümüdür. Sıkıcı bir gramer kartı değil, okuru içine çeken gerçek bir öykü ve kültür sayısı hazırla!

    Bölüm Parametreleri:
    - Tür ve Atmosfer: {tur}
    - Başroldeki Karakterler: {secilen_karakterler}
    - Özel Gramer Odağı: {odak_gramer}
    - Hikayede Mutlaka Geçmesi Gereken 6 Hedef Kelime (4 pu + 2 nimi ku/sin): {hedef_kelimeler}
    - Önceki Bölüm Özeti: {onceki_ozet if onceki_ozet else "Bu evrenin açılış bölümü."}
    - Önceki Bölümden Kalan Merak Kancası: {onceki_kanca if onceki_kanca else "Gizemli bir başlangıç."}
    - Kullanılmış Başlıklar (tekrar etme): {son_basliklar}

    Kurallar:
    1. Toki Pona (pu + nimi ku suli + Linku yaygın nimi sin) dilbilgisine %100 sadık kal. Özel isimler dışında büyük harf kullanma.
    2. Hikayeyi **3 ayrı sahne** halinde kurgula: Sahne 1 (Atmosfer ve Gizem), Sahne 2 (Karşılaşma ve Düğüm), Sahne 3 (Keşif ve Çözülme). Her sahnede en az 4-5 zengin, akıcı Toki Pona cümlesi olsun.
    3. Karakter isimleri geçtiğinde Sitelen Pona alanında verilen kartuşları kullan (örneğin {secilen_karakterler[0]['kartus']}).
    4. 'sitelen_pona_ascii' alanlarında nokta, virgül, soru işareti, ünlem, iki nokta veya büyük harf KESİNLİKLE olmasın; sadece küçük harf, boşluk, kartuş [...] ve satır sonu için <br> kullan.
    5. Hikayenin ruhuna uygun **kafiyeli ve ritmik 4 dizelik bir Toki Pona şiir / şarkı** yaz ('siir_bolumu').
    6. Okura hikayenin sonunda **"Sen Olsan Ne Yapardın?"** diye soran 2 seçenekli interaktif bir Toki Pona diyalog seçimi hazırla ('interaktif_senaryo').
    7. Yazının sonu için hikayenin ana fikrini özetleyen bilgece bir **Toki Pona Atasözü / Mührü** yaz ('atasozu_muhru').
    8. Görsel üretim motoru için 2 adet detaylı İngilizce sahne tasviri ('kapak_gorsel_prompt' ve 'ara_sahne_gorsel_prompt') yaz; görsellerin içinde yazı/harf bulunmasın.
    9. 'sozluk_ve_gramer' tablosuna SADECE hikayede bizzat geçen kelimeleri koy (en az 8 kelime).

    SADECE aşağıdaki JSON şemasını döndür:
    {{
      "baslik": "Edebi ve Merak Uyandıran Türkçe + Toki Pona Bölüm Başlığı",
      "etiketler": ["Toki Pona", "Sitelen Pona", "Hikaye", "Serbest Kürsü"],
      "kapak_gorsel_prompt": "Detailed English visual scene description for cover illustration, characters, environment, mood, lighting",
      "kapak_altyazi": "Kapak görseli için atmosferik Türkçe alt yazı",
      "ara_sahne_gorsel_prompt": "Detailed English visual scene description for the climax scene in Scene 2",
      "ara_sahne_altyazi": "2. sahne görseli için Türkçe alt yazı",
      "giris_turkce": "Okuru hikayenin atmosferine sokan edebi giriş paragrafı ve bu bölümdeki dil hedefleri.",
      "sahneler": [
        {{
          "sahne_baslik": "Sahne 1: ...",
          "toki_pona_latin": "Noktalama işaretli akıcı Toki Pona paragrafı",
          "sitelen_pona_ascii": "noktalama isaretsiz kucuk harfli sitelen pona metni",
          "turkce_ceviri": "Edebi ve akıcı Türkçe çevirisi"
        }},
        {{
          "sahne_baslik": "Sahne 2: ...",
          "toki_pona_latin": "...",
          "sitelen_pona_ascii": "...",
          "turkce_ceviri": "..."
        }},
        {{
          "sahne_baslik": "Sahne 3: ...",
          "toki_pona_latin": "...",
          "sitelen_pona_ascii": "...",
          "turkce_ceviri": "..."
        }}
      ],
      "siir_bolumu": {{
        "baslik": "Şiirin/Şarkının Başlığı",
        "toki_pona_latin": "Dize 1<br>Dize 2<br>Dize 3<br>Dize 4",
        "sitelen_pona_ascii": "dize 1<br>dize 2<br>dize 3<br>dize 4",
        "turkce_ceviri": "Türkçe şiirsel çevirisi"
      }},
      "interaktif_senaryo": {{
        "durum_turkce": "Okurun hikayenin kahramanı olarak vereceği karar anı",
        "secenekler": [
          {{
            "secenek_baslik": "Seçenek A: ...",
            "toki_pona_yanit": "Kahramanın söyleyeceği Toki Pona cümlesi",
            "turkce_karsilik": "Türkçe karşılığı ve hikayeye etkisi"
          }},
          {{
            "secenek_baslik": "Seçenek B: ...",
            "toki_pona_yanit": "Kahramanın söyleyeceği Toki Pona cümlesi",
            "turkce_karsilik": "Türkçe karşılığı ve hikayeye etkisi"
          }}
        ]
      }},
      "atasozu_muhru": {{
        "toki_pona_latin": "Kısa bilgece Toki Pona özdeyişi",
        "sitelen_pona_ascii": "kisa bilgece toki pona ozdeyisi",
        "turkce_anlam": "Türkçe felsefi açıklaması"
      }},
      "cumle_analizi": [
        {{"cumle": "Hikayeden seçilen önemli cümle", "cozumleme": "Özne / Edat / Yüklem / Nesne kırılımı"}}
      ],
      "sozluk_ve_gramer": [
        {{"kelime": "kelime", "katman": "pu veya nimi ku / sin", "tur": "İsim / Fiil / Sıfat / Edat", "anlam": "Türkçe anlamı"}}
      ],
      "mini_test": [
        {{
          "soru": "Hikaye ve gramerle ilgili soru",
          "secenekler": ["A) ...", "B) ...", "C) ..."],
          "dogru_cevap": "B) ...",
          "aciklama": "Kısa açıklama"
        }}
      ],
      "bu_bolum_ozeti": "Hafızaya kaydedilecek 2 cümlelik Türkçe bölüm özeti",
      "gelecek_bolum_kancasi": "Okura bir sonraki bölümde ne olacağını merak ettiren 2 cümlelik gizemli kapanış"
    }}
    """
    taslak_metin = gemini_cagir(yazar_prompt, json_modu=True)

    denetci_prompt = f"""
    Sen titiz bir Toki Pona (pu + ku + Linku sözlüğü) baş editörü ve edebiyat yönetmenisin.
    Aşağıdaki JSON taslağını denetle ve hataları sessizce düzelt:
    1. Tüm sahnelerdeki, şiirdeki ve atasözündeki Toki Pona cümlelerinin dilbilgisi hatasız ('li', 'e', 'pi', 'la' kurallarına tam uygun) olduğundan emin ol. Hedef kelimelerin ({hedef_kelimeler}) hepsinin hikayede geçtiğini doğrula.
    2. BÜTÜN 'sitelen_pona_ascii' alanlarında (sahneler, şiir, atasözü) nokta, virgül, soru işareti, ünlem, iki nokta veya büyük harf varsa tamamen temizle; sadece küçük harf, boşluk, geçerli Toki Pona kelimeleri içeren [...] kartuşları ve <br> kalsın.
    3. 'sozluk_ve_gramer' tablosunda hikayede geçmeyen kelime varsa çıkar.
    4. 'mini_test' içindeki 'dogru_cevap' değerinin 'secenekler' listesindeki bir şıkla birebir eşleştiğini doğrula.

    Taslak JSON:
    {taslak_metin}

    Düzeltilmiş son JSON çıktısını SADECE geçerli JSON olarak döndür.
    """
    final_metin = gemini_cagir(denetci_prompt, json_modu=True)
    veri = json.loads(final_metin)

    veri["_secilen_tur"] = tur
    veri["_secilen_gramer"] = odak_gramer
    veri["_hedef_kelimeler"] = hedef_kelimeler
    veri["_karakterler"] = [c["ad"] for c in secilen_karakterler]
    return veri

def ilgili_yazilar_html(hafiza):
    adaylar = [y for y in hafiza["arsiv"] if y.get("url")]
    if not adaylar:
        return ""
    secilenler = random.sample(adaylar, min(3, len(adaylar)))
    linkler = "".join(
        f"<li><a href='{y['url']}' target='_blank'><b>Bölüm #{y['no']}:</b> {y['baslik']}</a></li>"
        for y in secilenler
    )
    return f"""
    <div class="sk-ilgili">
      <h4>📚 Serbest Kürsü Külliyatından Diğer Bölümler</h4>
      <ul>{linkler}</ul>
    </div>
    """

def html_derle(veri, hafiza, kapak_url, ara_sahne_url):
    onceki_ozet_html = ""
    if hafiza.get("son_bolum_ozeti"):
        onceki_ozet_html = f"""
        <div class="sk-onceki-ozet">
          <b>📜 Önceki Bölümden Hatırlatma:</b> {hafiza['son_bolum_ozeti']}
        </div>
        """

    kapak_html = ""
    if kapak_url:
        kapak_html = f"""
        <div class="sk-kapak-kutu">
          <img class="sk-kapak-img" src="{kapak_url}" alt="{veri['baslik']}" />
          <div class="sk-kapak-alt">
            <span>🎨 {veri.get('kapak_altyazi', 'Serbest Kürsü Özel İllüstrasyonu')}</span>
            <span>Bölüm #{hafiza['toplam_yazi'] + 1}</span>
          </div>
        </div>
        """

    sahneler_html = ""
    for idx, s in enumerate(veri.get("sahneler", []), 1):
        interlinear = sitelen_pona_interlinear_derle(s.get("sitelen_pona_ascii", ""), boyut=28, alt_yazi_goster=True)
        ara_gorsel_html = ""
        if idx == 2 and ara_sahne_url:
            ara_gorsel_html = f"""
            <div class="sk-kapak-kutu" style="margin:16px 0;">
              <img class="sk-kapak-img" src="{ara_sahne_url}" alt="{s.get('sahne_baslik', 'Sahne 2')}" />
              <div class="sk-kapak-alt">
                <span>🖼️ {veri.get('ara_sahne_altyazi', 'Hikayenin Kırılma Anı')}</span>
              </div>
            </div>
            """

        sahneler_html += f"""
        <div class="sk-sahne">
          <h3 class="sk-sahne-baslik">📖 {s.get('sahne_baslik', f'Sahne {idx}')}</h3>
          {ara_gorsel_html}
          <div class="sk-interlinear-kutu">
            <div class="sk-interlinear-etiket">✍️ Çift Katmanlı Sitelen Pona Okuma Kartı (Glif + Kelime)</div>
            {interlinear}
          </div>
          <div class="sk-latin-blok">{s.get('toki_pona_latin', '')}</div>
          <div class="sk-tr-blok">{s.get('turkce_ceviri', '')}</div>
        </div>
        """

    siir = veri.get("siir_bolumu", {})
    siir_glif = sitelen_pona_interlinear_derle(siir.get("sitelen_pona_ascii", ""), boyut=26, alt_yazi_goster=True)
    siir_html = f"""
    <div class="sk-siir-kutu">
      <div class="sk-siir-baslik">🎶 Bölümün Şiiri ve Ritmi: {siir.get('baslik', 'kalama pona')}</div>
      <div style="margin-bottom:12px;">{siir_glif}</div>
      <p style="font-weight:700; color:#4c1d95; margin-bottom:8px;">{siir.get('toki_pona_latin', '')}</p>
      <p style="color:#3b0764; font-style:italic; margin:0;">{siir.get('turkce_ceviri', '')}</p>
    </div>
    """

    senaryo = veri.get("interaktif_senaryo", {})
    secenekler_html = ""
    for sec in senaryo.get("secenekler", []):
        secenekler_html += f"""
        <details class="sk-senaryo-secim">
          <summary>{sec.get('secenek_baslik', 'Seçim')}</summary>
          <p style="margin:8px 0 4px 0; font-weight:700; color:#0f172a;">🗣️ "{sec.get('toki_pona_yanit', '')}"</p>
          <p style="margin:0; color:#166534;">↳ {sec.get('turkce_karsilik', '')}</p>
        </details>
        """
    senaryo_html = f"""
    <div class="sk-senaryo-kutu">
      <h3 style="margin-top:0; color:#15803d;">🧭 Sen Olsan Ne Yapardın? (İnteraktif Karar Anı)</h3>
      <p style="margin-bottom:8px;">{senaryo.get('durum_turkce', '')}</p>
      {secenekler_html}
    </div>
    """

    muhur = veri.get("atasozu_muhru", {})
    muhur_glif = sitelen_pona_interlinear_derle(muhur.get("sitelen_pona_ascii", ""), boyut=36, alt_yazi_goster=False)
    muhur_html = f"""
    <div class="sk-muhur-kutu">
      <div style="font-size:0.82em; letter-spacing:1.2px; text-transform:uppercase; color:#38bdf8; font-weight:700;">🏛️ Günün Bilgelik Mührü</div>
      <div class="sk-muhur-cerceve">{muhur_glif}</div>
      <div style="font-size:1.15em; font-weight:700; color:#ffffff; margin-top:6px;">“{muhur.get('toki_pona_latin', '')}”</div>
      <div style="font-size:0.95em; color:#cbd5e1; margin-top:4px;">{muhur.get('turkce_anlam', '')}</div>
    </div>
    """

    sozluk_satirlari = ""
    for item in veri.get("sozluk_ve_gramer", []):
        kelime_str = item.get("kelime", "").strip()
        saf_kelime = kelime_str.lower().split()[0] if kelime_str else ""
        glif_ikon = kelimeyi_glif_html_yap(saf_kelime, boyut=26, alt_yazi_goster=False) if saf_kelime else ""
        etiket = '<span class="sk-etiket-pu">pu</span>' if saf_kelime in PU_KELIMELER else '<span class="sk-etiket-ku">nimi ku / sin</span>'
        sozluk_satirlari += (
            f"<tr><td><div style='display:flex;align-items:center;gap:8px;'>{glif_ikon} <b>{kelime_str}</b> {etiket}</div></td>"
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

    islenen_kelime_sayisi = sum(1 for v in hafiza["kelime_frekansi"].values() if v > 0)
    kapsam_yuzdesi = min(100, round((islenen_kelime_sayisi / len(TUM_SOZLUK)) * 100))
    ic_linkler = ilgili_yazilar_html(hafiza)

    return f"""
    {BLOG_STIL_SABLONU}
    <div class="sk-dergi">
      <div class="sk-ust-etiketler">
        <span class="sk-rozet">🌌 {veri['_secilen_tur'].split('(')[0].strip()}</span>
        <span class="sk-rozet sk-rozet-mor">🎭 Karakterler: {', '.join(veri['_karakterler'])}</span>
        <span class="sk-rozet sk-rozet-yesil">🎯 Kelimeler: {', '.join(veri['_hedef_kelimeler'])}</span>
        <span class="sk-rozet sk-rozet-turuncu">🧩 Gramer: {veri['_secilen_gramer']}</span>
      </div>

      {kapak_html}
      {onceki_ozet_html}

      <p class="sk-giris">{veri['giris_turkce']}</p>

      {sahneler_html}
      {siir_html}
      {senaryo_html}
      {muhur_html}

      <h3>🔍 Cümle Yapısı Çözümlemesi</h3>
      <ul>{cumle_satirlari}</ul>

      <h3>📚 Bölüm Sözlüğü ve Glif Rehberi</h3>
      <table class="sk-tablo">
        <thead>
          <tr><th>Glif ve Kelime</th><th>Tür</th><th>Anlamı</th></tr>
        </thead>
        <tbody>{sozluk_satirlari}</tbody>
      </table>

      <h3>🧠 Okuma ve Anlama Testi</h3>
      <div class="sk-quiz">{quiz_html}</div>

      <div class="sk-gelecek-bolum">
        <b>🔮 Gelecek Bölümde Ne Olacak?</b><br>
        {veri.get('gelecek_bolum_kancasi', 'Yolculuk yeni sırlarla devam edecek...')}
      </div>

      {ic_linkler}

      <div class="sk-alt-bilgi">
        Serbest Kürsü • Görselli Toki Pona Edebiyat ve Kültür Dergisi • Bölüm #{hafiza['toplam_yazi'] + 1} • Sözlük Kapsamı: %{kapsam_yuzdesi} ({islenen_kelime_sayisi}/{len(TUM_SOZLUK)} kelime)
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

    secilen_stil = random.choice(GORSEL_TARZLARI)
    kapak_url = gorsel_uret_ve_yukle(makale.get("kapak_gorsel_prompt", ""), secilen_stil, creds, etiket="kapak")
    ara_sahne_url = gorsel_uret_ve_yukle(makale.get("ara_sahne_gorsel_prompt", ""), secilen_stil, creds, etiket="sahne2")

    tur = makale["_secilen_tur"]
    grm = makale["_secilen_gramer"]

    for k in makale.get("_hedef_kelimeler", []):
        hafiza["kelime_frekansi"][k] = hafiza["kelime_frekansi"].get(k, 0) + 1
    for item in makale.get("sozluk_ve_gramer", []):
        kelime = item.get("kelime", "").strip().lower().split()[0]
        if kelime:
            hafiza["kelime_frekansi"][kelime] = hafiza["kelime_frekansi"].get(kelime, 0) + 1

    html_govde = html_derle(makale, hafiza, kapak_url, ara_sahne_url)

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
    hafiza["tur_sayaclari"][tur] = hafiza["tur_sayaclari"].get(tur, 0) + 1
    hafiza["gramer_sayaclari"][grm] = hafiza["gramer_sayaclari"].get(grm, 0) + 1
    hafiza["son_bolum_ozeti"] = makale.get("bu_bolum_ozeti", "")
    hafiza["gelecek_kanca"] = makale.get("gelecek_bolum_kancasi", "")

    hafiza["arsiv"].append({
        "no": hafiza["toplam_yazi"],
        "tarih": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "tur": tur,
        "gramer": grm,
        "baslik": makale["baslik"],
        "url": yayin_url
    })
    hafiza_kaydet(hafiza)

if __name__ == "__main__":
    mevcut_hafiza = hafiza_yukle()
    yeni_makale = makale_uret_ve_denetle(mevcut_hafiza)
    blogger_yayinla(yeni_makale, mevcut_hafiza)
