# LifeNet AI: план формальної верифікації

> This project is built only from publicly available information and open datasets. It uses nothing that belongs to Stryker or LIFENET: no proprietary data, code, APIs or materials.

Редакція 0.2 (чернетка), 2026-12-23. Вимоги: [TZ.md](TZ.md). Базова версія: коміт, що містить цю редакцію
та тести `test_verification.py`.

## 1. Мета й межі

Показати об'єктивними доказами, що кожна вимога ТЗ виконана. Структура плану орієнтована на практику
IEC 62304, але **відповідність стандарту не заявляється**: продукт не є медичним виробом, класифікація
безпеки, аналіз ризиків за ISO 14971 і процес керування якістю відсутні.

Входить: 51 вимога ТЗ (COM та A01–A08).
Не входить: валідація (чи корисний продукт користувачу), клінічна коректність правил і порогів,
точність моделей понад заявлене у вимогах, penetration testing, реальні інтеграції.

**Обмеження незалежності.** Вимоги записані після реалізації, а тести писав той самий виконавець, що й
код. Щоб результат мав силу, перед прогоном рецензент, який не писав код, має узгодити вимоги та
критерії з цього плану.

## 2. Ролі

| Роль | Відповідає за | Хто |
|---|---|---|
| Автор | план, тести, виправлення | призначити |
| Рецензент (не автор коду) | узгодження вимог і критеріїв, огляд доказів | призначити |
| Виконавець | прогін за протоколом, запис результатів | призначити |
| Затверджувач | висновок у звіті | призначити |

## 3. Методи

| Код | Метод | Доказ |
|---|---|---|
| T | Автоматичний тест (pytest) | лог `pytest -v` з назвами тестів і результатом |
| D | Демонстрація: ручний сценарій на запущеному стеку | запис кроків, фактичний результат, знімок екрана |
| I | Інспекція коду, конфігурації або стану | посилання на файл і рядок або вивід команди |
| A | Аналіз: вимірювання чи розрахунок | скрипт, вхідні дані, результат |

Пріоритет: **H** (цілісність даних, безпека, хибна клінічна чи фінансова інформація), **M** (основна функція),
**L** (зручність). Для H потрібні щонайменше один негативний сценарій і огляд доказу рецензентом.

## 4. Умови початку, завершення та відмови

**Початок:** вимоги узгоджені рецензентом; прогалини з розділу 7 для пріоритету H закриті; образи зібрані з
чистого робочого дерева; хеш коміту й дайджести образів записані.

**Успіх:** усі вимоги H і M мають результат Pass; відхилення для L записані й прийняті затверджувачем;
матриця з розділу 6 не має порожніх клітинок.

**Відмова:** будь-який Fail для H. Після виправлення повторюється весь набір тестів агента та всі сценарії D/I,
яких торкається зміна; для спільних змін (UTC, Dockerfile, залежності) всі агенти.

## 5. Середовище та протокол

Windows з Docker Desktop, стеки з `docker-compose.yml` (prod), тести в окремій тимчасовій БД. Мережевий
OSRM для тестів не потрібен; для сценаріїв D записати, який `route_source` відповів.

1. Записати `git rev-parse HEAD`, `git status --porcelain` (має бути порожньо), `docker version`.
2. У папці кожного агента: `docker compose build`, потім `docker image ls --digests`.
3. Прогнати тести та зберегти лог (з кореня репозиторію, PowerShell):

```powershell
New-Item -ItemType Directory -Force evidence | Out-Null; foreach ($d in @('.') + (Get-ChildItem -Directory -Filter 'agent-0*').Name) { $n = if ($d -eq '.') { 'agent-01' } else { $d }; docker compose --project-directory $d -f "$d/docker-compose.yml" run --rm --no-deps -T -e DB_PATH=/tmp/t.db backend pytest -v -p no:cacheprovider *> "evidence/$n-pytest.txt"; "$n exit=$LASTEXITCODE" }
```

4. `docker compose up -d` для кожного стека, виконати сценарії D та перевірки I, A.
5. Заповнити матрицю: результат, дата, виконавець, посилання на доказ.
6. Кожне відхилення: номер, вимога, опис, відтворення, пріоритет, рішення.
7. Скласти звіт (розділ 9).

## 6. Матриця трасування

Покриття: **повне** (наявні докази закривають критерій), **часткове**, **немає**. Це оцінка за назвами та
змістом тестів на момент складання, а не результат верифікації. Колонка «Результат» заповнюється під час прогону.
Тести вказані без префікса `test_`; файли лежать у `backend/tests` відповідного агента.

### Спільні

| Вимога | Пр. | Метод | Наявний доказ / сценарій | Що додати | Покриття | Результат |
|---|---|---|---|---|---|---|
| COM-01 | M | D | `up`, `GET /v1/health` 200 у всіх восьми; `health` | — | повне | |
| COM-02 | H | I | `docker ps`: немає `0.0.0.0` | — | повне | |
| COM-03 | M | T, D | `utc`: типи колонок і читання, `com_03_api_times_carry_an_offset` (у всіх восьми) | — | повне | |
| COM-04 | H | T | негативні тести в `api_smoke` агентів, `com_04_bad_input_is_rejected` (у всіх восьми) | WebSocket з невідомим `run_id` | часткове | |
| COM-05 | H | T | `claim_for_unreachable_call_is_502_and_nothing_is_invented`, `fetch_vitals_snapshot_timeout_returns_none`, `get_drive_time_timeout_falls_back` | D: зупинити залежність, перевірити позначку в UI | часткове | |
| COM-06 | M | D | вимкнути backend, натиснути дію, побачити «Request failed», у всіх восьми UI | UI-тести (Playwright) | немає | |
| COM-07 | L | D | крок 3 протоколу | — | повне | |
| COM-08 | M | I | `npm ci` і `-c constraints.txt` у Dockerfile; версії базових образів | закріпити базові образи за digest | часткове | |
| COM-09 | H | I | `docker compose exec backend id -u` та `frontend id -u` не 0 | — | повне | |
| COM-10 | H | — | не реалізовано | реалізувати або зняти вимогу відхиленням | немає | Fail (відомо) |
| COM-11 | M | T, I | тести історії з A01, A04; таблиці A06 | автор рішення залежить від COM-10 | часткове | |

### Agent 01

| Вимога | Пр. | Метод | Наявний доказ / сценарій | Що додати | Покриття | Результат |
|---|---|---|---|---|---|---|
| A01-FR-01 | M | T, A | `run_stream_delivers_frames`, `detect_beats_on_a_full_buffer_fits_well_inside_a_frame` | A: 10 паралельних прогонів, відставання кадрів за часом | часткове | |
| A01-FR-02 | H | T | `stemi_scenario_classifies_as_stemi`, `neither_scenario_classifies_as_routine`, `stroke_scale_below_threshold_falls_back_to_routine`, `end_to_end_latency_under_five_seconds`, `a01_fr_02_classification_holds_over_100_seeds` | — | повне | |
| A01-FR-03 | M | T, D | `dashboard_stream_receives_stemi_alert`; D: перезапустити backend, дашборд відновлюється | тест reconnect | часткове | |
| A01-FR-04 | H | T | `review_workflow_accept`, `review_workflow_reject`, `every_review_is_kept`, `edit_rejects_unknown_condition` | — | повне | |
| A01-FR-05 | M | T | `concurrent_runs_are_capped`, `run_survives_in_the_database_after_leaving_memory` | D: рестарт контейнера | часткове | |

### Agent 02

| Вимога | Пр. | Метод | Наявний доказ / сценарій | Що додати | Покриття | Результат |
|---|---|---|---|---|---|---|
| A02-FR-01 | M | T | `each_template_renders_consistently_with_ground_truth`, `span_offsets_slice_back_to_matched_text` | — | повне | |
| A02-FR-02 | H | T | `free_text_produces_no_clinical_data`, `vitals_stay_empty_without_a_source`, `a02_fr_02_random_text_never_yields_clinical_data` | — | повне | |
| A02-FR-03 | H | T | `clear_blocked_while_incomplete`, `missing_field_named_with_label` | — | повне | |
| A02-FR-04 | H | T | `edit_rejects_unknown_element_and_non_numeric_number` | — | повне | |
| A02-FR-05 | H | T | `cleared_call_is_immutable`, `a02_fr_05_replaced_drafts_are_kept`, `a02_fr_05_clearing_again_changes_nothing` | — | повне | |

### Agent 03

| Вимога | Пр. | Метод | Наявний доказ / сценарій | Що додати | Покриття | Результат |
|---|---|---|---|---|---|---|
| A03-FR-01 | M | T, D | `fleet_list_has_expected_device_count`, `status_thresholds`; D: Fleet Grid | — | повне | |
| A03-FR-02 | M | T | `capacity_at_cycle_within_range_is_observed`, `capacity_beyond_range_is_extrapolated`, `classifier_holdout_auc_is_non_degenerate` | пороги точності не визначені у вимогах | повне | |
| A03-FR-03 | M | T | `maybe_create_ticket_deduped_when_already_open`, `different_reasons_both_get_tickets` | — | повне | |
| A03-FR-04 | M | T | `acknowledged_problem_is_not_ticketed_again_right_away`, `problem_still_there_after_the_snooze_gets_a_new_ticket` | — | повне | |

### Agent 04

| Вимога | Пр. | Метод | Наявний доказ / сценарій | Що додати | Покриття | Результат |
|---|---|---|---|---|---|---|
| A04-FR-01 | H | T | `batch_size_is_bounded`, `import_rejects_bad_time_and_duplicate_ids` | — | повне | |
| A04-FR-02 | H | T | `measure_library` (m1–m5), `negative_interval_does_not_pass`, `a04_fr_02_threshold_and_missing_time`, `a04_fr_02_notification_must_precede_arrival` | — | повне | |
| A04-FR-03 | M | T, I | `import_cases_creates_case_rows_and_flags` | тест вмісту доказу: значення, поріг, джерело | часткове | |
| A04-FR-04 | H | T | `every_flag_review_is_kept` | — | повне | |
| A04-FR-05 | H | T | `cqi_report_unknown_period_404`, `render_pdf_never_loads_local_files`, `render_cqi_html_escapes_report_values`, `a04_fr_05_pdf_makes_no_http_request` | — | повне | |

### Agent 05

| Вимога | Пр. | Метод | Наявний доказ / сценарій | Що додати | Покриття | Результат |
|---|---|---|---|---|---|---|
| A05-FR-01 | L | T, I | `get_hospitals_returns_seeded_real_denver_metro_network`; I: позначка синтетичності в UI | — | повне | |
| A05-FR-02 | H | T, A | `incapable_hospital_is_never_recommended_over_a_capable_one`, `a05_fr_02_grid_never_prefers_an_incapable_hospital` | — | повне | |
| A05-FR-03 | H | T | `explain_says_so_when_no_hospital_is_capable`, `a05_fr_03_partial_capability_is_not_called_best` | — | повне | |
| A05-FR-04 | M | T | — | тест: немає придатних лікарень → 503 | немає | |
| A05-FR-05 | L | T | — | тест: паралельні виклики рознесені ≥ 1 с | немає | |

### Agent 06

| Вимога | Пр. | Метод | Наявний доказ / сценарій | Що додати | Покриття | Результат |
|---|---|---|---|---|---|---|
| A06-FR-01 | H | T | `claim_for_unknown_call_is_404`, `claim_for_open_call_is_409`, `claim_for_unreachable_call_is_502_and_nothing_is_invented` | D: реальний ланцюжок 02→06 | повне | |
| A06-FR-02 | H | T | `same_call_returns_the_same_claim`, `a06_fr_02_simultaneous_requests_share_one_claim` | — | повне | |
| A06-FR-03 | H | T, I | `lookup_returns_real_rate`; I: звірити всі 8 ставок із файлом CMS CY2026 | запис звірки | часткове | |
| A06-FR-04 | H | T, I | `als2_needs_three_iv_administrations`, `intraosseous_line_is_als2`, `oral_aspirin_alone_is_not_an_als_intervention`; I: CMS Benefit Policy Manual, гл. 10, §30.1.1 | огляд фахівцем з білінгу | часткове | |
| A06-FR-05 | M | T | `denial_risk_engine` | D: ризики видно до кнопки Approve | часткове | |
| A06-FR-06 | H | T, I | `approved_claim_is_final_and_held_claim_can_be_approved`, `a06_fr_06_every_decision_is_recorded` | — | повне | |

### Agent 07

| Вимога | Пр. | Метод | Наявний доказ / сценарій | Що додати | Покриття | Результат |
|---|---|---|---|---|---|---|
| A07-FR-01 | M | T | `four_templates_registered`, `each_template_has_exactly_three_decision_points`, `get_scenario_round_trip` | — | повне | |
| A07-FR-02 | H | T | `always_picking_the_first_option_does_not_pass`, `generate_scenario_never_leaks_recommended_choice`, `a07_fr_02_always_picking_the_last_option_does_not_pass` | — | повне | |
| A07-FR-03 | H | T | `decide_after_completion_raises`, `a07_fr_03_repeating_a_decision_is_a_conflict`, `a07_fr_03_simultaneous_submissions_record_one` | — | повне | |
| A07-FR-04 | M | T | `get_feedback_completed_session_has_citations_and_notes` | — | повне | |
| A07-FR-05 | L | T, I | `cohort_summary_after_sessions`; I: позначка симульованих даних в UI | — | повне | |

### Agent 08

| Вимога | Пр. | Метод | Наявний доказ / сценарій | Що додати | Покриття | Результат |
|---|---|---|---|---|---|---|
| A08-FR-01 | M | T, A | `known_attack_rows_score_higher_on_average_than_known_normal_rows`; A: метрики з артефакта на KDDTest+ | відтворюваний скрипт оцінки без перенавчання | часткове | |
| A08-FR-02 | H | T | `qualifying_burst_escalates_exactly_once_then_updates`, `below_threshold_never_escalates` | — | повне | |
| A08-FR-03 | H | T | `ack_does_not_reopen_the_same_ongoing_attack`, `a_different_attack_after_ack_is_a_new_incident`, `a_deliberately_started_attack_after_ack_is_a_new_incident` | — | повне | |
| A08-FR-04 | H | T | `create_incident_seeds_audit_trail_and_evidence`, `ack_incident_is_idempotent_no_duplicate_audit_entries` | — | повне | |
| A08-FR-05 | M | T | `client_connecting_during_broadcast_does_not_break_it` | тест: повільний клієнт відключається за 1 с | часткове | |

## 7. Прогалини, які треба закрити до прогону

1. **Рішення щодо COM-10.** Без автентифікації перевірка не може завершитися успіхом (пріоритет H). Або
   реалізувати, або затверджувач письмово знімає вимогу для локальної демонстрації.
2. **Перевірки H, що потребують людини:** звірка ставок із файлом CMS (A06-FR-03), огляд правил рівня послуги
   фахівцем з білінгу (A06-FR-04), сценарії D для COM-05.
3. **Тести, яких ще немає:** A05-FR-04/05, A08-FR-05, UI (COM-06, A01-FR-03).

### Відхилення, знайдені під час написання тестів (виправлені)

| № | Вимога | Було |
|---|---|---|
| 1 | COM-04 | `GET /v1/alerts/{id}/reviews` і `GET /v1/flags/{id}/reviews` для неіснуючого ID віддавали 200 і `[]` |
| 2 | A07-FR-03 | Повторне надсилання рішення давало 400, а не 409 |
| 3 | A01-FR-05 | Потоки прогонів не зупинялися коректно; скасування посеред запису могло заблокувати SQLite |

## 8. Формальні методи (необов'язково)

Для плану не вимагаються. Якщо знадобиться сильніший доказ, найбільше дають property-based тести
(Hypothesis) для A02-FR-02, A04-FR-02, A05-FR-02 і модель станів для A02-FR-05, A06-FR-06, A07-FR-03.

## 9. Звіт про верифікацію (шаблон)

1. Версія плану й ТЗ, коміт, дайджести образів, дати.
2. Учасники та їхні ролі.
3. Заповнена матриця з посиланнями на докази.
4. Відхилення та рішення щодо кожного.
5. Відступи від плану.
6. Висновок: Pass / Fail / Pass з прийнятими відхиленнями; підпис затверджувача.
