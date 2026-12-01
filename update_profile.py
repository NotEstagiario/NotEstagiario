"""Update the profile card using aggregate statistics from authorized public and private repositories."""
import html, json, os, time, urllib.request, urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parent
USER = "NotEstagiario"
TOKEN = os.environ.get("ACCESS_TOKEN")
INFO = [["OS","Windows, Linux, macOS"],["Role","Software Developer | Game Developer"],["Host","Eteryun Studios"],["Focus","Game Development, Systems, Backend"],["IDE","VS Code, IntelliJ IDEA"],["."],["Languages.Programming","C#, C++, Java, Python, AS3"],["Languages.Database","MySQL, MariaDB, PostgreSQL"],["Languages.Real","Portuguese, English B2"],["."],["Projects.Main","Eteryun: Dawnbreath"],["Projects.Game","Kyōran: Shadow Rising"],[],["section","Contact"],["Email","william@eteryun.com.br"],["GitHub","NotEstagiario"],["Discord","NotFrozty"],["Instagram","@iamwillofficial"],["X","@iamwill_of"],[],["section","GitHub Stats"]]
THEMES = {"dark":["#161b22","#c9d1d9","#ffa657","#a5d6ff","#3fb950","#f85149","#616e7f"],"light":["#f6f8fa","#24292f","#953800","#0a3069","#1a7f37","#cf222e","#c2cfde"]}

def request(path, body=None):
    headers = {"User-Agent": USER, "Accept": "application/vnd.github+json"}
    if TOKEN:
        headers["Authorization"] = "Bearer " + TOKEN
    req = urllib.request.Request("https://api.github.com/" + path, headers=headers,
                                 data=json.dumps(body).encode() if body else None)
    with urllib.request.urlopen(req, timeout=60) as res:
        return res.status, json.loads(res.read() or b"null")

def graphql(query, variables):
    _, result = request("graphql", {"query": query, "variables": variables})
    if result.get("errors") or not result.get("data"):
        raise RuntimeError("GraphQL query failed; existing totals preserved")
    return result["data"]

def fetch_stats():
    # The default Actions token cannot read the other private repositories.
    _, viewer = request("user")
    if viewer["login"].lower() != USER.lower():
        raise RuntimeError("ACCESS_TOKEN must belong to the profile owner")
    repos, page = [], 1
    while True:
        _, batch = request(f"user/repos?affiliation=owner&visibility=all&per_page=100&page={page}")
        repos.extend(r for r in batch if r["owner"]["login"].lower() == USER.lower())
        if len(batch) < 100:
            break
        page += 1
    if len(repos) < 4:
        raise RuntimeError("ACCESS_TOKEN does not cover all four known repositories")
    ident = graphql("query { viewer { id } }", {})["viewer"]["id"]
    contrib = graphql(
        """query($login:String!){user(login:$login){
          repositoriesContributedTo(first:1,includeUserRepositories:false,
          contributionTypes:[COMMIT]){totalCount}
        }}""", {"login": USER})["user"]["repositoriesContributedTo"]["totalCount"]
    query = """query($owner:String!,$name:String!,$id:ID!,$cursor:String){
      repository(owner:$owner,name:$name){
        defaultBranchRef { target { ... on Commit {
          history(first:100,after:$cursor,author:{id:$id}){
            nodes { oid additions deletions }
            pageInfo { hasNextPage endCursor }
          }
        } } }
      }
    }"""
    seen, additions, deletions = set(), 0, 0
    for repo in repos:
        cursor = None
        while True:
            data = graphql(query, {"owner": repo["owner"]["login"],
                "name": repo["name"], "id": ident, "cursor": cursor})
            node = data["repository"]
            if node is None:
                raise RuntimeError("Repository unavailable; existing totals preserved")
            ref = node["defaultBranchRef"]
            if ref is None:  # Empty repository.
                break
            history = ref["target"]["history"]
            for commit in history["nodes"]:
                if commit["oid"] not in seen:
                    seen.add(commit["oid"])
                    additions += commit["additions"]
                    deletions += commit["deletions"]
            page_info = history["pageInfo"]
            if not page_info["hasNextPage"]:
                break
            cursor = page_info["endCursor"]
    _, user = request("users/" + USER)
    return dict(repos=len(repos), stars=sum(r["stargazers_count"] for r in repos),
                followers=user["followers"], contributed=contrib,
                commits=len(seen), add=additions, dele=deletions,
                loc=additions-deletions)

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
    out = [rule("william@eteryun")]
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
    info_rows = rows(s)
    height = max(530, 30 + (len(info_rows)-1)*20 + 20)
    out=['<?xml version="1.0" encoding="UTF-8"?>',
         f'<svg xmlns="http://www.w3.org/2000/svg" font-family="monospace" width="985px" height="{height}px" viewBox="0 0 985 {height}" font-size="16px">',
         "<style>",f".key {{fill: {k};}}",f".value {{fill: {v};}}",
         f".addColor {{fill: {a};}}",f".delColor {{fill: {d};}}",
         f".cc {{fill: {c};}}","text, tspan {white-space: pre;}","</style>",
         f'<rect width="985px" height="{height}px" fill="{bg}" rx="15"/>',
         f'<text x="15" y="30" fill="{fg}" class="ascii" xml:space="preserve">']
    def positions(x, offset, length, step):
        return " ".join(f"{x+(offset+i)*step:.1f}" for i in range(length))
    for i,line in enumerate(art.splitlines()):
        xs=positions(15,0,len(line),9.6)
        out.append(f'<tspan x="{xs}" y="{30+i*20}">{html.escape(line,quote=False)}</tspan>')
    out.extend(["</text>",f'<text x="390" y="30" fill="{fg}" xml:space="preserve">'])
    for i,row in enumerate(info_rows):
        total=sum(len(t) for t,_ in row)
        if not total:
            continue
        step=min(9.6,576/total)
        parts=[]
        offset=0
        for t,cls in row:
            if not t:
                continue
            xs=positions(390,offset,len(t),step)
            y=f' y="{30+i*20}"' if offset==0 else ""
            attr=f' class="{cls}"' if cls else ""
            parts.append(f'<tspan x="{xs}"{y}{attr}>{html.escape(t,quote=False)}</tspan>')
            offset+=len(t)
        out.append("".join(parts))
    out.extend(["</text>","</svg>"])
    return "\n".join(out)+"\n"

def main():
    cache=ROOT/"stats.json"
    s=json.loads(cache.read_text()) if cache.exists() else {}
    if not TOKEN:
        print("ACCESS_TOKEN is not configured; keeping existing profile totals.")
        return
    try:
        new = fetch_stats()
        if new["repos"] < s.get("repos", 0):
            raise RuntimeError("Repository access decreased; existing totals preserved")
    except Exception as e:
        raise SystemExit("Full statistics refresh failed; existing totals preserved (" + type(e).__name__ + ")")
    s = new
    cache.write_text(json.dumps(s,indent=2)+"\n",encoding="utf-8")
    for theme,colors in THEMES.items():
        art=(ROOT/"ascii.txt").read_text(encoding="utf-8")
        (ROOT/f"{theme}_mode.svg").write_text(render(art,colors,s),encoding="utf-8")
if __name__=="__main__":
    main()
