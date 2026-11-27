# Proje: NextMatchAI AI Katmanı (taslak kapsam)

Bu dosya kapsamı tanımlar; her parça başlamadan önce OpenSpec ile ayrıntılı spec yazılacak.

## Bağlam
NextMatchAI: Uluslararası tıp mezunlarının (IMG) program araştırması, iletişim bulma ve outreach taslağı yazmasını tek akışa toplayan Flutter web + Firebase + TypeScript Cloud Functions ürünü. Case study: https://hcakil.github.io/nextmatchai-case-study/

## Bugünkü AI durumu (25 Kas 2026, production kodu okunarak)
- Gemini (`gemini-2.5-flash`) ile tek seferlik prompt çağrıları: outreach taslakları (V1–V3), follow-up, CV ayrıştırma, interview prep
- PubMed entegrasyonu ve research fit brief
- Interview prep'te deterministik, kelime tabanlı grounding kontrolü
- Program önerileri kurallara dayanıyor (tier + vize filtresi)
- Yok: eval seti, araç kullanan agent, vektör arama
- Interview prep özelliği kapsam dışı (Hazim beğenmiyor, kaldırılacak)

## Public repo'da yapılacaklar
1. **Eval harness (Python)** — `evals/`
   - Girdi: hayali aday profili + hedef fakülte + PubMed benzeri yayın özetleri
   - Ölçülenler: grounding (uydurma makale/iddia var mı), kişiselleştirme, uzunluk ve ton, maliyet, gecikme
   - Yöntem: kural kontrolleri + LLM-as-judge; sonuçlar tablo olarak; CI'da regresyon
2. **Program Fit Agent** — `agent/`
   - Araçlar: hayali program kataloğunda arama, yayın arama, ayrıştırılmış CV
   - Çıktı: sıralanmış programlar + kaynak gösteren gerekçeler
   - Kalite 1. maddedeki eval ile ölçülür
3. **MCP sunucusu** — `mcp/`
   - Program arama ve taslak üretme araçlarını Claude veya başka bir istemciden kullanılabilir yapar
4. **Flutter entegrasyonu** (production tarafında, ayrı iş)
   - Agent sonuçlarını NextMatchAI arayüzüne bağlamak

## Gizlilik kuralları
- Production kodu kopyalanmaz; sadece kavramlar referans alınır.
- Gerçek kullanıcı verisi, fakülte e-postaları ve kampanya verisi public'e çıkmaz. Tüm veri hayali.
- Anahtarlar yalnızca `.env`'de; `.env.example` repoda.

## README'de olması gerekenler
- Problem ve kapsam (1 paragraf)
- Mimari diyagram
- Eval sonuç tablosu (model/prompt sürümüne göre)
- Bilinen hatalar ve sınırlar
- Sonraki adımlar
