"""准备第 1461 条需要的数据（放在本文件夹下的 work/，不进仓库）。

1. 克隆原作者仓库到 work/author，切到复核时的提交 bba07b5（只读它已提交的结果文件，不运行它的代码）；
2. 下载原作者发布的冻结数据 raw_freeze_2026-10-31.tar.gz，核对 SHA-256，解压到 work/author/data；
3. 从 data.binance.vision 下载 2026-11 的 U 本位永续日 K 和资金费（2026-10-25 以后还有成交的合约），
   转成和冻结数据一样的列，放到 work/fwd。

用法：python get_data.py
"""
from __future__ import annotations

import hashlib
import io
import subprocess
import sys
import tarfile
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent.parent
WORK = HERE / "work"
AUTH = WORK / "author"
FWD = WORK / "fwd"
REPO = "https://github.com/DanyangDai2000/crypto-multifactor"
COMMIT = "bba07b513b01f3b6ca8b992103e3da23de38a5d4"
TAR_URL = REPO + "/releases/download/data-freeze-2026-10-31/raw_freeze_2026-10-31.tar.gz"
TAR_SHA = "e38fc86d469fa82959fe6d5ddb08a285a9430030c9257157a862c1f4e4bd877d"
VISION = "https://data.binance.vision/data/futures/um/monthly"
KCOLS = ["ts", "open", "high", "low", "close", "volume", "close_time", "quote_volume", "count",
         "taker_buy_volume", "taker_buy_quote_volume", "ignore"]


def get(url: str, tries: int = 4) -> bytes | None:
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.parse.quote(url, safe=":/"), timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:  # 这个月没有这个合约的文件
                return None
        except Exception:
            pass
        time.sleep(2 * (i + 1))
    return None


def main():
    WORK.mkdir(exist_ok=True)
    if not (AUTH / ".git").exists():
        subprocess.run(["git", "clone", "-q", REPO, str(AUTH)], check=True)
    subprocess.run(["git", "-C", str(AUTH), "checkout", "-q", COMMIT], check=True)

    tar = WORK / "raw_freeze_2026-10-31.tar.gz"
    if not tar.exists():
        tar.write_bytes(get(TAR_URL))
    h = hashlib.sha256(tar.read_bytes()).hexdigest()
    if h != TAR_SHA:
        sys.exit(f"冻结数据哈希不对：{h}")
    if not (AUTH / "data/raw/klines/BTCUSDT.csv").exists():
        (AUTH / "data").mkdir(exist_ok=True)
        with tarfile.open(tar) as t:
            t.extractall(AUTH / "data")
    print("冻结数据：哈希一致，已解压")

    syms = []
    for p in sorted((AUTH / "data/raw/klines").glob("*.csv")):
        d = pd.read_csv(p, usecols=["ts", "quote_volume"])
        d = d[d["quote_volume"] > 0]
        if len(d) and pd.to_datetime(d["ts"].max(), unit="ms") >= pd.Timestamp("2026-10-25"):
            syms.append(p.stem)
    (FWD / "klines").mkdir(parents=True, exist_ok=True)
    (FWD / "funding").mkdir(parents=True, exist_ok=True)

    def one(s: str):
        for kind, url in (("k", f"{VISION}/klines/{s}/1d/{s}-1d-2026-11.zip"),
                          ("f", f"{VISION}/fundingRate/{s}/{s}-fundingRate-2026-11.zip")):
            b = get(url)
            if b is None:
                continue
            with zipfile.ZipFile(io.BytesIO(b)) as z:
                raw = z.read(z.namelist()[0]).decode()
            has_h = not raw[:1].isdigit() and not raw.startswith("-")
            df = pd.read_csv(io.StringIO(raw), header=0 if has_h else None)
            if kind == "k":
                df.columns = KCOLS
                df.to_csv(FWD / "klines" / f"{s}.csv", index=False)
            else:
                if not has_h:
                    df.columns = ["calc_time", "funding_interval_hours", "last_funding_rate"]
                df["symbol"] = s
                df.to_csv(FWD / "funding" / f"{s}.csv", index=False)

    with ThreadPoolExecutor(12) as ex:
        list(ex.map(one, syms))
    print("前向数据：", len(list((FWD / "klines").glob("*.csv"))), "个合约的日 K，",
          len(list((FWD / "funding").glob("*.csv"))), "个合约的资金费")


if __name__ == "__main__":
    main()
