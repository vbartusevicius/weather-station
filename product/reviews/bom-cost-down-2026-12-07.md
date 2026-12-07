# BOM Cost-Down Roadmap & Applied Swaps — `weather-station` (2026-12-07)

Executed via `/hardware-product-os:bom-cost-down --apply` with live JLCPCB API verification (`2026-12-07`) and full Docker `eda` release + `195/195` test verification (including outdoor `-40 °C` cold-rating & copper SPICE checks).

## 1. Quick Wins Applied (Zero Respin — 6 Basic Cap Swaps + `SS36` Diode Consolidation)

| Designator(s) / Key | Before (Extended) | After (Basic / Consolidated) | Live Stock | Impact |
| --- | --- | --- | ---: | --- |
| `100n 100V 0805` | `C106243` (`CC0805KKX7R0BB104`, YAGEO) | **`C28233`** (`CL21B104KCFNNNE`, Samsung **Basic**) | `3,536,421` | `−$3.00/order` |
| `10u 10V 0805` (qty 7) | `C17024` (`CL21A106KPFNNNE`, Samsung) | **`C15850`** (`CL21A106KAYNNNE`, Samsung **`25V` Basic**) | `9,239,590` | `−$3.00/order` + 25V upgrade |
| `10n 50V 0805` (qty 5) | `C83170` (`CC0805KRX7R9BB103`, YAGEO) | **`C1710`** (`CL21B103KBANNNC`, Samsung **Basic**) | `2,792,060` | `−$3.00/order` |
| `1n 50V 0805` | `C94121` (`CC0805KRX7R9BB102`, YAGEO) | **`C46653`** (`CL21B102KBCNNNC`, Samsung **Basic**) | `1,467,074` | `−$3.00/order` |
| `22n 50V 0805` | `C107147` (`CC0805KRX7R9BB223`, YAGEO) | **`C1729`** (`CL21B223KBANNNC`, Samsung **Basic**) | `309,666` | `−$3.00/order` |
| `33n 50V 0805` | `C107150` (`CC0805KRX7R9BB333`, YAGEO) | **`C1739`** (`0805B333K500NT`, FH **Basic**, `-55..+125 °C`) | `120,949` | `−$3.00/order` |
| `47n 50V` & `220n 50V 0805` | `C107154` / `C107131` (YAGEO Ext.) | **`C53134`** / **`C5378`** (Samsung **Basic**) | `99k` / `500k+` | Prevents future Extended fee |
| `main:D2/D3` + `power:D1/D2` | `C2481` (`SS16` 1A) + `C94193` (`B360A` `$0.088`) | **`C16015`** (`SS36` 60V 3A SMA, `$0.038`) | `230,817` | `−$3.00/order` + `3A` upgrade on D2/D3 |

*(Preserved C0G/NP0 `220p/470p` caps & `-40..+125 °C` `LM2903` comparator — zero dielectric or cold-rating compromises.)*

- **Totals Applied:** Active `Extended` parts **`56 -> 49`** (**`−$21.00/order`** feeder fees; `−EUR 3.90/unit @ qty_5`, `−EUR 0.45/unit @ qty_50`).
- **Verification:** `jlc_parts.py snapshot` + `release.py v1` + `hardware/tests` **`195 passed`**.

## 2. Rev-B Volume Cost-Down Roadmap (See `product/reviews/design-challenge-2026-12-03.md`)
1. **Blueprint B ("Two Pods, One Bus"):** Collapses `6 -> 2` single-sided PCBs, `16 -> 4–5` STLs, `4 -> 1` harness, and moves AQ (`SCD41/SGP41/PMSA003I`) into an optional wired RS-485 pod -> drops `qty_50` COGS **`EUR 259 -> ~EUR 150–165` (`~68%` GM)**.
2. **Supply alerts:** `C404329` (`MMC5983MA`, stk `2` at JLC -> already moved to DigiKey hand-fit in EVT order pack) and `C160398` (`BM12B-SRSS`, stk `58`).
