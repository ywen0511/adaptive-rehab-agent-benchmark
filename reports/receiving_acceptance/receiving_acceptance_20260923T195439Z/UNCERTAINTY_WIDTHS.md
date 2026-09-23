# UNCERTAINTY_WIDTHS — every comparison with its denominator

## Unrounded point estimates (ERRATA 5: do not claim equality from a rounded display)

contrast                               historical            conditional                crossed  max|Δ|
babyai/Qwen3.5-9B            -0.25625000000000003               -0.25625               -0.25625  5.551e-17
babyai/Llama-3.1-8B          -0.24375000000000002               -0.24375               -0.24375  2.776e-17
crafter/Qwen3.5-9B           -0.02301136363636362  -0.023011363636363635  -0.023011363636363635  1.388e-17
crafter/Llama-3.1-8B          0.07233664772727275    0.07233664772727273    0.07233664772727273  1.388e-17

## Interval widths, each comparison with its denominator (ERRATA 4)

contrast                   method                  width   vs historical    vs smallest
babyai/Qwen3.5-9B          historical           0.103125           +0.0%          +0.0%
babyai/Qwen3.5-9B          conditional-world     0.103125           +0.0%          +0.0%
babyai/Qwen3.5-9B          crossed-run          0.109375           +6.1%          +6.1%

babyai/Llama-3.1-8B        historical           0.100000           +0.0%          +3.2%
babyai/Llama-3.1-8B        conditional-world     0.096875           -3.1%          +0.0%
babyai/Llama-3.1-8B        crossed-run          0.100000           -0.0%          +3.2%

crafter/Qwen3.5-9B         historical           0.027843           +0.0%          +5.1%
crafter/Qwen3.5-9B         conditional-world     0.026494           -4.8%          +0.0%
crafter/Qwen3.5-9B         crossed-run          0.027381           -1.7%          +3.3%

crafter/Llama-3.1-8B       historical           0.033386           +0.0%          +5.7%
crafter/Llama-3.1-8B       conditional-world     0.031572           -5.4%          +0.0%
crafter/Llama-3.1-8B       crossed-run          0.035801           +7.2%         +13.4%

## Largest spreads, stated explicitly

- widest relative to the HISTORICAL width: +7.2% (crafter/Llama-3.1-8B, crossed-run)
- widest relative to the SMALLEST width of the same contrast: +13.4% (crafter/Llama-3.1-8B, crossed-run)

A single '%' figure without naming its denominator is not meaningful; both are reported.
