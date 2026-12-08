# Hafta 1 — 25–30 Kasım 2026

Hedef: çalışan Python ortamı, HF temel sertifikası, eval harness için ilk spec.
Toplam süre: ~10–11 saat.

## Çarşamba 25 Kas — Kurulum (1,5 saat)
- [x] Python sürümünü kontrol et (`python3 --version`, 3.11+ hedef); `uv` kur ve `learning/` altında bir sanal ortam aç
- [x] `git init`, `.gitignore` (.env, .venv, __pycache__, .DS_Store), `.env.example`
- [x] Hugging Face hesabı aç, HF Agents Course'a kaydol, Unit 0'ı oku
- [x] Hangi LLM API'sini kullanacağımıza karar ver (NextMatchAI zaten Gemini kullanıyor; HF kursu kendi seçeneklerini veriyor) ve anahtarı `.env`'e koy

## Perşembe 26 Kas — Python (2 saat)
- [ ] Python tutorial: veri yapıları, sınıflar, dataclass / pydantic, typing, `async`/`await`
- [x] `learning/python-basics/` altında küçük bir FastAPI servisi: `/health` ve `/echo`
- [x] pytest ile iki küçük test

## Cuma 27 Kas — HF Unit 1, birinci yarı (2 saat)
- [x] Agent nedir, LLM'in rolü, araçlar (tools), Thought → Action → Observation döngüsü
- [x] Notlarını `learning/hf-agents-course/unit1-notes.md` dosyasına yaz

## Cumartesi 28 Kas — HF Unit 1, ikinci yarı (3 saat)
- [x] Unit 1 pratik kısmı ve quiz → temel sertifika
- [x] Sertifikayı kaydet (`unit1-certificate.webp`) ve `PROGRESS.md`'ye not düş

## Pazar 29 Kas — Eval harness spec'i (2–3 saat)
- [x] OpenSpec ile `evals/` için spec: ne ölçülecek (grounding, kişiselleştirme, uzunluk/ton, maliyet, gecikme), örnek veri formatı, başarı kriterleri
- [x] 5 adet hayali örnek kayıt yaz (aday + fakülte + PubMed benzeri özet + beklenen özellikler)

## Hafta sonu kontrolü
- [x] `PROGRESS.md` güncel
- [x] Hafta 2 dosyasını (`01-WEEK-2.md`) birlikte oluştur
