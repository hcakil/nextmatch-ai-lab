# CLAUDE.md — nextmatch-ai-lab

Bu klasör Hazim'in AI Engineer / Applied AI geçiş çalışma alanı. Her yeni sohbette önce bu dosyayı, sonra `docs/00-PLAN.md`, `docs/PROGRESS.md` ve içinde bulunulan haftanın dosyasını oku.

## Kim, neden
- Hazim: 9+ yıl yazılım, 6,5+ yıl production Flutter/Dart; TypeScript/Node, Firebase, API tasarımı, test, incident yönetimi.
- Hedef rol: Applied AI / Forward Deployed Engineer, yanında AI Product Engineer. Klasik ML engineer hedef değil.
- Kanıt: sertifika değil, tek bir çalışan public proje — NextMatchAI AI katmanı (eval harness + Program Fit Agent + MCP).
- Zayıf noktalar: Python temel seviyede; RAG, eval ve agent için public kanıt yok.

## Çalışma şekli
- Dil: Türkçe konuş. Kod, yorumlar, README ve commit mesajları İngilizce (yurtdışı mülakatçıları okuyacak).
- Öğretme modu: Hazim'in kendisinin yazmasını öncelikle. Önce kısa açıklama, sonra Hazim yazar, sen review edersin. Tamamını senin yazman gereken yerde açıkça söyle.
- Spec-first: yeni bir parçaya başlamadan önce OpenSpec ile kısa bir spec (Hazim OpenSpec'i tercih ediyor; BMAD fazla uzun).
- Her oturum sonunda `docs/PROGRESS.md`'ye tarih, yapılanlar, takılınan yerler ve bir sonraki adım ekle.
- Öneri getirirken kaynak göster; emin olmadığın şeyi kesin gibi söyleme.

## Kesin kurallar
- NextMatchAI production kodu özel: `the private app repository` ve `the private functions repository` repolarından bu klasöre kod kopyalama. Sadece kavramları ve arayüzleri referans al.
- Gerçek kullanıcı verisi, fakülte e-postaları, kampanya verisi, API anahtarları bu klasöre ve public repoya asla girmez. Tüm örnek veri hayali (synthetic) olacak.
- `.env` dosyaları git'e girmez; `.env.example` kullanılır.
- Azure hesabı gerektiren kurulumlarla uğraşma (Microsoft kursu için Foundry Local veya okuma yeterli).

## Klasör yapısı (hedef)
```
nextmatch-ai-lab/
  CLAUDE.md
  README.md
  docs/            plan, haftalık dosyalar, spec, kaynaklar, ilerleme
  learning/        kurs alıştırmaları (python-basics, hf-agents-course, ...)
  evals/           Python eval harness (public repo'nun çekirdeği)
  agent/           Program Fit Agent
  mcp/             MCP sunucusu
  data/synthetic/  hayali örnek veri
```
