#!/usr/bin/env python3
# 매일 Supabase 백업 → backups/YYYY-MM-DD.json 저장 + 90일 지난 파일 삭제 (C안)
# 표준 라이브러리만 사용 (pip install 불필요)
import os, json, datetime, glob, re, urllib.request, urllib.parse

SUPA_URL = "https://nmsrzdlgmaaqqcalfbhr.supabase.co"
SUPA_KEY = "sb_publishable_ZWCmMNsV1La-yMawjhzUtg_FWQp7-O1"
BACKUP_DIR = "backups"
KEEP_DAYS = 90
KST = datetime.timezone(datetime.timedelta(hours=9))


def sb_get(params):
    url = f"{SUPA_URL}/rest/v1/store?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={
        "apikey": SUPA_KEY,
        "Authorization": f"Bearer {SUPA_KEY}",
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def main():
    today = datetime.datetime.now(KST).strftime("%Y-%m-%d")

    accounts = sb_get({"k": "eq.accounts", "select": "v"})
    company = sb_get({"k": "eq.company_overrides", "select": "v"})
    plan_rows = sb_get({"k": "like.plan:%", "select": "k,v"})

    accounts = accounts[0]["v"] if accounts else []
    company = company[0]["v"] if company else {}
    plans = {row["k"]: row["v"] for row in plan_rows}

    backup = {
        "backup_date_kst": today,
        "accounts": accounts,
        "company_overrides": company,
        "plans": plans,
    }
    os.makedirs(BACKUP_DIR, exist_ok=True)
    path = os.path.join(BACKUP_DIR, f"{today}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(backup, f, ensure_ascii=False, indent=2)
    print(f"백업 저장: {path} (계정 {len(accounts)} · 업체명 {len(company)} · plan {len(plans)})")

    # 90일 지난 파일 삭제
    cutoff = (datetime.datetime.now(KST) - datetime.timedelta(days=KEEP_DAYS)).date()
    removed = 0
    for fp in glob.glob(os.path.join(BACKUP_DIR, "*.json")):
        m = re.match(r"(\d{4}-\d{2}-\d{2})\.json$", os.path.basename(fp))
        if not m:
            continue
        try:
            fdate = datetime.date.fromisoformat(m.group(1))
        except ValueError:
            continue
        if fdate < cutoff:
            os.remove(fp)
            removed += 1
    print(f"90일 경과 파일 삭제: {removed}개 (기준: {cutoff} 이전)")


if __name__ == "__main__":
    main()
