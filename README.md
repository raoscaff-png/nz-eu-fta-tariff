# New Zealand and EU FTA: tariff commitments, line by line

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25858787.svg)](https://doi.org/10.5281/zenodo.25858787)

Every tariff commitment in the Free Trade Agreement between the European Union and New Zealand (in force 1 May 2024), read from the Official Journal and put in three tables.

- **The EU's schedule:** 9,534 tariff lines at 8 digits, each with its base rate, staging category, quota, and the date it is duty free for New Zealand goods.
- **The EU's quotas, year by year:** beef, sheep and goat meat, milk powder, butter, cheese, dairy preparations and high-protein whey, sweetcorn and ethanol.
- **New Zealand's schedule:** 7,926 tariff lines at 8 digits with their base rates. All of them have been duty free for EU goods since 1 May 2024.

Compiled by Anil Yadav and RAOSCAFF from the agreement text published by the European Union on EUR-Lex.

## What the EU's schedule says, in one table

| Category | Outcome for originating New Zealand goods | Duty free from | Lines |
|---|---|---|---|
| A | Duty free on entry into force (2,426 of these already had a 0% base rate) | 1 May 2024 | 8,953 |
| B3 | Four equal annual cuts (such as poultry meat, cereals, and honey other than mānuka) | 1 January 2027 | 203 |
| B5 | Six equal annual cuts (such as rice, sugar and casein) | 1 January 2029 | 84 |
| B7 | Eight equal annual cuts (such as yogurt, whey, liquid milk, processed cheese and blue cheese) | 1 January 2031 | 132 |
| A (EP) | Percentage duty removed on entry into force, entry-price duty kept (such as apples, citrus and cherries) | | 24 |
| B3 (EP) | Percentage duty removed by 1 January 2027, entry-price duty kept | | 5 |
| TRQ | Base rate stays. A lower or zero duty applies only within a yearly quota | | 133 |

## The quotas

| Quota | 2026 (tonnes) | 2027 (tonnes) | Final volume (tonnes) | Duty inside the quota |
|---|---|---|---|---|
| Beef | 5,238 | 6,190 | 10,000 from 2031 | 7.5% |
| Sheep and goat meat, fresh or chilled | 7,389 | 8,867 | 13,300 from 2030 | 0% |
| Sheep and goat meat, frozen | 13,722 | 16,467 | 24,700 from 2030 | 0% |
| Milk powder | 7,857 | 9,286 | 15,000 from 2031 | 20% of the MFN rate |
| Butter | 7,857 | 9,286 | 15,000 from 2031 | 11.64% of the MFN rate in 2027, falling to 5% from 2031 |
| Cheese | 13,095 | 15,467 | 25,000 from 2031 | 0% |
| Dairy preparations and high-protein whey | 1,945 | 2,334 | 3,500 from 2030 | 0% |
| Sweetcorn | 800 | 800 | 800 | 0% |
| Ethanol | 4,000 | 4,000 | 4,000 | 0% |

Beef and sheep meat volumes are in carcass weight equivalent. Every year is in `data/eu-quotas.csv`. The 2024 figures are full-year amounts: the annex reduces them in proportion to the days left in the year after 1 May 2024.

## Files

| File | What it holds |
|---|---|
| `data/eu-schedule.csv` | The EU's commitments, one row per tariff line |
| `data/nz-schedule.csv` | New Zealand's commitments, one row per tariff line |
| `data/eu-quotas.csv` | The EU's quotas, one row per product and year |
| `data-dictionary.md` | Every column, its meaning and allowed values |
| `sources.csv` | The official PDF, its URL, licence and checksum |
| `scripts/download.sh` | Fetches the PDF (31 MB) from EUR-Lex and checks its checksum. Run this first |
| `scripts/build.py` | Rebuilds the tables: `uv run --with-requirements requirements.txt scripts/build.py` |
| `scripts/validate.py` | Fails on any row that breaks the contract |
| `scripts/crosscheck.py` | Compares every row with a second reading of the PDF (needs `pdftotext`) |
| `scripts/prove_checks.py` | Breaks the data on purpose and requires the validator to fail |
| `MUTATION-LOG.txt` | The output of that proof |

## How it is checked

- **Two independent readings.** The build reads the ruled table cells. `crosscheck.py` uses a different tool, ignores the ruled lines and rebuilds every row from word positions. Every cell of all 17,460 lines matches, ignoring spaces.
- **The annex checks itself.** The quota marks in the schedule match the lists of tariff codes printed separately in Section C of Annex 2-A.
- **A validator** checks counts, code format and order, chapter coverage, that each category carries the date the annex gives it, the yearly quotas, and that the source PDF is unchanged. It is proven by breaking the data on purpose (`MUTATION-LOG.txt`).

## Limits

- This is the agreement's schedule, not the EU's current applied tariff. Base rates are the MFN rates on 1 July 2018, and may have changed since. Use the EU's [Access2Markets](https://trade.ec.europa.eu/access-to-markets/) before a shipment. Outside a quota, the base rate or the current MFN rate applies, whichever is lower.
- Codes are those of the Combined Nomenclature 2018 (EU) and HS 2017 (New Zealand). Some have been revised since.
- Goods must meet the agreement's rules of origin to get these rates.
- Rates are as printed, with decimal commas in the EU schedule. A plain number is a percentage. `EP` means the entry-price system applies, and the rate is in the EU tariff.
- The agreement also lowers the duty inside the older WTO quotas for New Zealand beef, butter and cheese. Those are in Annex 2-A, paragraphs 21(c), 25(d) and 26(d), not in these tables.
- Inside the beef quota, the two fat lines (1502.10.90 and 1502.90.90) pay their 3.2% base rate, not 7.5%.
- Seven processed and blue cheese lines (0406.30 and 0406.40) are in category B7 and can also use the cheese quota until the end of 2030.
- Two lines for beef and other animal fat (1502.10.90 and 1502.90.90) are split: beef fat is under the beef quota, and other fat is in category B7.
- Honey (0409.00.00) has two rows: mānuka honey, duty free since 2024, and other honey.
- The Official Journal prints one line without its code: banana flour, on page 1621. Code 1106.30.10 is supplied from the Combined Nomenclature and marked in `note`.
- Two New Zealand lines (3306.20.10 and 4002.70.01) are printed without a base rate, and 42 show `Parts`. They are left as printed.
- The 2027 cheese volume is 15,467 tonnes, as printed.
- EUR-Lex lists two later amendments to the agreement, to Appendix 3-B-1 and Article 19.3. Neither changes the tariff annexes (checked 1 January 2027).

## How to cite

Yadav, Anil and RAOSCAFF (2027). *New Zealand and EU FTA: tariff commitments, line by line*, version 1.0. RAOSCAFF. https://doi.org/10.5281/zenodo.25858787

## Licence

The compilation is licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Credit Anil Yadav and RAOSCAFF.

Source: © European Union, [OJ L, 2024/866, 25.3.2024](http://data.europa.eu/eli/agree_internation/2024/866/oj), reused under the EUR-Lex reuse policy (Decision 2011/833/EU). Treatments, dates, calendar years and heading trails have been added. Only the Official Journal text is authentic.

## Related

- [Trade routes, country to country, on raoscaff.com](https://raoscaff.com/trade/routes?src=gh-data-nz-eu-fta-tariff)
- Sister datasets: [New Zealand and UK](https://github.com/raoscaff-png/nz-uk-fta-tariff), [India and New Zealand](https://github.com/raoscaff-png/india-nz-fta-tariff), [New Zealand and UAE](https://github.com/raoscaff-png/nz-uae-cepa-tariff), [India and UK](https://github.com/raoscaff-png/india-uk-ceta-tariff), [India and Australia](https://github.com/raoscaff-png/india-australia-ecta-tariff)
