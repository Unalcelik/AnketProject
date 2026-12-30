# AnketProject

Kullanıcıların kararsız kaldıkları konularda hızlıca anket açıp topluluktan fikir alabildiği Django 5.2 LTS web uygulaması.

## Yerel Geliştirme

1. Sanal ortamı etkinleştirin ve bağımlılıkları kurun:
   ```powershell
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```
2. `.env.example` dosyasını `.env` olarak kopyalayıp `SECRET_KEY` değerini belirleyin (`DATABASE_URL` boş bırakıldığında otomatik olarak SQLite kullanılır):
   ```powershell
   Copy-Item .env.example .env
   ```
3. Veritabanı migration'larını uygulayın ve isteğe bağlı olarak süper kullanıcı oluşturun:
   ```powershell
   .\.venv\Scripts\python.exe manage.py migrate
   .\.venv\Scripts\python.exe manage.py createsuperuser
   ```
4. Geliştirme sunucusunu başlatın:
   ```powershell
   .\.venv\Scripts\python.exe manage.py runserver
   ```
5. Test ve kontroller:
   ```powershell
   .\.venv\Scripts\python.exe manage.py check
   .\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
   .\.venv\Scripts\python.exe manage.py test
   ```

---

## Canlıya Alma Rehberi (Supabase + Vercel)

### 1. Supabase Kurulumu (PostgreSQL — Frankfurt)

1. [Supabase](https://supabase.com/) panelinde yeni bir proje oluşturun ve bölge olarak **Central EU (Frankfurt)** seçin.
2. **Güvenlik (Önemli):** Django tabloları `public` şemasında oluşacağı için **Project Settings → Data API** ekranından **Enable Data API** seçeneğini **kapatın** (aksi halde Django tabloları PostgREST API üzerinden erişilebilir kalabilir).
3. **Connect** düğmesine tıklayıp bağlantı dizelerini alın:
   - **Session Pooler (port `5432`)** — yalnızca yerelden `migrate` ve `createsuperuser` komutları için.
   - **Transaction Pooler (port `6543`)** — canlı Vercel uygulamasının `DATABASE_URL` değeri için.
4. Yerel terminalden canlı veritabanına tabloları oluşturun (**Session Pooler — port 5432** ile):
   ```powershell
   $env:DATABASE_URL="postgresql://postgres.<PROJECT_REF>:<SIFRE>@aws-0-eu-central-1.pooler.supabase.com:5432/postgres"
   .\.venv\Scripts\python.exe manage.py migrate
   .\.venv\Scripts\python.exe manage.py createsuperuser
   Remove-Item Env:DATABASE_URL
   ```
   > **Not:** `config/settings.py`, PostgreSQL aktif olduğunda `CONN_MAX_AGE = 0`, `DISABLE_SERVER_SIDE_CURSORS = True`, `sslmode = "require"` ve `prepare_threshold = None` ayarlarını otomatik uygular; bu sayede Vercel serverless ortamında Transaction Pooler (port `6543`) sorunsuz çalışır.

---

### 2. Vercel Kurulumu (Frankfurt `fra1`)

1. [Vercel](https://vercel.com/) panelinde **Add New → Project** seçip `AnketProject` GitHub deposunu bağlayın.
2. Vercel, `manage.py` ve `vercel.json` üzerinden Django projesini otomatik algılar (`fra1` bölgesi) ve build sırasında `collectstatic` komutunu çalıştırıp statik dosyaları Vercel CDN'den sunar (`WhiteNoise` yedek olarak etkindir).
3. **Settings → Environment Variables** bölümüne aşağıdaki değişkenleri ekleyin:

   | Değişken | Örnek / Açıklama |
   | :--- | :--- |
   | `SECRET_KEY` | Güçlü, en az 50 karakterlik rastgele Django gizli anahtarı |
   | `DEBUG` | `False` |
   | `DATABASE_URL` | Supabase **Transaction Pooler (port 6543)** bağlantı adresi |
   | `ALLOWED_HOSTS` | `anket-project.vercel.app` (kendi Vercel alan adınız; birden fazlaysa virgülle ayırın) |
   | `CSRF_TRUSTED_ORIGINS` | `https://anket-project.vercel.app` (şema `https://` ile birlikte) |

   Güçlü bir `SECRET_KEY` üretmek için yerelde çalıştırabilirsiniz:
   ```powershell
   .\.venv\Scripts\python.exe -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
   ```
4. **Deploy** işlemini başlatın.

---

### 3. Canlı Doğrulama Kontrol Listesi

Deploy tamamlandıktan sonra canlı URL üzerinde şunları doğrulayın:
- [ ] Ana sayfa açılıyor, CSS (`Plus Jakarta Sans` + renkli tema) ve JS dosyaları (`200 OK`) yükleniyor.
- [ ] `/kayit/` üzerinden yeni hesap açılabiliyor ve üst barda yalnızca `@username` görünüyor.
- [ ] `/anket/yeni/` üzerinden yeni anket oluşturulabiliyor.
- [ ] Gizli sekmede misafir olarak oy verilebiliyor, sayfa yenilense de sonuçlar ve `✓` işareti korunuyor.
- [ ] `/olmayan-sayfa/` adresi özel Türkçe `404` sayfasını gösteriyor.
- [ ] `/admin/` e-posta ve parola ile açılıyor.
