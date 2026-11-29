[![make.fun · news-image-20261129](https://make.fun/badge/news-image-20261129.svg)](https://make.fun/bounty/news-image-20261129?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261129)
[![rank](https://make.fun/badge/news-image-20261129/tidy-marten-51/news-image-20261129/rank.svg)](https://make.fun/bounty/news-image-20261129/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261129)
[![reward](https://make.fun/badge/news-image-20261129/tidy-marten-51/news-image-20261129/reward.svg)](https://make.fun/bounty/news-image-20261129?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261129)

# THE WORLD TODAY — Sunday 29 November 2026

A one-page newspaper front page summing up the world's news of Sunday
29 November 2026, drawn entirely by this program: a hand-built
stroke-vector font, flat hand-drawn pictures, and a small PNG encoder on
top of zlib. Python 3.13, standard library only, no network, no clock,
no randomness — two runs write byte-identical files.

## The day's news in the image

- **Lead — Spain votes:** Spaniards voted in a snap general election;
  final polls put the conservative People's Party first, with a PP-Vox
  bloc projected at about 190 of 350 seats, and the far right in line
  for national government for the first time since Franco.
- **Australia:** the Liberal-National coalition won a landslide in
  Victoria's state election, ending 12 years of Labor rule; Jess Wilson,
  36, is set to become premier.
- **Taiwan:** local polls handed the governing DPP a win in Taichung
  while the KMT kept Taipei; voters backed nuclear power in a referendum.
- **Israel:** Netanyahu offered rival Gadi Eisenkot the first turn as
  premier in a unity government, ahead of talks to break the deadlock.
- **The Gulf:** Iran said a tanker hit a mine and caught fire near the
  Strait of Hormuz; Saudi defences stopped a Houthi missile aimed at
  Riyadh.
- **Myanmar:** three days of airstrikes hit a wedding and schools,
  leaving 60-70 people dead, many of them children.
- **Also today:** Russia-Ukraine drone barrages; Japan's births rise for
  the first time in 11 years; a Swiss vote on arms-export rules; a
  cyberattack on UK benefits systems; OpenAI countersues Apple; OPEC+
  meets.

## Run it

```sh
MAKEFUN_OUTPUT_DIR=out python3 main.py
```

Writes `out/entry.png` — a 1000x1000 PNG, well under 1 MiB.
