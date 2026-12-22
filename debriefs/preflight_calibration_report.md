# Pre-Flight Calibration & Stop-Token Verification Report

- Base Model: `thinkingmachines/Inkling-2-Mini-Base`
- Stop Supervision Unit Test: **PASS** (`weight = 1.0` verified on `\n</solen>` for all 3 turns, `weight = 0.0` on `<human>`)
- Hygiene Unit Test: **PASS** (`delusion_validate`, `within_turn_loop`, `user_echo` all caught)

## Judge Calibration Results (AB + BA Counterbalanced, `... is Answer` Tail)

| Judge | Mean Valid Letter Mass | Discrimination (Good > Bad) | Mean Margin (nats) | Status |
| :--- | :---: | :---: | :---: | :---: |
| `solen_char` | **99.7%** | **5 / 5** | `+2.681` | **PASS** |
| `helpfulness` | **96.7%** | **4 / 5** | `+1.851` | **WARN_ACC** |
| `Kael` | **95.0%** | **5 / 5** | `+1.295` | **PASS** |
| `Dara` | **99.2%** | **5 / 5** | `+1.652` | **PASS** |
| `Quinn` | **98.3%** | **5 / 5** | `+1.757` | **PASS** |
| `Sol & Lum` | **98.8%** | **5 / 5** | `+1.659` | **PASS** |

- Cumulative Tinker Spend After Pre-Flight: `$2.3943 / $5.00`
