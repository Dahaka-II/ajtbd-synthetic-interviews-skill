# AJTBD Synthetic Interviews

Agent skill для проведения изолированных синтетических глубинных интервью по методологии **Applied Jobs to be Done (AJTBD v3.3)** с помощью параллельных субагентов — для любого B2C или B2B продукта.

Перед запуском симуляций агент сначала проводит с вами короткое интерактивное интервью по методологии **grill-me**, чтобы зафиксировать факты продукта, границы неизвестного, когорты и квоты разнообразия, и только после согласования запускает изолированных субагентов.

> **Граница метода:** синтетические интервью — это «аэродинамическая труба» до выхода в поле (карта гипотез, триггеров, страхов, барьеров оффера и гайд для живых интервью), а не доказательство рыночного спроса.

## Что умеет

- **Grill-me intake (Gate 0):** пошаговый опрос заказчика по 6 веткам решений (цель → чистый оффер vs неизвестные условия → B2C/B2B и квоты → когорты и альтернативы → `do_not_assume` → раннер) с фиксацией `brief.json`.
- **Анти-перекос выборки (Gate 1):** двухслойные профили `profiles.json` (`public_profile` для интервьюера + `private_scenario` для респондента) с жёсткими квотами по профессиям, возрасту и городам.
- **Изолированные «комнаты» субагентов:** каждый респондент живёт в своей папке `runs/<run_id>/Rxxx_<cohort>/` с правилом «закрытого конверта» (оффер скрыт до Блока Ж) и разделением 3 ролей (*Интервьюер → Респондент → Аналитик*).
- **Пилотная калибровка `1 → 2` (Gate 2):** проверка живой речи и структуры `8.1`–`8.8` до запуска полного пула.
- **Детерминированные Python-скрипты (только stdlib):** сборка папок (`scaffold_run.py`), параллельный батч-раннер с ретраями и прогрессом (`run_batch_cli.py`) и структурный валидатор `8.1`–`8.8` + Mermaid-графов (`validate_interviews.py`).

## Установка

Через [skills CLI](https://github.com/vercel-labs/skills):

```bash
npx skills add Dahaka-II/ajtbd-synthetic-interviews-skill
```

Вручную — скопируйте `skills/ajtbd-synthetic-interviews` в папку скиллов вашего агента:

```bash
git clone https://github.com/Dahaka-II/ajtbd-synthetic-interviews-skill.git

# Для Claude Code / Antigravity / универсальных агентов:
cp -r ajtbd-synthetic-interviews-skill/skills/ajtbd-synthetic-interviews ~/.agents/skills/

# Для BB:
cp -r ajtbd-synthetic-interviews-skill/skills/ajtbd-synthetic-interviews ~/.bb/skills/
```

Также готовый переносимый архив лежит в `dist/ajtbd-synthetic-interviews.skill`.

## Примеры запросов

- «Проведи 30 синтетических AJTBD-интервью для нашего нового курса / сервиса»
- «Сделай синтетический кастдев через субагентов по разным когортам, чтобы найти работы и страхи клиентов»
- «Прогони наш оффер через 50 изолированных респондентов до запуска рекламы и полевых интервью»

## Структура

```text
skills/ajtbd-synthetic-interviews/
├── SKILL.md                           # карта процесса, Decision Gates (0–3) и guardrails
├── references/
│   ├── grill-me-intake.md             # интерактивный опрос клиента до запуска (6 веток -> brief.json)
│   ├── runtime-setup.md               # pre-flight проверки Python/uv и CLI-раннеров (agy, claude, codex, bb)
│   ├── sampling-and-profiles.md       # схема brief.json, двухслойный profiles.json и промпт выборки
│   ├── subagent-master-prompt.md      # универсальный мастер-промпт изолированного субагента (А–З, 8.1–8.8)
│   └── ajtbd-v33-guide.md             # шпаргалка по AJTBD v3.3, 4 силам прогресса и аудиту
└── scripts/
    ├── scaffold_run.py                # генерация runs/<run_id>/Rxxx/{profile.json, prompt.md}
    ├── validate_interviews.py         # валидатор секций 8.1–8.8, mermaid-блоков и лишних папок
    └── run_batch_cli.py               # параллельный CLI-раннер с ретраями и встроенной валидацией
```
