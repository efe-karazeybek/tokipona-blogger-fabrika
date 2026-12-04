import os
import json
import random
import time
from datetime import datetime, timezone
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

# Sırayla denenecek güncel modeller (biri 404 veya 503 verirse anında diğerine geçer)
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

BLOG_STIL_SABLONU = """
<style>
  @import url('https://cdn.jsdelivr.net/gh/ETBCOR/nasin-nanpa@main/versions/nasin-nanpa-4.0.1.css');
  .sk-makale { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; line-height: 1.75; color: #1e293b; max-width: 100%; }
  .sk-rozet-bar { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 18px; }
  .sk-rozet { background: #e0f2fe; color: #0369a1; font-size: 0.82em; font-weight: 600; padding: 4px 10px; border-radius: 20px; }
  .sk-rozet-mor { background: #f3e8ff; color: #6b21a8; }
  .sk-rozet-yesil { background: #dcfce7; color: #15803d; }
  .sk-kart { background: #f8fafc; border: 1px solid #e2e8f0; border-left: 4px solid #0284c7; padding: 16px 20px; margin: 16px 0; border-radius: 8px; }
  .sk-sitelen { font-family: 'nasin-nanpa', sans-serif; font-size: 1.85em; line-height: 1.9; color: #0f172a; letter-spacing: 2px; word-break: break-word; }
  .sk-latin { font-size: 1.08em; font-weight: 500; color: #1e293b; }
  .sk-tablo { width: 100%; border-collapse: collapse; margin: 14px 0; font-size: 0.95em; }
  .sk-tablo th { background: #0284c7; color: #ffffff; text-align: left; padding: 10px; }
  .sk-tablo td { border-bottom: 1px solid #e2e8f0; padding: 10px; vertical-align: top; }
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
                        break  # Bu model kaldırılmışsa vakit kaybetmeden sonraki modele geç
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
    2. Hem klasik 120 pu kelimelerini hem de verilen genişletilmiş kelimeleri (örneğin tonsi, kin, namako, kipisi, leko, monsuta, jasima, kijetesantakalu, soko, meso, epiku, kokosila, lanpan, misikeke, ku, majuna vb.) doğal bağlamda kullan.
    3. Diyalog formatı seçildiyse konuşmacıları 'jan A:' ve 'jan B:' şeklinde ayır.
    4. 'sitelen_pona_ascii' alanına Toki Pona metninin tamamını SADECE küçük harflerle, noktalama işareti OLMADAN yaz (satır başları için <br> kullan, özel isim varsa [t e l i] gibi köşeli parantez içinde harf harf yaz).
    5. 'sozluk_ve_gramer' tablosunda mutlaka 5 hedef kelimeyi ve metindeki önemli kalıpları açıkla; 'katman' alanına klasik 120 kelimedeyse 'pu', dışındaysa 'nimi ku / sin' yaz.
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
    1. Toki Pona metninde eksik 'li' veya 'e' edatı, yanlış 'pi' kullanımı veya cümle dizilimi hatası varsa düzelt. Hedef kelimelerin ({hedef_kelimeler}) metinde doğru anlamda geçtiğinden emin ol.
    2. 'sitelen_pona_ascii' alanında nokta, virgül, soru işareti, ünlem, iki nokta veya büyük harf kalmışsa hepsini temizle (sadece küçük harf, boşluk, köşeli parantez ve <br> kalmalı).
    3. 'mini_test' içindeki 'dogru_cevap' alanının 'secenekler' listesindeki şıklardan biriyle birebir aynı olduğunu doğrula.
    4. Türkçe anlatım bozukluklarını akıcı hale getir.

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
        if saf_kelime in PU_KELIMELER:
            etiket = '<span class="sk-etiket-pu">pu</span>'
        else:
            etiket = '<span class="sk-etiket-ku">nimi ku / sin</span>'
        sozluk_satirlari += (
            f"<tr><td><b>{kelime_str}</b> {etiket}</td>"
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
        <div class="sk-sitelen">{veri['sitelen_pona_ascii']}</div>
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
