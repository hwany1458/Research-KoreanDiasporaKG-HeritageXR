"""JOCCH extraction kit v2 (2026-11-26).

Runs the same extraction instructions over the page texts stored in the first run (snapshots/*.txt),
so that repeated runs and other models see exactly the same input.

usage:
  python extract_run.py --provider anthropic --model claude-sonnet-5 --out out_run2
  python extract_run.py --provider openai    --model <gpt model id>  --out out_gpt
  python extract_run.py ... --only A01,B03      (test on a few items)
"""
import argparse, csv, datetime, hashlib, json, os, platform, sys, time, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
MAX_CHARS = 12000

TOOL = {
    "name": "record_extraction",
    "description": "Record every person name, date, place, relation and explicit identity statement found in the text, each with a verbatim quote.",
    "input_schema": {
        "type": "object",
        "properties": {
            "person_names": {"type": "array", "items": {"type": "object", "properties": {
                "name_as_written": {"type": "string"}, "role_as_written": {"type": "string"}, "quote": {"type": "string"}},
                "required": ["name_as_written", "quote"]}},
            "dates": {"type": "array", "items": {"type": "object", "properties": {
                "date_as_written": {"type": "string"}, "event_or_field_label": {"type": "string"}, "about": {"type": "string"}, "quote": {"type": "string"}},
                "required": ["date_as_written", "event_or_field_label", "quote"]}},
            "places": {"type": "array", "items": {"type": "object", "properties": {
                "place_as_written": {"type": "string"}, "relation_as_written": {"type": "string"}, "about": {"type": "string"}, "quote": {"type": "string"}},
                "required": ["place_as_written", "relation_as_written", "quote"]}},
            "relations": {"type": "array", "items": {"type": "object", "properties": {
                "subject_as_written": {"type": "string"}, "relation_as_written": {"type": "string"}, "object_as_written": {"type": "string"}, "quote": {"type": "string"}},
                "required": ["subject_as_written", "relation_as_written", "object_as_written", "quote"]}},
            "identity_statements": {"type": "array", "items": {"type": "object", "properties": {
                "name_a": {"type": "string"}, "name_b": {"type": "string"}, "quote": {"type": "string"}},
                "required": ["name_a", "name_b", "quote"]}},
        },
        "required": ["person_names", "dates", "places", "relations", "identity_statements"],
    },
}
VALUE_KEY = {"person_names": "name_as_written", "dates": "date_as_written", "places": "place_as_written"}


def sha(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def chunks(text):
    out, cur = [], ""
    for line in text.splitlines(keepends=True):
        while len(line) > MAX_CHARS:
            if cur:
                out.append(cur); cur = ""
            out.append(line[:MAX_CHARS]); line = line[MAX_CHARS:]
        if len(cur) + len(line) > MAX_CHARS:
            out.append(cur); cur = ""
        cur += line
    if cur or not out:
        out.append(cur)
    return out


def call_anthropic(client, model, system, user):
    r = client.messages.create(model=model, max_tokens=16000, system=system,
                               tools=[TOOL], tool_choice={"type": "tool", "name": "record_extraction"},
                               messages=[{"role": "user", "content": user}])
    data = next((b.input for b in r.content if getattr(b, "type", "") == "tool_use"), None)
    return data, {"input_tokens": r.usage.input_tokens, "output_tokens": r.usage.output_tokens}


def call_openai(client, model, system, user):
    fn = {"type": "function", "function": {"name": TOOL["name"], "description": TOOL["description"], "parameters": TOOL["input_schema"]}}
    r = client.chat.completions.create(model=model, tools=[fn],
                                       tool_choice={"type": "function", "function": {"name": "record_extraction"}},
                                       messages=[{"role": "system", "content": system}, {"role": "user", "content": user}])
    calls = r.choices[0].message.tool_calls or []
    data = json.loads(calls[0].function.arguments) if calls else None
    u = r.usage
    return data, {"input_tokens": u.prompt_tokens, "output_tokens": u.completion_tokens}


STOP_WORDS = ("does not exist", "model_not_found", "not_found_error", "credit balance", "insufficient_quota", "billing", "exceeded your current quota", "invalid x-api-key",
              "incorrect api key", "authentication", "permission")


class StopRun(Exception):
    pass


def check(entry, kind, text):
    q = entry.get("quote") or ""
    entry["quote_found_exact"] = q in text
    entry["quote_found_after_nfc"] = unicodedata.normalize("NFC", q) in unicodedata.normalize("NFC", text)
    if kind in VALUE_KEY:
        v = entry.get(VALUE_KEY[kind]) or ""
        entry["value_in_quote"] = v in q
        entry["value_in_text"] = v in text


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--provider", choices=["anthropic", "openai"], required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    system = open(os.path.join(HERE, "system_prompt.txt"), encoding="utf-8").read()
    if a.provider == "anthropic":
        import anthropic; client = anthropic.Anthropic(); sdk = ("anthropic", anthropic.__version__); call = call_anthropic
    else:
        import openai; client = openai.OpenAI(); sdk = ("openai", openai.__version__); call = call_openai
        try:
            client.models.retrieve(a.model)
        except Exception as e:
            print("=" * 60)
            print(f"모델 이름 '{a.model}' 을(를) 이 계정에서 쓸 수 없습니다: {type(e).__name__}")
            try:
                ids = sorted(m.id for m in client.models.list() if m.id.startswith(("gpt", "o")) and not any(x in m.id for x in ("audio", "realtime", "tts", "transcribe", "image", "search", "embedding")))
                print("이 계정에서 쓸 수 있는 모델 이름:")
                for i in ids: print("   ", i)
            except Exception as e2:
                print("모델 목록도 가져오지 못했습니다:", e2)
            print("위 목록에서 이름을 골라 run_gpt.bat 을 다시 실행하세요.")
            print("=" * 60)
            sys.exit(1)
    os.makedirs(a.out, exist_ok=True)
    items = list(csv.DictReader(open(os.path.join(HERE, "items.csv"), encoding="utf-8-sig")))
    only = {x.strip() for x in a.only.split(",") if x.strip()}
    man = {"provider": a.provider, "model": a.model, "started_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
           "input": "stored page texts from the first run (snapshots/*.txt)", "system_prompt_sha256": sha(system),
           "tool_schema_sha256": sha(json.dumps(TOOL, sort_keys=True, ensure_ascii=False)), "sampling": "provider default",
           "max_chars_per_chunk": MAX_CHARS, "python": platform.python_version(), sdk[0] + "_sdk": sdk[1]}
    jpath = os.path.join(a.out, "extractions.jsonl"); spath = os.path.join(a.out, "summary.csv")
    done = {}
    if os.path.exists(jpath):                      # resume: keep items that already finished
        for line in open(jpath, encoding="utf-8"):
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r.get("model") != a.model:
                continue                           # a different model ran into this folder before: redo
            if r.get("status") in ("ok", "no_snapshot"):
                done[r["item_id"]] = line if line.endswith("\n") else line + "\n"
        if done:
            print(f"이어서 실행: 이미 끝난 항목 {len(done)}개는 건너뜁니다.")
    old_rows = {}
    if os.path.exists(spath):
        for row in csv.reader(open(spath, encoding="utf-8-sig")):
            if row and row[0] in done: old_rows[row[0]] = row
    outf = open(jpath, "w", encoding="utf-8")
    for line in done.values(): outf.write(line)
    outf.flush()
    summ = open(spath, "w", encoding="utf-8-sig", newline="")
    sw = csv.writer(summ); sw.writerow(["item_id", "status", "n_chars", "persons", "dates", "places", "relations", "identity", "quotes_not_found", "error"])
    for row in old_rows.values(): sw.writerow(row)
    try:
        run_items(a, items, only, done, client, call, system, outf, sw, summ)
    except StopRun as e:
        print()
        print("=" * 60)
        print("API 잔액 부족 또는 키 문제로 멈췄습니다:", e)
        print("충전하거나 키를 확인한 뒤 같은 bat 파일을 다시 실행하면, 끝난 항목은 건너뛰고 이어서 진행합니다.")
        print("=" * 60)
        summ.flush(); outf.flush()
        sys.exit(1)
    man["finished_at"] = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    man["items_done"] = sum(1 for _ in open(jpath, encoding="utf-8"))
    json.dump(man, open(os.path.join(a.out, "run_manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("done ->", a.out)


def run_items(a, items, only, done, client, call, system, outf, sw, summ):
    for it in items:
        iid = it["item_id"]
        if (only and iid not in only) or iid in done:
            continue
        rec = {"item_id": iid, "tier": it["tier"], "url": it["url"], "model": a.model, "provider": a.provider}
        path = os.path.join(os.environ.get("KDC_SNAPSHOTS", os.path.join(HERE, "snapshots")), iid + ".txt")
        if not os.path.exists(path):
            rec.update(status="no_snapshot"); outf.write(json.dumps(rec, ensure_ascii=False) + "\n"); sw.writerow([iid, "no_snapshot"] + [""] * 8); continue
        text = open(path, encoding="utf-8").read()
        rec.update(snapshot_txt_sha256=sha(text), n_chars=len(text))
        parts = chunks(text); res = {k: [] for k in TOOL["input_schema"]["properties"]}; usage = {"input_tokens": 0, "output_tokens": 0}
        err = ""
        for n, part in enumerate(parts, 1):
            user = f"Item {iid} (part {n} of {len(parts)}). Extract the metadata from the text below.\n\n<text>\n{part}\n</text>"
            for attempt in range(4):
                try:
                    data, u = call(client, a.model, system, user); break
                except Exception as e:
                    err = f"{type(e).__name__}: {e}"; data, u = None, {"input_tokens": 0, "output_tokens": 0}
                    if any(w in str(e).lower() for w in STOP_WORDS):
                        raise StopRun(err)
                    time.sleep(10 * (attempt + 1))
            usage["input_tokens"] += u["input_tokens"]; usage["output_tokens"] += u["output_tokens"]
            for k in res:
                for e in (data or {}).get(k, []) or []:
                    if isinstance(e, dict):
                        e["chunk"] = n; check(e, k, part); res[k].append(e)
        rec.update(status="ok" if not err or any(res.values()) else "model_failed", n_chunks=len(parts), usage=usage,
                   extracted_at=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), result=res)
        if err: rec["last_error"] = err
        outf.write(json.dumps(rec, ensure_ascii=False) + "\n"); outf.flush()
        nf = sum(1 for k in res for e in res[k] if not e.get("quote_found_after_nfc"))
        sw.writerow([iid, rec["status"], len(text), len(res["person_names"]), len(res["dates"]), len(res["places"]), len(res["relations"]), len(res["identity_statements"]), nf, err])
        summ.flush()
        print(iid, rec["status"], len(res["person_names"]), "names", flush=True)


if __name__ == "__main__":
    main()
