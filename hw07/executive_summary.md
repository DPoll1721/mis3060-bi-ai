# Executive Summary: Where Did 2024 Growth Come From?

In 2024, Wildcat Capital's assets under management grew sharply at 19.6%, from $10.64 billion to $12.73 billion, an increase of $2.08 billion. The vast majority of that growth came from markets, not new money. Market change was where the real difference came from, adding $2.01 billion, about 96% of the increase. Net new money added only $77.5 million, an organic growth rate of 0.73%.

The pattern differs sharply by segment. Retail clients supplied the largest share of net flows, $44.2 million, and got a slight majority (52%) of their growth from new money. UHNW clients, who hold about three-quarters of AUM, grew essentially entirely through markets: their net flows were only $8.1 million, 0.5% of their growth. Every region followed the firm-wide pattern, with net flows under 5% of growth in each. The Northeast led with $735 million of growth.

The analysis here is that 2024 growth depended largely on market performance; a flat market would have left AUM nearly unchanged. Two limitations: Market Change is a residual, so it includes fees, dividends and other cash effects as well as investment returns. The December balance is also a December 1 snapshot, while flows run through December 31.

*(Word count: 197.)*

## Audit table

Every number and claim → the measure and reconciliation row that support it → status. Rows refer to `reports/kpi_reconciliation.csv` (measure | slice).

| # | Number or claim in the summary | Measure | Reconciliation row | Value (Power BI = pandas) | Status |
|---|---|---|---|---|---|
| 1 | AUM grew sharply at 19.6% | AUM YoY % | AUM YoY % \| 2024 | 0.19583 | Correct |
| 2 | from $10.64 billion | Ending AUM LY | Ending AUM LY \| 2024 | $10,644,971,737 | Correct |
| 3 | to $12.73 billion | Ending AUM | Ending AUM \| 2024 | $12,729,572,079 | Correct |
| 4 | an increase of $2.08 billion; "the vast majority of that growth came from markets" | Ending AUM − Ending AUM LY | rows 2 and 3 | $2,084,600,342 | Correct |
| 5 | Market change … adding $2.01 billion | Market Change | Market Change \| 2024 | $2,007,087,287 | Correct |
| 6 | about 96% of the increase | Market Change ÷ (Ending AUM − LY) | rows 2, 3, 5 | 96.3% | Correct |
| 7 | Net new money added only $77.5 million | Net Flows | Net Flows \| 2024 | $77,513,055 | Correct |
| 8 | organic growth rate of 0.73% | Organic Growth Rate | Organic Growth Rate \| 2024 | 0.00728 | Correct |
| 9 | Retail supplied the largest share of net flows, $44.2 million | Net Flows | Net Flows \| 2024\|Retail (vs HNW $25.2M, UHNW $8.1M) | $44,184,048 | Correct |
| 10 | Retail got a slight majority (52%) of its growth from new money | Net Flow Share | Net Flow Share \| 2024\|Retail | 0.5158 | Correct |
| 11 | UHNW holds about three-quarters of AUM | Ending AUM | Ending AUM \| 2024\|UHNW ÷ Ending AUM \| 2024 | 75.8% | Correct |
| 12 | UHNW grew essentially entirely through markets; net flows only $8.1 million | Net Flows | Net Flows \| 2024\|UHNW | $8,101,601 | Correct |
| 13 | 0.5% of UHNW growth | Net Flow Share | Net Flow Share \| 2024\|UHNW | 0.0051 | Correct |
| 14 | Net flows under 5% of growth in every region | Net Flow Share | Net Flow Share \| 2024\|<each region> (max: Northeast 0.0438) | 2.7%–4.4% | Correct |
| 15 | The Northeast led with $735 million of growth | Net Flows + Market Change | Net Flows and Market Change \| 2024\|Northeast | $32.2M + $703.1M = $735.3M | Correct |
| 16 | 2024 growth depended largely on market performance; a flat market would have left AUM nearly unchanged | Net Flows vs Ending AUM LY (Organic Growth Rate) | Organic Growth Rate \| 2024 | 0.73% growth without market change | Correct (an interpretation of row 8; it assumes fees and other effects are part of market change) |
| 17 | Limitation 1: Market Change is a residual (fees, dividends, other cash effects) | Market Change definition | `data/README.md`; Page 1 caveat | — | Correct |
| 18 | Limitation 2: Dec 1 snapshot vs flows through Dec 31 | Ending AUM / Net Flows definitions | `data/README.md` (Claude Code finding 2) | — | Correct |

**Corrections made while drafting:** no number needed correcting; every figure in the edited summary matches its reconciliation row. The wording of the claims was edited (rows 1, 4, 5, 10, 12, 15–18) and re-checked against the same rows. The edited draft first said "The one limitation" while listing two; this was corrected to "Two limitations".
