"""Update the profile card using public GitHub statistics only."""
import html, json, os, time, urllib.request, urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parent
USER = "NotEstagiario"
TOKEN = os.environ.get("ACCESS_TOKEN") or os.environ.get("GITHUB_TOKEN")
INFO = [["OS","Windows, Linux, macOS"],["Role","Software Developer | Game Developer"],["Host","Eteryun Studios"],["Focus","Game Development, Systems, Backend"],["IDE","VS Code, IntelliJ IDEA"],["."],["Languages.Programming","C#, C++, Java, Python, AS3"],["Languages.Database","MySQL, MariaDB, PostgreSQL"],["Languages.Real","Portuguese, English B2"],["."],["Projects.Main","Eteryun: Dawnbreath"],["Projects.Game","Kyōran: Shadow Rising"],[],["section","Contact"],["Email","william@eteryun.com.br"],["Discord","NotFrozty"],["Instagram","@iamwillofficial"],["X","@iamwill_of"],[],["section","GitHub Stats"]]
THEMES = {"dark":["#161b22","#c9d1d9","#ffa657","#a5d6ff","#3fb950","#f85149","#616e7f"],"light":["#f6f8fa","#24292f","#953800","#0a3069","#1a7f37","#cf222e","#c2cfde"]}

def request(path, body=None):
    headers = {"User-Agent": USER, "Accept": "application/vnd.github+json"}
    if TOKEN:
        headers["Authorization"] = "Bearer " + TOKEN
    req = urllib.request.Request("https://api.github.com/" + path, headers=headers,
                                 data=json.dumps(body).encode() if body else None)
    with urllib.request.urlopen(req, timeout=60) as res:
        return res.status, json.loads(res.read() or b"null")

def fetch_stats():
    _, user = request("users/" + USER)
    repos, page = [], 1
    while True:
        _, batch = request(f"users/{USER}/repos?type=owner&per_page=100&page={page}")
        repos.extend(r for r in batch if not r["private"])
        if len(batch) < 100:
            break
        page += 1
    s = dict(repos=len(repos), stars=sum(r["stargazers_count"] for r in repos),
             followers=user["followers"], contributed=None, commits=None, loc=None, add=None, dele=None)
    if TOKEN:
        try:
            q = "query($login:String!){user(login:$login){repositoriesContributedTo(includeUserRepositories:false,privacy:PUBLIC){totalCount}}}"
            _, result = request("graphql", {"query": q, "variables": {"login": USER}})
            s["contributed"] = result["data"]["user"]["repositoriesContributedTo"]["totalCount"]
        except Exception as e:
            print("Contribution count unavailable:", type(e).__name__)
    totals = [0, 0, 0]
    complete = True
    for r in repos:
        try:
            for attempt in range(8):
                status, data = request("repos/" + r["full_name"] + "/stats/contributors")
                if status != 202:
                    break
                time.sleep(4)
            if status == 204:
                continue
            if status != 200 or not isinstance(data, list):
                complete = False
                continue
            for c in data:
                if (c.get("author") or {}).get("login", "").lower() == USER.lower():
                    totals[0] += c["total"]
                    totals[1] += sum(w["a"] for w in c["weeks"])
                    totals[2] += sum(w["d"] for w in c["weeks"])
        except Exception as e:
            complete = False
            print("Contributor statistics unavailable:", type(e).__name__)
    if complete:
        s.update(commits=totals[0], add=totals[1], dele=totals[2], loc=totals[1]-totals[2])
    return s

def fmt(n):
    return "—" if n is None else f"{n:,}"

def seg(t,c=""):
    return (t,c)

def dots(n):
    return " " + "."*max(1,n-2) + " "

def field(k,v,w=60,prefix=". "):
    return [seg(prefix,"cc"),seg(k,"key"),seg(":"),seg(dots(w-len(prefix)-len(k)-1-len(v)),"cc"),seg(v,"value")]

def rule(t):
    return [seg(t+" -"),seg("—"*max(1,60-len(t)-5)+"-—-")]

def rows(s):
    out = [rule("william@alexandre")]
    for r in INFO:
        if not r:
            out.append([])
        elif r[0]==".":
            out.append([seg(". ","cc")])
        elif r[0]=="section":
            out.append(rule("- "+r[1]))
        else:
            out.append(field(*r))
    rv,co,cv,lv,av,dv = [fmt(s.get(k)) for k in ("repos","contributed","commits","loc","add","dele")]
    tail = f" {{Contributed: {co}}}"
    out.append([seg(". ","cc"),seg("Repos","key"),seg(":"),seg(dots(33-2-5-1-len(rv)-len(tail)),"cc"),seg(rv,"value"),seg(" {"),seg("Contributed","key"),seg(": "),seg(co,"value"),seg("}"),seg(" | ")] + field("Stars",fmt(s.get("stars")),24,""))
    out.append(field("Commits",cv,33)+[seg(" | ")]+field("Followers",fmt(s.get("followers")),24,""))
    t=f" ( {av}++, {dv}-- )"
    k="Lines of Code on GitHub"
    out.append([seg(". ","cc"),seg(k,"key"),seg(":"),seg(dots(60-2-len(k)-1-len(lv)-len(t)),"cc"),seg(lv,"value"),seg(" ( "),seg(av+"++","addColor"),seg(", "),seg(dv+"--","delColor"),seg(" )")])
    return out

def render(art, colors, s):
    bg,fg,k,v,a,d,c=colors
    out=['<?xml version="1.0" encoding="UTF-8"?>',
         '<svg xmlns="http://www.w3.org/2000/svg" font-family="ConsolasFallback,Consolas,monospace" width="1000px" height="532px" font-size="16px">',
         "<style>",
         "@font-face { src: local('Consolas'), local('Consolas Bold'); font-family: 'ConsolasFallback'; font-display: swap; -webkit-size-adjust: 109%; size-adjust: 109%; }",
         f".key {{fill: {k};}}",f".value {{fill: {v};}}",f".addColor {{fill: {a};}}",f".delColor {{fill: {d};}}",f".cc {{fill: {c};}}","text, tspan {white-space: pre;}","</style>",
         f'<rect width="1000px" height="532px" fill="{bg}" rx="15"/>',
         f'<text x="12" y="24" fill="{fg}" class="ascii" font-size="10px" font-weight="bold" xml:space="preserve">']
    for i,line in enumerate(art.splitlines()):
        out.append(f'<tspan x="12" y="{24+i*12}">{html.escape(line,quote=False)}</tspan>')
    out.extend(["</text>",f'<text x="405" y="30" fill="{fg}" xml:space="preserve">'])
    for i,row in enumerate(rows(s)):
        parts=[]
        for j,(t,cls) in enumerate(row):
            pos=f' x="405" y="{30+i*20}"' if j==0 else ""
            attr=f' class="{cls}"' if cls else ""
            parts.append(f'<tspan{pos}{attr}>{html.escape(t,quote=False)}</tspan>')
        if parts:
            out.append("".join(parts))
    out.extend(["</text>","</svg>"])
    return "\n".join(out)+"\n"

def main():
    cache=ROOT/"stats.json"
    s=json.loads(cache.read_text()) if cache.exists() else {}
    try:
        new=fetch_stats()
        s.update({k:v for k,v in new.items() if v is not None})
        cache.write_text(json.dumps(s,indent=2)+"\n",encoding="utf-8")
    except Exception as e:
        print("Stats unavailable; retaining public aggregate cache:",type(e).__name__)
    for theme,colors in THEMES.items():
        art=(ROOT/f"ascii_{theme}.txt").read_text(encoding="utf-8")
        (ROOT/f"{theme}_mode.svg").write_text(render(art,colors,s),encoding="utf-8")
if __name__=="__main__":
    main()
