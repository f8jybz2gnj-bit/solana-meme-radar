import os
import time
from datetime import datetime, timezone

import requests

BASE = "https://api.dexscreener.com"
HEADERS = {"User-Agent": "SolanaMemeRadar/0.1"}
MAX_AGE_HOURS = int(os.getenv("MAX_AGE_HOURS", "24"))
MAX_CANDIDATES = 2


def get_json(url):
    response = requests.get(url, headers=HEADERS, timeout=20)
    response.raise_for_status()
    return response.json()


def utc_now():
    return datetime.now(timezone.utc)


def pair_age_hours(pair):
    created = pair.get("pairCreatedAt")
    if not created:
        return None
    return max(0.0, (utc_now().timestamp() * 1000 - created) / 3_600_000)


def safe_num(value):
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return 0.0


def discover_solana_tokens():
    candidates = {}
    endpoints = [
        f"{BASE}/token-profiles/latest/v1",
        f"{BASE}/token-boosts/latest/v1",
    ]
    for url in endpoints:
        try:
            data = get_json(url)
        except Exception as exc:
            print(f"[WARN] Could not fetch {url}: {exc}")
            continue
        if not isinstance(data, list):
            continue
        for item in data:
            if item.get("chainId") != "solana":
                continue
            address = item.get("tokenAddress")
            if address:
                candidates[address] = item
        time.sleep(0.25)
    return list(candidates.keys())


def fetch_pairs(token_address):
    url = f"{BASE}/token-pairs/v1/solana/{token_address}"
    try:
        data = get_json(url)
        return data if isinstance(data, list) else []
    except Exception as exc:
        print(f"[WARN] Pair lookup failed for {token_address}: {exc}")
        return []


def score_pair(pair, age_hours):
    liquidity = safe_num((pair.get("liquidity") or {}).get("usd"))
    volume = safe_num((pair.get("volume") or {}).get("h24"))
    txns = pair.get("txns") or {}
    h1 = txns.get("h1") or {}
    buys = safe_num(h1.get("buys"))
    sells = safe_num(h1.get("sells"))
    score = 0

    if age_hours is not None and age_hours <= 6:
        score += 3
    elif age_hours is not None and age_hours <= 24:
        score += 2
    if liquidity >= 10_000:
        score += 2
    elif liquidity >= 3_000:
        score += 1
    if volume >= 10_000:
        score += 2
    elif volume >= 2_000:
        score += 1
    if buys + sells >= 10 and buys > sells:
        score += 1
    if liquidity > 0 and volume / liquidity >= 0.5:
        score += 1
    return score, buys, sells, liquidity, volume


def collect_candidates():
    results = []
    for address in discover_solana_tokens():
        for pair in fetch_pairs(address):
            if pair.get("chainId") != "solana":
                continue
            age = pair_age_hours(pair)
            if age is None or age > MAX_AGE_HOURS:
                continue
            score, buys, sells, liquidity, volume = score_pair(pair, age)
            base = pair.get("baseToken") or {}
            quote = pair.get("quoteToken") or {}
            results.append({
                "score": score,
                "name": base.get("name") or "Unknown",
                "symbol": base.get("symbol") or "UNKNOWN",
                "address": base.get("address") or address,
                "age": age,
                "market_cap": safe_num(pair.get("marketCap") or pair.get("fdv")),
                "liquidity": liquidity,
                "volume": volume,
                "buys": buys,
                "sells": sells,
                "url": pair.get("url") or "",
                "pair": pair.get("pairAddress") or "",
            })
        time.sleep(0.15)

    # De-duplicate token addresses, keeping the pair with the strongest score/liquidity.
    best = {}
    for item in results:
        key = item["address"]
        if key not in best or (item["score"], item["liquidity"]) > (
            best[key]["score"], best[key]["liquidity"]
        ):
            best[key] = item
    return sorted(best.values(), key=lambda x: (x["score"], x["volume"]), reverse=True)


def format_report(candidates):
    qualified = [c for c in candidates if c["score"] >= 4][:MAX_CANDIDATES]
    stamp = utc_now().strftime("%Y-%m-%d %H:%M UTC")
    if not qualified:
        return f"Solana Meme Radar — {stamp}\nNo candidate met the minimum screening threshold."

    lines = [f"Solana Meme Radar — {stamp}", "Research shortlist (not a buy recommendation):"]
    for i, c in enumerate(qualified, 1):
        lines += [
            "",
            f"{i}. {c['name']} (${c['symbol']}) — score {c['score']}/9",
            f"Contract: {c['address']}",
            f"Pair age: {c['age']:.1f} hours",
            f"Market cap/FDV: ${c['market_cap']:,.0f}" if c["market_cap"] else "Market cap/FDV: unavailable",
            f"Liquidity: ${c['liquidity']:,.0f}",
            f"24h volume: ${c['volume']:,.0f}",
            f"1h buys/sells: {c['buys']:.0f}/{c['sells']:.0f}",
            f"Chart: {c['url'] or 'unavailable'}",
            f"Solscan: https://solscan.io/token/{c['address']}",
            "Risks: early-token data may be incomplete; verify holders, creator wallet, pool lock and contract independently.",
        ]
    return "\n".join(lines)


def send_telegram(message):
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        print("[INFO] Telegram secrets not configured; report will appear in Actions log.")
        return
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    response = requests.post(url, json={"chat_id": chat_id, "text": message}, timeout=20)
    response.raise_for_status()


def main():
    print("[INFO] Scanning latest DexScreener Solana profiles/boosts...")
    candidates = collect_candidates()
    report = format_report(candidates)
    print(report)
    send_telegram(report)


if __name__ == "__main__":
    main()
