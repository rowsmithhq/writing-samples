import json

# Local stand-in for Hygraph's Content API: answers a postsConnection query
# in the Relay shape (edges with cursors, plus pageInfo).
POSTS = [{"id": f"p{i:02d}", "title": f"Post {i}"} for i in range(1, 24)]


def content_api(query, variables):
    first, after = variables["first"], variables.get("after")
    start = 0 if after is None else int(after) + 1
    page = POSTS[start:start + first]
    edges = [{"cursor": str(start + i), "node": n} for i, n in enumerate(page)]
    return {"data": {"postsConnection": {"edges": edges, "pageInfo": {
        "hasNextPage": start + first < len(POSTS),
        "endCursor": edges[-1]["cursor"] if edges else None}}}}


QUERY = """query Posts($first: Int!, $after: String) {
  postsConnection(first: $first, after: $after, orderBy: createdAt_ASC) {
    edges { cursor node { id title } }
    pageInfo { hasNextPage endCursor }
  }
}"""


def all_posts(fetch, page_size=10):
    after, pages = None, 0
    while True:
        conn = fetch(QUERY, {"first": page_size, "after": after})["data"]["postsConnection"]
        pages += 1
        yield from (edge["node"] for edge in conn["edges"])
        if not conn["pageInfo"]["hasNextPage"]:
            print("pages fetched:", pages)
            return
        after = conn["pageInfo"]["endCursor"]


rows = list(all_posts(content_api))
print(len(rows), "posts:", rows[0]["id"], "...", rows[-1]["id"])
print(json.dumps(rows[:2]))
