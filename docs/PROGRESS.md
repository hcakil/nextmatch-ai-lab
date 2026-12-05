# İlerleme Günlüğü

Her oturum sonunda: tarih · yapılanlar · takılınan yer · sonraki adım.

## 2026-11-25
- Plan oluşturuldu; klasör ve dokümanlar hazırlandı.
- Sonraki adım: Hafta 1, Çarşamba — kurulum (`docs/01-WEEK-1.md`).

## 2026-11-27
- Kurulum: `learning/` altında uv ortamı (Python 3.12), `.gitignore`, `.env.example` (Gemini).
- HF Agents Course Unit 1 tamamlandı → **temel sertifika alındı**.
- İlk agent: `learning/hf-agents-course/first-agent/` — smolagents CodeAgent, kurs şablonundaki ücretli HF modeli yerine LiteLLM üzerinden Gemini; araçlar: zaman dilimi, web arama, sayfa ziyareti.
- Eksik kalanlar: `git init` yapılmadı; Python temel tekrarı + FastAPI servisi (Perşembe görevi) görünmüyor; Unit 1 notları yazılmadı.
- Sonraki adım: `git init` + ilk commit; ardından `evals/` için OpenSpec spec'i ve 5 hayali örnek kayıt (Hafta 1 Pazar görevi, öne çekildi).

## 2026-12-03
- Unit 1 certificate saved: `learning/hf-agents-course/unit1-certificate.webp` (Fundamentals of Agents, dated 2026-11-27). The name field reads only "P" — fix the display name in the HF profile if the certificate is going to be shown publicly.
- `learning/python-basics/`: FastAPI service (`/health`, `/echo` with pydantic models, empty message -> 422), 3 pytest tests passing, `async_demo.py` (sequential 3.0s vs `asyncio.gather` 1.0s).
- Unit 1 notes stay on paper (not in repo).
- Still open for Week 1: Python tutorial reading (dataclass, typing), OpenSpec spec for `evals/` + 5 synthetic records, Week 2 file.
- Next: `openspec init`, then the `evals/` spec.
