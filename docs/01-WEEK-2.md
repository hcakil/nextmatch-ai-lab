# Hafta 2 — 1–7 Aralık 2026

Hedef: HF Unit 2'de LangGraph bölümünü bitirmek; eval harness v1'i (`add-eval-harness` change'i) çalışır hale getirmek.
Toplam süre: ~14–16 saat (günde ~2–3 saat). Takvim tarihleri plana göre yazıldı; gerçek ilerleme `PROGRESS.md`'de tutulur.

Önkoşullar (Hafta 1'den): `openspec/changes/add-eval-harness/` hazır, `data/synthetic/records.jsonl` içinde 5 kayıt var.

## Salı 1 Ara — Unit 2'ye giriş + proje kurulumu (2 saat)
- [ ] HF Agents Course Unit 2 girişi: framework'lerin (smolagents, LlamaIndex, LangGraph) karşılaştırması; neden LangGraph? (https://huggingface.co/learn/agents-course/unit2/introduction — linki aç ve doğrula)
- [ ] Harness iskeleti: `tasks.md` grup 1 — `evals/` paket ve test klasörü, `pytest` çalışıyor mu; bağımlılıklar nerede duracak karar ver ve `evals/README.md`'ye yaz

## Çarşamba 2 Ara — LangGraph temelleri (2,5 saat)
- [ ] Unit 2 LangGraph bölümü: state, node, edge, conditional edge
- [ ] Kısa notlar (kağıt veya `learning/hf-agents-course/unit2-notes.md`)
- [ ] Bir örnek graph'ı kendi ortamında çalıştır (Gemini, LiteLLM veya LangChain Gemini bağlayıcısı); `learning/hf-agents-course/` altında

## Perşembe 3 Ara — Kayıt modeli (3 saat)
- [ ] `tasks.md` grup 2: pydantic modelleri (candidate, faculty, publication, draft, expected, record)
- [ ] JSONL yükleyici: satır numarası ve alan adıyla hata, tekrar eden id kontrolü
- [ ] Testler: geçerli kayıt, eksik alan, yanlış tip, tekrar eden id
- [ ] `data/synthetic/records.jsonl` yükleyiciyle yüklenir mi?

## Cuma 4 Ara — Kontroller 1: grounding (3 saat)
- [ ] `tasks.md` 3.1–3.3: sonuç modeli, atıf çıkarma (yazar-yıl, `Yazar (Yıl)`, tanımlayıcı), grounding kontrolü
- [ ] Hatalı örnekleri (uydurma atıf) pytest içinde üret; veri setine koyma
- [ ] Açık soru kararı: "your 2022 trial with..." biçimi (rec-001) desteklenecek mi, yoksa bilinen sınır mı? Kararı `design.md`'ye yaz

## Cumartesi 5 Ara — Kontroller 2 + runner (3 saat)
- [ ] `tasks.md` 3.4–3.5: uzunluk, selamlama, yasak kalıp kontrolleri ve testleri
- [ ] `tasks.md` grup 4: runner, terminal raporu, JSON sonuç dosyası, çıkış kodu politikası (grounding → 1, kullanım hatası farklı kod)

## Pazar 6 Ara — Birleştir ve HF Unit 2 devamı (3 saat)
- [ ] Harness'i `data/synthetic/records.jsonl` üzerinde çalıştır: 5 kaydın hepsi geçmeli, çıkış kodu 0
- [ ] `tasks.md` 6.1–6.2: `evals/README.md` (ne ölçüyor, nasıl çalışır, bilinen sınırlar) ve CI iş akışı (pytest + harness)
- [ ] HF Unit 2'nin kalan kısmı (ya da quiz); sertifika/ilerleme kaydı

## Pazartesi 7 Ara — Kapanış (1 saat)
- [ ] `openspec validate add-eval-harness --strict`; görevler bitince `/opsx:archive`
- [ ] `PROGRESS.md` güncel
- [ ] Hafta 3 dosyasını (`01-WEEK-3.md`) birlikte oluştur (HF Unit 3 agentic RAG + Program Fit Agent v1)

## Çalışma şekli
- Öğretme modu: önce kısa açıklama, kodu sen yaz, ben review ederim. İstediğin parçayı ben yazarım, açıkça söylerim.
- Her görev grubunda commit; mesajlar İngilizce.
