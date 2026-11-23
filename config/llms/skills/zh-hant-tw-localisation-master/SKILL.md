---
name: zh-hant-tw-localisation-master
description: Master localization and terminology quality engine for Traditional Chinese (Taiwan, zh-Hant-TW). Enforces Taiwan standard terminology (NAER/MOE and Apple/Microsoft Taiwan conventions), full-width CJK punctuation hygiene, structural skeleton protection, and verifiable lexical evidence.
---

# Traditional Chinese (Taiwan) Localization Master

Master localization, translation review, and terminology standardization engine tailored for Taiwan Traditional Chinese (`zh-Hant-TW`). Ensures high-precision technical, academic, and product copy aligned with standard Taiwan linguistic conventions, official academic glossaries, and native platform UI styles.

## When to Use

  - Localizing software interfaces, developer tools, CLI utilities, and runtime string catalogs into authentic Taiwan Traditional Chinese (`zh-Hant-TW`).
  - Translating or reviewing technical documentation, API guides, release notes, and product landing pages.
  - Converting Simplified Chinese (`zh-CN`) or Hong Kong copy into idiomatic Taiwan phrasing, eliminating PRC mainland vocabulary.
  - Auditing translations for terminology consistency against National Academy for Educational Research (NAER, 國家教育研究院雙語詞彙) and standard Taiwan exam terms.
  - Enforcing strict CJK punctuation hygiene and CJK-Latin typography spacing.

## Core Rules

### 1. Taiwan Standard Terminology & Orthography (在地術語規範)

Strictly adhere to standard Taiwan vocabulary and orthography, systematically eliminating PRC mainland phrasing:

| Domain | Taiwan Standard (`zh-Hant-TW`) | Reject Mainland Phrasing (`zh-CN`) |
| :--- | :--- | :--- |
| **Computing Core** | 軟體、硬體、韌體 | 軟件、硬件、固件 |
| **System & UI** | 介面、資訊、程式、預設 | 界面、信息、程序、默認 |
| **Infrastructure** | 伺服器、記憶體、網路、磁碟 | 服務器、內存、網絡、磁盤 |
| **Files & Projects** | 檔案、資料夾、專案、連結 | 文件、文件夾、項目、鏈接 |
| **Developer Tools** | 埠、執行階段／執行時期、套件、模組 | 端口、運行時、包、模塊 |
| **Architecture** | 巨集、執行緒、行程、陣列 | 宏、線程、進程、數組 |
| **Grammar & Pedagogy** | 補語、受詞、分詞構句、先行詞 | 表語、賓語、分詞短語、先行詞 |
| **Biology & Medicine** | 丙酮酸氧化、檸檬酸循環、氧化磷酸化、語言治療 | 丙酮酸脫羧、三羧酸循環、氧化磷酸化、言語治療 |

- **Ban Bureaucratic AI Buzzwords**: Never use inflated PRC marketing/administrative clichés such as `賦能`, `抓手`, `閉環`, `打通`, `抓取`, `沉澱`, `複盤`, `落地`. Use natural Taiwanese expressions (e.g. `實現`, `支援`, `整合`, `落實`, `檢討`, `擷取`).

### 2. Punctuation & Typography Hygiene (標點符號與排版規範)

  - **Full-Width CJK Punctuation**: Always use full-width punctuation inside Chinese running text: `，`、`。`、`、`、`：`、`；`、`？`、`！`、`「` `」`、`『` `』`、`（` `）`。Never mix half-width ASCII punctuation (`,`, `.`, `?`, `!`, `:`) inside Chinese clauses.
  - **Quotation Marks**: Use traditional corner brackets `「……」` (outer) and `『……』` (nested inner); do not use Western curved quotes `“……”` or straight quotes `"……"` in Chinese text.
  - **No Em-Dash or En-Dash**: Never output `——` (U+2014) or `–` (U+2013) in Chinese prose; replace with commas, colons, periods, or parentheses.
  - **CJK-Latin Spacing**: Maintain one half-width space between Chinese characters and English words, numbers, or Latin symbols (e.g. `使用 Mac 本機終端機`), but never insert spaces between Chinese characters and full-width punctuation.

### 3. Protected Structural Rigour & Concrete Evidence (骨架簽章保護與文本交叉比對)

  - **Preserve Functional Placeholders & Signatures**: Keep code tags (`<code>`, `<span>`), format specifiers (`%s`, `%d`, `{0}`), variable signatures, JSON keys, Markdown tables, and URLs strictly intact. Never translate command syntax, environment variables, or CLI flags.
  - **Verifiable Terminology Authorities**: Ground disputed term translations in verifiable lexical authorities and cross-text alignment:
    1. 國家教育研究院雙語詞彙 (NAER Bilingual Glossary)
    2. Apple Taiwan Style Guide & Microsoft Taiwan Localization Style Guide
    3. 教育部國語辭典簡編本 / 重編國語辭典修訂本
