"""Collect public WT Live counters using a real Chromium browser; never infer missing counters."""
import argparse, csv, json, re, time
from datetime import datetime, timezone, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
from urllib.parse import urljoin
from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
CONFIG = json.loads((ROOT / "config.json").read_text())
BASE = "https://live.warthunder.com"
EAST = ZoneInfo("America/Detroit")
NA = "NA"
FIELDS = ["timestamp_utc","timestamp_est","time_precision","post_id","title","views","likes","downloads","comments","status"]
ACCOUNT_FIELDS = ["timestamp_utc","timestamp_est","time_precision","subscribers","reputation","posts","comments","discovered_posts","status"]

def stamp():
    d = datetime.now(timezone.utc)
    return d.isoformat(timespec="seconds"), d.astimezone(EAST).isoformat(timespec="seconds")

def append(path, fields, row):
    new = not path.exists() or not path.stat().st_size
    with path.open("a",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=fields)
        if new: w.writeheader()
        w.writerow({k:row.get(k,NA) for k in fields})

def rows(path):
    if not path.exists(): return []
    with path.open(encoding="utf-8",newline="") as f: return list(csv.DictReader(f))

def val(pattern,s):
    m=re.search(pattern,s,re.I|re.M)
    return int(re.sub(r"[,\s]","",m[1])) if m else NA

NUM=r"([0-9][0-9,]*)"
def account(text):
    return {"subscribers": val(NUM+r"\s*subscribers\b",text),
            "reputation": val(r"Reputation:\s*"+NUM,text),
            "posts":val(NUM+r"\s*posts\b",text),
            "comments":val(NUM+r"\s*comments\b",text)}

def parse_post(text):
    # Restrict extraction to modal text. Adjacent feed cards display icons, not the
    # explicit Like/Download/Views row. A complete anchor row is required.
    m=re.search(r"\bLike[^0-9]{0,35}"+NUM+r"\s*Download[^0-9]{0,35}"+NUM+r"\s*(?:Share[^0-9]{0,35})?Views[^0-9]{0,35}"+NUM,text,re.I)
    if not m:
        # Non-downloadable posts (images/videos) can have a Like/Share/Views
        # row without Download. Preserve unavailable downloads as NA.
        alt=re.search(r"\bLike[^0-9]{0,35}"+NUM+r"\s*(?:Share[^0-9]{0,35})?Views[^0-9]{0,35}"+NUM,text,re.I)
        if not alt: return {k:NA for k in ("views","likes","downloads","comments")}
        after=text[alt.end():]
        c=re.search(r"^\s*"+NUM+r"\s+comments?\s*$",after,re.I|re.M)
        return {"likes":int(alt[1].replace(",","")),"views":int(alt[2].replace(",","")),"downloads":NA,"comments":int(c[1].replace(",","")) if c else (0 if re.search(r"\bno comments\b",after,re.I) else NA)}
    c=re.search(r"^\s*"+NUM+r"\s+comments?\s*$",text[m.end():],re.I|re.M)
    return {"likes":int(m[1].replace(",","")),"downloads":int(m[2].replace(",","")),
            "views":int(m[3].replace(",","")),"comments":int(c[1].replace(",","")) if c else (0 if re.search(r"\bno comments\b",text[m.end():],re.I) else NA)}

def close_cookie(page):
    try:
        b=page.get_by_text("Deny",exact=True)
        if b.count() and b.first.is_visible(): b.first.click(timeout=2000)
    except PWTimeout: pass

def stop_if_blocked(page,response):
    if response and response.status in (403,429,503):
        raise RuntimeError(f"site_status_{response.status}")
    t=page.title().lower()
    if any(word in t for word in ("just a moment","access denied","captcha","verify you are human")):
        raise RuntimeError("verification_or_access_denied")

def discover(page):
    response=page.goto(CONFIG["profile_url"],wait_until="domcontentloaded",timeout=45000)
    stop_if_blocked(page,response)
    page.get_by_text("subscribers",exact=False).first.wait_for(timeout=20000)
    close_cookie(page)
    a=account(page.locator("body").inner_text())
    if a["subscribers"] == NA or a["reputation"] == NA: raise RuntimeError("profile_counters_missing")
    # Public all-time filter, if present; no login or access-control bypass.
    select=page.locator("select#feedPeriodSelection")
    if select.count():
        try: select.select_option(label="all the time")
        except Exception: pass
    found={}
    stable=0
    for _ in range(20):
        # The card's own lang_group identifier is authoritative; description
        # links can reference unrelated skins and must never seed the catalog.
        cards=page.locator('[id^="lang_group_"], [class*="lang_group_"]').evaluate_all("""els => els.map(card=>{
          let key=(card.id||'')+' '+(typeof card.className==='string'?card.className:'');
          let m=key.match(/lang_group_(\\d+)/);
          let own=Array.from(card.querySelectorAll('a[href*="/user/43465057"]')).some(a=>a.textContent.trim().toLowerCase()==='cuori');
          return {id:m?.[1],own};
        })""")
        before=len(found)
        for card in cards:
            pid=card["id"]
            if pid and card["own"] and pid not in CONFIG.get("excluded_post_ids",[]):
                found[pid]=CONFIG["aliases"].get(pid,f"WT Live #{pid}")
        if len(found)==before: stable+=1
        else: stable=0
        if stable>=5: break
        page.mouse.wheel(0,3000)
        page.wait_for_timeout(1800)
    return a,found

def collect_metadata(page, post_id):
    """Read only the matching public post modal; avoid unrelated feed cards."""
    modal = page.locator(f'.wrapper[lang_group="{post_id}"]')
    try:
        modal.locator('.post_content .description').first.wait_for(timeout=10000)
        m = modal.evaluate("""e => {
          const desc=e.querySelector('.post_content .description');
          const date=e.querySelector('.title_wrapper .date');
          const author=e.querySelector('.title_wrapper .nickname');
          const img=e.querySelector('.post_content > .image img, .post_content .images_slider .slides img');
          return {author:author?.textContent.trim(), unix:date?.getAttribute('unix'),
            published_label:date?.textContent.trim(), cover:img?.src,
            post_type:e.classList.contains('image')?'image':e.classList.contains('camouflage')?'camouflage':null,
            tags:Array.from(desc?.querySelectorAll('a.WTL-Embed-Hashtag')||[]).map(x=>x.textContent.trim()),
            description:desc?.innerText||''};
        }""")
    except Exception:
        return {}
    if not m or (m.get("author") or "").casefold() != CONFIG["author"].casefold():
        return {}
    out = {k:m[k] for k in ("cover","post_type","published_label") if m.get(k)}
    try:
        ts=datetime.fromtimestamp(int(m["unix"]),timezone.utc)
        if 2012<=ts.year<=datetime.now(timezone.utc).year:
            out["published_at"]=ts.isoformat()
            out["published_date"]=ts.astimezone(EAST).date().isoformat()
    except (ValueError, TypeError, KeyError, OverflowError, OSError): pass
    out["tags"] = list(dict.fromkeys(m.get("tags",[])))
    # New posts: derive a display label from the author's explicit wording,
    # keeping manually reviewed catalog labels authoritative.
    desc=m.get("description","")
    char=re.search(r"(?:The characters? (?:is|are)|This skin features)\s+(.+?)(?:\s*,?\s+from\b|\n)",desc,re.I)
    veh=re.search(r"(?:Compatible with|(?:The skin|The camouflage|This(?: skin)?) could be used on)\s+(?:the\s+)?([^\n]+)",desc,re.I)
    source=re.search(r"(?:from (?:video game|manga|anime)\s+)([^\n.]+)",desc,re.I)
    if char: out["character_en"]=char[1].strip(" ,.")
    if veh:
        v=re.split(r",?\s+I hope\b|,\s+include:|,\s*including",veh[1],flags=re.I)[0].strip(" .,:")
        if v and not v.lower().startswith("the following"): out["vehicle"]=v
    if source: out["franchise"]=source[1].strip(" ,.")
    if "character_en" in out and "vehicle" in out:
        out["title"]=out["vehicle"]+" · "+out["character_en"]
    if re.search(r"commissioned by|as request by|约稿|委托",desc,re.I): out["commission"]="约稿"
    out["metadata_checked_at"]=stamp()[0]
    return out

def is_blocked(error):
    return any(x in str(error) for x in ("site_status_", "verification_or_access_denied"))

def available(value):
    return str(value).isdigit()

def core_complete(row, meta):
    keys = ["views", "likes"]
    if meta.get("post_type") not in ("image", "video"):
        keys.append("downloads")
    return all(available(row.get(k)) for k in keys)

def latest_snapshots(history, metadata):
    latest = {}
    for row in history:
        if row["status"] not in ("verified", "partial"):
            continue
        pid = row["post_id"]
        old = latest.get(pid)
        if old is None or core_complete(row, metadata.get(pid, {})) or not core_complete(old, metadata.get(pid, {})):
            latest[pid] = row
    return latest

def collect_post(page,post_id,metadata=None):
    result = {k:NA for k in ("views","likes","downloads","comments")}
    for attempt in range(2):
        try:
            response=page.goto(f"{BASE}/post/{post_id}/en/",wait_until="domcontentloaded",timeout=45000)
            stop_if_blocked(page,response)
            close_cookie(page)
            modal=page.locator(f'.wrapper[lang_group="{post_id}"]').first
            modal.locator(".post_controls").wait_for(state="visible",timeout=20000)
            author=modal.locator(".title_wrapper .nickname").first.inner_text(timeout=10000)
            if author.strip().casefold() != CONFIG["author"].casefold():
                raise RuntimeError("post_author_unverified")
            post_classes=(modal.get_attribute("class") or "").split()
            post_meta={"post_type":next((x for x in ("image","video","camouflage") if x in post_classes),None)}
            for _ in range(12):
                controls=modal.locator(".post_controls").inner_text(timeout=10000)
                result=parse_post(controls)
                # Comments may be outside the controls, but must still belong to this post modal.
                if core_complete(result,post_meta):
                    modal_result=parse_post(modal.inner_text(timeout=10000))
                    if all(modal_result[k]==result[k] for k in ("views","likes","downloads")):
                        result["comments"]=modal_result["comments"]
                if core_complete(result,post_meta) and any(isinstance(v,int) and v>0 for v in result.values()):
                    # Missing comments (and non-downloadable image posts) are not failures of the core counters.
                    if metadata is not None:
                        metadata.update(collect_metadata(page,post_id))
                    return result
                page.wait_for_timeout(1000)
            print(f"{post_id}: counters absent on attempt {attempt+1}; control text={modal.locator('.post_controls').inner_text(timeout=3000)[:250]!r}")
        except Exception as e:
            if is_blocked(e) or "post_author_unverified" in str(e) or attempt==1:
                raise
            print(f"{post_id}: retry after {type(e).__name__}: {str(e)[:160]}")
        if attempt==0:
            page.wait_for_timeout(3000)
    return result if any(isinstance(v,int) and v>0 for v in result.values()) else {k:NA for k in result}

def scheduled_due(previous, now):
    if not previous or not previous.get("generated_at"):
        return True
    try:
        age = now - datetime.fromisoformat(previous["generated_at"])
    except (ValueError, TypeError):
        return True
    health = previous.get("health", {})
    minutes = 50 if health.get("status") in ("ok", "partial") else 25
    return age >= timedelta(minutes=minutes)

def run():
    parser=argparse.ArgumentParser()
    parser.add_argument("--all",action="store_true",help="sample all known posts now")
    parser.add_argument("--scheduled",action="store_true",help="skip redundant scheduled attempts")
    args=parser.parse_args()
    previous_path=DATA/"latest.json"
    if args.scheduled and not args.all and previous_path.exists():
        old=json.loads(previous_path.read_text())
        if not scheduled_due(old, datetime.now(timezone.utc)):
            print("Scheduled backup skipped: last run was recent.")
            return 0
    DATA.mkdir(exist_ok=True)
    known_path=DATA/"posts.json"
    known=json.loads(known_path.read_text()) if known_path.exists() else {}
    known.update(CONFIG["aliases"])
    catalog_path=ROOT/"catalog.json"
    catalog=json.loads(catalog_path.read_text()) if catalog_path.exists() else {}
    meta_path=DATA/"metadata.json"
    metadata=json.loads(meta_path.read_text()) if meta_path.exists() else {}
    for pid,m in catalog.items():
        known[pid]=m["title"]
        metadata[pid]={**m,**metadata.get(pid,{})}
        # Keep curated labels and classification; exact timestamps from the modal take precedence.
        for k in ("title","vehicle","character","character_en","franchise","branch","nation","commission"):
            if m.get(k): metadata[pid][k]=m[k]
    for pid in CONFIG.get("excluded_post_ids",[]): known.pop(pid,None)
    previous=rows(DATA/"post_metrics.csv")
    last={}
    for r in previous:
        if r["status"] in ("verified","partial") and core_complete(r, metadata.get(r["post_id"], {})) and r["time_precision"]=="second":
            try: last[r["post_id"]]=datetime.fromisoformat(r["timestamp_utc"])
            except ValueError: pass
    attempts=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True)
        context=browser.new_context(locale="en-US",timezone_id="America/Detroit",viewport={"width":1360,"height":940})
        page=context.new_page()
        a={}; discovered={}; status="verified"
        try:
            a,discovered=discover(page)
            for pid,title in discovered.items(): known.setdefault(pid,title)
            if not isinstance(a["posts"],int) or len(discovered)<a["posts"]: status="discovery_incomplete"
            elif any(v==NA for v in a.values()): status="partial"
        except Exception as e:
            status=f"error:{str(e)[:140]}"
            print(f"profile: {status}")
        t,et=stamp()
        append(DATA/"account_metrics.csv",ACCOUNT_FIELDS,dict(a,timestamp_utc=t,timestamp_est=et,time_precision="second",discovered_posts=len(discovered),status=status))
        known_path.write_text(json.dumps(known,ensure_ascii=False,indent=2)+"\n")
        blocked=is_blocked(status)
        if not blocked:
            now=datetime.now(timezone.utc)
            ids=sorted(known,key=lambda x:(x not in CONFIG["hourly_post_ids"],-int(x)))
            for pid in ids[:CONFIG["max_posts_per_run"]]:
                m=metadata.get(pid,{})
                needs_metadata=not m.get("metadata_checked_at") or not m.get("published_at")
                recent=False
                try: recent=timedelta(0)<=now-datetime.fromisoformat(m["published_at"])<timedelta(hours=CONFIG.get('focus_interval_hours', 336))
                except (KeyError,ValueError,TypeError): pass
                if not args.all and not needs_metadata and not recent and pid not in CONFIG["hourly_post_ids"] and pid in last and now-last[pid]<timedelta(hours=CONFIG["legacy_interval_hours"]): continue
                v={}; st="verified"
                try:
                    observed={}
                    v=collect_post(page,pid,observed)
                    if observed:
                        m=metadata.setdefault(pid,{})
                        for k,value in observed.items():
                            if k in ("title","vehicle","character_en","franchise","commission") and catalog.get(pid,{}).get(k): continue
                            if value is not None: m[k]=value
                        if m.get("title"): known[pid]=m["title"]
                    if any(x==NA for x in v.values()): st="partial" if any(x!=NA for x in v.values()) else "unverified"
                except Exception as e:
                    st=f"error:{str(e)[:140]}"
                t,et=stamp()
                append(DATA/"post_metrics.csv",FIELDS,dict(v,timestamp_utc=t,timestamp_est=et,post_id=pid,title=known[pid],time_precision="second",status=st))
                attempts.append((pid,st,v))
                print(pid,st,v)
                if is_blocked(st): break
                time.sleep(CONFIG["request_spacing_seconds"])
        browser.close()
    meta_path.write_text(json.dumps(metadata,ensure_ascii=False,indent=2)+"\n")
    known_path.write_text(json.dumps(known,ensure_ascii=False,indent=2)+"\n")
    # Always publish data, including failures, without replacing valid historical observations.
    post_rows=rows(DATA/"post_metrics.csv"); account_rows=rows(DATA/"account_metrics.csv")
    latest=latest_snapshots(post_rows, metadata)
    core_failures=[pid for pid,st,v in attempts if not core_complete(v,metadata.get(pid,{}))]
    account_core=all(available(a.get(k)) for k in ("subscribers","reputation","posts"))
    failed=not account_core or not attempts or bool(core_failures) or status.startswith("error") or status=="discovery_incomplete"
    partial=status=="partial" or any(st=="partial" for _,st,_ in attempts)
    health={"status":"degraded" if failed else "partial" if partial else "ok",
            "account_status":status,"attempted":len(attempts),
            "core_success":len(attempts)-len(core_failures),"failed_post_ids":core_failures,
            "partial_post_ids":[pid for pid,st,_ in attempts if st=="partial"],
            "last_valid_post_at":max((r["timestamp_utc"] for pid,r in latest.items() if core_complete(r,metadata.get(pid,{}))),default=None)}
    result={"generated_at":stamp()[0],"posts":known,"latest":latest,"history":post_rows,"accounts":account_rows,"metadata":metadata,"health":health}
    (DATA/"latest.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
    (ROOT/"docs"/"latest.json").write_text(json.dumps(result,ensure_ascii=False)+"\n")
    print("Run health:",json.dumps(health))
    return 1 if failed else 0

if __name__=="__main__": raise SystemExit(run())
