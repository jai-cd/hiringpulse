import os, requests, click, collections

H = {"Authorization": f"Token {os.environ['CRUSTDATA_API_KEY']}"}

def fetch_postings(role):
    # use web search to find job postings
    r = requests.post("https://api.crustdata.com/web/search",
        json={"query": f"\"{role}\" hiring site:linkedin.com/jobs", "limit": 50}, headers=H)
    return r.json().get("results", [])

def extract_company_domain(result):
    # naive: look in snippet / url
    import re
    m = re.search(r'at ([A-Z][\w\s]+)', result.get("snippet", ""))
    return m.group(1).strip() if m else None

def rank(role):
    posts = fetch_postings(role)
    counts = collections.Counter()
    for p in posts:
        c = extract_company_domain(p)
        if c: counts[c] += 1
    top = counts.most_common(20)
    if not top: return []
    # enrich
    r = requests.post("https://api.crustdata.com/company/enrich",
        json={"names": [c for c, _ in top]}, headers=H)
    facts = {x["name"]: x for x in r.json()}
    out = []
    for name, cnt in top:
        f = facts.get(name, {})
        velocity = cnt / max(f.get("headcount", 1), 1) * 1000
        out.append({"company": name, "openings": cnt, "headcount": f.get("headcount"), "velocity": round(velocity, 2)})
    out.sort(key=lambda x: x["velocity"], reverse=True)
    return out

@click.command()
@click.argument("role")
def cli(role):
    for row in rank(role):
        print(row)

if __name__ == "__main__":
    cli()
