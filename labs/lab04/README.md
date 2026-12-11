# Лабораторна робота №4 — NVD Web API та тестування

Консольна утиліта шукає запис про вразливість у National Vulnerability Database
(NVD CVE API 2.0) за ідентифікатором CVE, перевіряє відповідь, застосовує правило
варіанта до оцінки CVSS v3.1 і виводить JSON-звіт.

## Варіант і правило

Номер варіанта береться з `shared/student.py` (`VARIANT_NUMBER = 6`).

| Варіант | Напрям відбору | Поріг `T` | Поле `field` | Значення `expected` |
|---|---|---|---|---|
| 6 | Високий вплив на цілісність | 7.0 | `integrityImpact` | `HIGH` |

Умова `review`: `baseScore >= 7.0` **і** `cvssData.integrityImpact == "HIGH"` в одній
вибраній оцінці CVSS v3.1 (перша з `type="Primary"`, інакше перша у списку).

## Встановлення

З кореня репозиторію, у віртуальному середовищі з Python 3.12 або новішим:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Для роботи потрібні `requests`, `pytest` і `ruff` (версії зафіксовано в
`requirements.txt`).

## Запуск

Усі команди виконуються з кореня репозиторію.

**Локальний режим** (без мережі, синтетична відповідь `CVE-2099-10001`):

```bash
python -m labs.lab04.main --cve CVE-2099-10001 --input labs/lab04/data/nvd_sample.json
```

**Мережевий режим** (один GET-запит до NVD):

```bash
python -m labs.lab04.main --cve CVE-2021-44228
```

Ключ API необов'язковий. Якщо він є, передайте його через змінну середовища лише на
час запуску; ключ надсилається в заголовку `apiKey` і не зберігається у файлах
проєкту:

```bash
NVD_API_KEY="ваш_ключ" python -m labs.lab04.main --cve CVE-2021-44228
```

### Аргументи

| Аргумент | Обов'язковий | Опис |
|---|---|---|
| `--cve` | так | Ідентифікатор, повний збіг з `CVE-[0-9]{4}-[0-9]{4,}` (регістр має значення) |
| `--input` | ні | Шлях до локальної UTF-8 JSON-відповіді NVD; мережеві запити не виконуються |

### Коди завершення

| Код | Значення |
|---|---|
| `0` | Звіт сформовано (зокрема зі станами `not_found` і `insufficient_data`) |
| `1` | Помилка отримання, читання або перевірки даних |
| `2` | Неправильні аргументи або номер варіанта |

У `stdout` виводиться лише JSON-звіт; повідомлення про помилки — у `stderr`.

## Формат звіту

| Ключ | Значення |
|---|---|
| `cve_id` | Запитаний ідентифікатор |
| `variant` | Номер варіанта |
| `description` | Перший непорожній англійський опис або `null` |
| `vuln_status` | Статус NVD або `null` |
| `cvss_version` | `"3.1"` або `null` |
| `score` | `baseScore` вибраної оцінки або `null` |
| `score_source` | Джерело вибраної оцінки або `null` |
| `vector` | Вектор вибраної оцінки або `null` |
| `rule` | `{"threshold": 7.0, "field": "integrityImpact", "expected": "HIGH"}` |
| `observed` | Значення `integrityImpact` у вибраній оцінці або `null` |
| `decision` | `not_found`, `rejected`, `insufficient_data`, `review` або `other` |

Стани застосовуються в такому порядку:

1. `not_found` — список `vulnerabilities` порожній;
2. `rejected` — `vulnStatus` дорівнює `Rejected` (оцінки не аналізуються);
3. `insufficient_data` — статус відсутній, оцінки v3.1 немає або немає поля `integrityImpact`;
4. `review` — `score >= 7.0` і `integrityImpact == "HIGH"`;
5. `other` — даних достатньо, але умова не виконується.

`other` і `insufficient_data` не означають, що вразливість безпечна; `review` —
відповідність навчальному правилу, а не пріоритет усунення.

Очікуваний результат локального режиму для варіанта 6:

```json
{
  "cve_id": "CVE-2099-10001",
  "variant": 6,
  "description": "Synthetic vulnerability for offline API testing.",
  "vuln_status": "Analyzed",
  "cvss_version": "3.1",
  "score": 9.8,
  "score_source": "nvd@nist.gov",
  "vector": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H",
  "rule": {"threshold": 7.0, "field": "integrityImpact", "expected": "HIGH"},
  "observed": "HIGH",
  "decision": "review"
}
```

## Структура

```
labs/lab04/
├── main.py           # аргументи, виклик функцій, повідомлення, коди завершення
├── api_client.py     # build_headers() і fetch_response(): один GET-запит до NVD
├── analysis.py       # extract_record() і build_report(): перевірка даних і правило
├── data/
│   └── nvd_sample.json  # синтетична відповідь для запуску без мережі
└── tests/
    ├── conftest.py         # блокування мережі та ключа, спільні фікстури
    ├── test_analysis.py    # перевірка даних, межа порогу, стани, помилки
    ├── test_api_client.py  # заголовки, запит, HTTP- і мережеві помилки
    └── test_main.py        # командний інтерфейс, коди завершення, stdout/stderr
```

## Перевірка

```bash
python -m pytest labs/lab04/tests -q
ruff check labs/lab04
ruff format --check labs/lab04
```

Тести не звертаються до мережі: автоматична фікстура `isolated_environment` у
`tests/conftest.py` видаляє `NVD_API_KEY` і забороняє справжні запити Requests.
Для перевірки однієї помилки запустіть pytest з ідентифікатором тесту та `-v`.
