# Data dictionary

## data/eu-schedule.csv

| Column | Meaning |
|---|---|
| `cn_code` | EU tariff code at 8 digits (Combined Nomenclature 2018), without dots. Keep it as text: codes can start with 0 |
| `part_of_code` | Only for honey (0409.00.00), which has two rows: `Mānuka` and `other than Mānuka` |
| `sector` | `AGRI`, `FISH`, `INDUSTRY` or `PAPS` (processed agricultural products), as printed |
| `description` | Description as printed. Dashes show the level under the heading |
| `full_description` | The description with the headings above it, joined by ` > ` |
| `base_rate` | The EU's MFN rate on 1 July 2018, as printed, with decimal commas. A plain number is a percentage |
| `category` | Staging category or quota name, as printed |
| `treatment` | What that category does, in words |
| `duty_free_date` | Date from which the line is duty free without a quota, ISO date. Empty where a duty or quota stays |
| `quota` | `TRQ-1` to `TRQ-9`, see `eu-quotas.csv`. Empty if none |
| `rate_footnote` | Footnote to the base rate, as printed |
| `note` | The schedule's own note, or a note on the one code the Official Journal does not print |
| `annex_2a_paragraph` | Paragraph of Annex 2-A that sets the rule |
| `page` | Page of the PDF |

## data/nz-schedule.csv

| Column | Meaning |
|---|---|
| `tariff_code` | New Zealand tariff code at 8 digits (HS 2017), without dots. Keep it as text |
| `description`, `full_description` | As above |
| `base_rate` | New Zealand's MFN rate on 1 July 2018, as printed |
| `category`, `treatment`, `duty_free_date` | Always `A`: duty free from 1 May 2024 |
| `page` | Page of the PDF |

## data/eu-quotas.csv

| Column | Meaning |
|---|---|
| `quota` | `TRQ-1` to `TRQ-9` |
| `product` | Name of the quota, as printed |
| `year` | Year of the agreement. Year 0 is 1 May to 31 December 2024 |
| `calendar_year` | The calendar year it falls in |
| `and_every_year_after` | `yes` if the same volume applies in every later year |
| `quantity_tonnes` | Volume for a full year, in metric tonnes |
| `weight_basis` | Carcass weight equivalent, where the annex says so |
| `in_quota_duty` | Duty inside the quota, as printed |
| `page` | Page of the PDF |
