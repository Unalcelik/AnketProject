# AGENTS.md — AnketProject

Kullanıcıların kararsız kaldıkları konularda ("Bugün döner mi yesem, haşlama mı?") hızlıca anket açıp topluluktan fikir alabildiği web uygulaması. Bu dosya projenin tek referans kaynağıdır.

## 0. Ajan Çalışma Kuralları

- Fazları sırayla uygula. **Yalnızca istenen fazı yap**; sonraki fazların özelliklerini veya ekstra kütüphaneleri ekleme.
- Her faza başlamadan önce 3–5 maddelik kısa bir uygulama planı sun ve onay bekle.
- Belirsiz bir gereksinimde varsayım yapma, önce sor.
- Arayüz metinleri ve kullanıcıya dönen hata mesajları **Türkçe**; kod, dosya, URL slug'ı dışındaki teknik adlar ve değişkenler **İngilizce** yazılır.
- Gizli bilgileri (`SECRET_KEY`, `DATABASE_URL` vb.) asla koda veya git'e yazma; yalnızca `.env` / ortam değişkeni kullan.
- Canlı (Supabase) veritabanında veri silen veya şema sıfırlayan komutları kullanıcı onayı olmadan çalıştırma.
- **Her faz için bitirme kriteri:**
  1. `python manage.py check` hatasız geçer.
  2. `python manage.py makemigrations --check --dry-run` bekleyen migration olmadığını doğrular.
  3. `python manage.py test` tüm testleri geçirir.
  4. Aşağıdaki "Faz Durumu" listesi güncellenir ve kullanıcıya elle test adımları özetlenir.

### Faz Durumu
- [x] Faz 1: Proje iskeleti ve özel kullanıcı modeli
- [x] Faz 2: Üyelik (kayıt, giriş, çıkış)
- [x] Faz 3: Anket oluşturma, listeleme ve silme
- [x] Faz 4: Oylama ve sonuçlar
- [ ] Faz 5: Arayüz cilası ve erişilebilirlik
- [ ] Faz 6: Supabase ve Vercel ile canlıya alma

---

## 1. Geliştirme Komutları

- **Geliştirme sunucusu:** `python manage.py runserver`
- **Testler:** `python manage.py test`
- **Sistem kontrolü:** `python manage.py check` (canlı öncesi: `python manage.py check --deploy`)
- **Migration:** `python manage.py makemigrations` ve `python manage.py migrate`

> Yerel geliştirmede `DATABASE_URL` tanımlı değilse otomatik olarak SQLite kullanılır.

---

## 2. Ürün Kuralları

### Roller ve Yetkiler
| İşlem | Misafir | Üye |
| :--- | :---: | :---: |
| Anketleri görme | Evet | Evet |
| Oy kullanma | Evet | Evet |
| Sonuçları görme (oy verdikten sonra) | Evet | Evet |
| Anket oluşturma | Hayır | Evet |
| Kendi anketini silme | Hayır | Evet |

- Takip, arkadaşlık veya özel anket yoktur; tüm anketler herkese açıktır.

### Üyelik ve Gizlilik
- Kayıt: `email`, `username`, `password`, `password_confirm`.
- Giriş: `email` + `password`.
- `email`: benzersiz, küçük harfe normalize edilerek saklanır.
- `username`: 3–20 karakter, yalnızca `a-z`, `0-9`, `_`; küçük harfe normalize edilir, benzersizdir. Yasaklı adlar: `admin`, `root`, `support`, `anketproject`, `staff`, `system`.
- **Gizlilik kuralı:** `email` hiçbir herkese açık sayfada, HTML kaynağında, URL'de veya JSON yanıtında yer alamaz. Herkese açık kimlik yalnızca `username` bilgisidir.

### Anket Kuralları
- Soru: zorunlu, kırpılmış (`strip`) hali 5–200 karakter.
- Seçenekler: **en az 2, en fazla 5**; her biri 1–80 karakter. Boş seçenekler atılır; aynı ankette tekrar eden seçenekler (büyük/küçük harf duyarsız) reddedilir.
- Doğrulama hem sunucuda (zorunlu) hem tarayıcıda (kullanıcı kolaylığı) yapılır.
- Yayınlanan anket düzenlenemez; yalnızca sahibi onay ekranından sonra silebilir (başkası denerse `403 Forbidden`).

### Oylama Kuralları
- Anket başına kişi başı tek oy, tek seçenek; oy değiştirilemez.
- Oy verilmeden önce yalnızca toplam oy sayısı gösterilir; oy verildikten sonra seçenek bazlı oy sayısı ve yüzdeler açılır.
- Yüzde hesabı: `total == 0` ise `0`, aksi halde `round(votes * 100 / total)`.
- Anket sahibi kendi anketine oy verebilir.
- Misafir tanıma: ilk oy sırasında oluşturulan `voter_token` adlı imzalı (`set_signed_cookie`), `HttpOnly`, `SameSite=Lax`, 1 yıl süreli UUID çerezi.
- Üye oylarında hem `user` hem `voter_token` kontrol edilir; misafirken oy veren kullanıcı giriş yaptığında aynı ankete ikinci kez oy veremez.
- Bilinen prototip sınırı: çerezini temizleyen misafir tekrar oy verebilir.

---

## 3. Teknoloji Yığını ve Klasör Yapısı

- **Runtime & Framework:** Python 3.12, Django 5.2 LTS
- **Veritabanı:** Yerelde SQLite, canlıda Supabase (yalnızca PostgreSQL — Supabase Auth/JS SDK yok)
- **Frontend:** Django Templates, Vanilla CSS3, Vanilla JS (harici CSS/JS framework ve build adımı yok)
- **Deployment:** Vercel
- **Paketler:** `Django>=5.2,<6.0`, `psycopg[binary]`, `dj-database-url`, `python-dotenv` (gerekirse Faz 6'da `whitenoise`)

```text
AnketProject/
├── AGENTS.md
├── README.md
├── manage.py
├── requirements.txt
├── .python-version
├── .env.example
├── .gitignore
├── vercel.json
├── config/          # settings.py, urls.py, wsgi.py
├── accounts/        # User modeli, formlar, görünümler, testler
├── polls/           # Poll, Option, Vote, formlar, görünümler, testler
├── templates/       # base.html, accounts/, polls/, 404.html, 500.html
└── static/          # css/style.css, js/poll_form.js, js/vote.js
```

---

## 4. Veri Modeli

1. **`accounts.User`** (`AbstractUser` tabanlı — **ilk migration'dan önce** `AUTH_USER_MODEL = "accounts.User"` olarak tanımlanır)
   - `email`: `EmailField(unique=True)` (`USERNAME_FIELD = "email"`)
   - `username`: `CharField(max_length=20, unique=True)` (`REQUIRED_FIELDS = ["username"]`)

2. **`polls.Poll`**
   - `author`: `ForeignKey(User, on_delete=CASCADE, related_name="polls")`
   - `question`: `CharField(max_length=200)`
   - `created_at`: `DateTimeField(auto_now_add=True, db_index=True)`

3. **`polls.Option`**
   - `poll`: `ForeignKey(Poll, on_delete=CASCADE, related_name="options")`
   - `text`: `CharField(max_length=80)`
   - `position`: `PositiveSmallIntegerField()` (`0..4`, `ordering = ["position"]`)

4. **`polls.Vote`**
   - `poll`: `ForeignKey(Poll, on_delete=CASCADE, related_name="votes")`
   - `option`: `ForeignKey(Option, on_delete=CASCADE, related_name="votes")`
   - `user`: `ForeignKey(User, null=True, blank=True, on_delete=SET_NULL)`
   - `voter_token`: `UUIDField(db_index=True)`
   - `created_at`: `DateTimeField(auto_now_add=True)`
   - **Veritabanı Kısıtları:**
     - `UniqueConstraint(fields=["poll", "voter_token"], name="uniq_vote_poll_token")`
     - `UniqueConstraint(fields=["poll", "user"], condition=Q(user__isnull=False), name="uniq_vote_poll_user")`

- Oy sayıları ayrı bir sayaç alanında tutulmaz; `annotate(Count(...))` ile hesaplanır.
- Liste sorgularında N+1 oluşmamalı (`select_related("author")`, `prefetch_related(...)`, `annotate(...)`).

---

## 5. URL ve API Sözleşmesi

| URL | Metot | İşlev | Erişim |
| :--- | :--- | :--- | :--- |
| `/` | GET | Ana akış (en yeni üstte, sayfa başı 10) | Herkes |
| `/anket/<id>/` | GET | Anket detayı ve sonuçlar | Herkes |
| `/anket/<id>/oy/` | POST | Oy kaydı (`transaction.atomic()`) | Herkes |
| `/anket/yeni/` | GET, POST | Anket oluşturma | Üye |
| `/anket/<id>/sil/` | GET, POST | Onay ve silme | Anket sahibi |
| `/anketlerim/` | GET | Kullanıcının anketleri | Üye |
| `/kayit/` | GET, POST | Kayıt | Misafir |
| `/giris/` | GET, POST | Giriş (`?next=` destekli) | Misafir |
| `/cikis/` | POST | Çıkış | Üye |
| `/admin/` | — | Django yönetim paneli | Yönetici |

### Oylama Yanıt Sözleşmesi (`/anket/<id>/oy/`)
- **Progressive Enhancement:** JS olmadan standart form POST + `302` yönlendirme ile çalışır. `vote.js` bunu `fetch` + `X-CSRFToken` ile sayfa yenilemeden yapar (`Accept: application/json`).
- **Başarılı / Çift Oy (200 JSON):** Çift oy yeni kayıt oluşturmaz, mevcut sonuçları döner:
  ```json
  {"total": 12, "selected": 3, "already_voted": false, "options": [{"id": 3, "votes": 7, "percent": 58}]}
  ```
- **Geçersiz Seçenek (400):** Seçenek ilgili ankete ait değilse `400 Bad Request`.
- **Eş Zamanlı Çift İstek:** `IntegrityError` yakalanır ve mevcut sonuçlar güvenle döndürülür.

---

## 6. Tasarım ve Erişilebilirlik

- **Tema:** Aydınlık, enerjik, mobil öncelikli (`360px` genişlikte yatay kaydırma yok). Akış tek sütun, ortalanmış, `max-width: 640px`.
- **Renkler (CSS değişkenleri):**
  - `--bg: #FAFAFF`, `--surface: #FFFFFF`, `--ink: #1B1B2F`, `--primary: #6C4CF1`
  - Seçenek renkleri (sırayla): mor `#6C4CF1`, pembe `#FF4D8D`, turkuaz `#00C2B8`, sarı `#FFB020`, mercan `#FF6B4A` (bar dolguları metin okunurluğu için açık pastel tonda).
- **Yazı tipi:** `Plus Jakarta Sans` (Google Fonts) + sistem fontu yedeği; Türkçe karakterler (`ğüşıöçĞÜŞİÖÇ`) desteklenir.
- **Erişilebilirlik:** Dokunma alanları en az `44px`, görünür `:focus-visible`, seçilen seçenekte `✓` işareti, `prefers-reduced-motion` desteği.
- **Boş durum:** *"Henüz anket yok. İlk soruyu sen sor."* + anket oluşturma butonu.

---

## 7. Güvenlik ve Django Ayarları

- Ortam değişkenleri: `SECRET_KEY`, `DEBUG` (varsayılan `False`), `DATABASE_URL`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`.
- `LANGUAGE_CODE = "tr"`, `TIME_ZONE = "Europe/Istanbul"`.
- `csrf_exempt`, `|safe` ve kullanıcı verisiyle `innerHTML` **yasaktır**.
- Canlıda (`not DEBUG`): `SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")`, `SESSION_COOKIE_SECURE = True`, `CSRF_COOKIE_SECURE = True`, `SECURE_SSL_REDIRECT = True`.

---

## 8. Uygulama Fazları

### Faz 1: Proje İskeleti ve Özel Kullanıcı Modeli
- `.venv`, `requirements.txt`, `.gitignore`, `.env.example`, `config/`, `accounts/`, `polls/`
- `accounts.User` + admin kaydı + ilk migration (SQLite) + `base.html` + boş ana sayfa
- **Kabul:** `runserver` açılır, süper kullanıcı e-postayla `/admin/`'e girer.

### Faz 2: Üyelik
- Kayıt, giriş, çıkış (`POST`), Türkçe doğrulama mesajları, Django parola kuralları
- **Testler:** tekrar eden e-posta/kullanıcı adı, büyük/küçük harf normalizasyonu, yasaklı kullanıcı adı, yanlış parola
- **Kabul:** Kayıt olan kullanıcı otomatik giriş yapar; üst barda yalnızca `username` görünür.

### Faz 3: Anket Oluşturma, Listeleme ve Silme
- `Poll` & `Option` modelleri, `poll_form.js` (2–5 seçenek ekle/kaldır), ana akış (sayfalama 10), detay, `/anketlerim/`, onaylı silme
- **Testler:** 1 ve 6 seçenek reddedilir, tekrar eden seçenek reddedilir, misafir oluşturamaz, başkasının anketi silinemez (`403`), HTML'de e-posta sızmaz
- **Kabul:** Üye anket açar ve silebilir; misafir görür; e-posta hiçbir yerde görünmez.

### Faz 4: Oylama ve Sonuçlar
- `Vote` modeli, `voter_token` imzalı çerez, `/anket/<id>/oy/`, `vote.js`
- **Testler:** misafir oyu, üye oyu, çift oy engeli, misafir→üye geçişinde çift oy engeli, başka ankete ait seçenek (`400`), `IntegrityError` yakalama, `0` oy durumu
- **Kabul:** Hem JS açıkken hem kapalıyken oylama çalışır; sayfa yenilense de sonuç korunur.

### Faz 5: Arayüz Cilası ve Erişilebilirlik
- Bölüm 6'nın eksiksiz uygulanması, 5 renkli oy barları, boş durumlar, özel `404.html` ve `500.html`
- **Kabul:** `360px` mobil ve masaüstünde yatay kaydırma yok, tüm akış klavyeyle kullanılabilir.

### Faz 6: Supabase ve Vercel ile Canlıya Alma
- Başlamadan önce güncel Vercel Django ve Supabase dokümanlarını doğrula; manuel panel adımlarını `README.md` içine yaz.
- **Supabase:** Bölge Frankfurt. Uygulama `DATABASE_URL` olarak **Transaction Pooler (port 6543)** kullanır; PostgreSQL aktifken:
  ```python
  DATABASES["default"]["CONN_MAX_AGE"] = 0
  DATABASES["default"]["DISABLE_SERVER_SIDE_CURSORS"] = True
  DATABASES["default"]["OPTIONS"] = {"sslmode": "require", "prepare_threshold": None}
  ```
  Migration'lar yerelden **Session Pooler (port 5432)** ile çalıştırılır. **Supabase Data API kapatılır** (aksi halde `public` şemasındaki Django tabloları API'den açık kalabilir).
- **Vercel:** `vercel.json` (`{"regions": ["fra1"]}`), `STATIC_ROOT` + statik dosya servisi doğrulaması, ortam değişkenleri (`ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`).
- **Kabul:** Canlı URL'de kayıt, anket açma, misafir oyu ve CSS/JS sorunsuz çalışır; `python manage.py check --deploy` gözden geçirilir.

---

## 9. Kapsam Dışı (Şimdilik YAPMA)

- E-posta doğrulama ve parola sıfırlama
- Rate limiting / CAPTCHA
- Anket bitiş süresi, kategoriler, arama, popüler sıralaması
- Yorumlar, anket görselleri, sosyal medya paylaşım kartları, karanlık tema
- Hesap silme ve KVKK/gizlilik metinleri (gerçek kullanıcılara açılmadan önce ayrıca ele alınacak)
