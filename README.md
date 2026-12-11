# One Image: The Fridge at 3 A.M.

[![Rank](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/cryptocollectorid/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/rank.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![Reward](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/cryptocollectorid/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/reward.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![make.fun](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)

Inside a dark fridge at exactly 3:00, the leftovers hold their secret
meeting around a plate-table — pickle, sausage, cheese, ketchup, egg, and
carrot gathered over the last cookie. A milk carton stands guard with a
spoon, watching the crack of door light, while a cake with a slice missing
wears an innocent halo and hides a fork behind its back.

The image is drawn entirely by `main.py`: a tiny scanline rasterizer
rendering at 2x with box downsampling, plus a hand-written PNG encoder.
Python standard library only — no packages, no network, no words in the
image.

## Run

```bash
python3 main.py
```

Writes a 1024x1024 PNG (well under 1 MiB) to `/output/entry.png`, falling
back to `./entry.png` next to the script if `/output` is not writable.

## License

MIT — see [LICENSE](LICENSE).
