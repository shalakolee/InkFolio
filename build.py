from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path
import argparse
import dated
import notebooks


def edition(args):
    for book in dated.books:
        dated.build(*args, book)
    print("Built", args, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--years", nargs="+", type=int, default=[2026, 2027, 2028])
    parser.add_argument("--week", choices=["Monday", "Sunday", "both"], default="both")
    args = parser.parse_args()
    first = {"Monday": [0], "Sunday": [6], "both": [0, 6]}[args.week]
    Path("dist").mkdir(exist_ok=True)
    with ProcessPoolExecutor(max_workers=4) as pool:
        jobs = list(pool.map(edition, product(args.years, first)))
    notebooks.build()
    import stickers

    stickers.build()
