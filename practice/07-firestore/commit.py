import json
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from uuid import uuid4

root = "projects/demo-orders-12/databases/(default)/documents"
endpoint = "http://127.0.0.1:8427/v1/"
prefix = root + "/examples/" + uuid4().hex
book = prefix + "/stock/A"
first, second = prefix + "/orders/o1", prefix + "/orders/o2"

def request(path, body=None):
    raw = None if body is None else json.dumps(body).encode()
    req = Request(endpoint + path, data=raw, headers={"Content-Type":"application/json"})
    with urlopen(req, timeout=8) as resp:
        return json.load(resp)

def stock(n):
    return {"name":book, "fields":{"left":{"integerValue":str(n)}}}

def commit(writes):
    return request(root + ":commit", {"writes":writes})

def make_order(path, version):
    return [
        {"update":stock(0),"currentDocument":{"updateTime":version}},
        {"update":{"name":path,"fields":{"sku":{"stringValue":"A"}}},
         "currentDocument":{"exists":False}}
    ]

commit([{"update":stock(1),"currentDocument":{"exists":False}}])
old = request(book)["updateTime"]
commit(make_order(first, old))
try:
    commit(make_order(second, old))
    raise AssertionError("stale version unexpectedly accepted")
except HTTPError as error:
    info = json.load(error)
    assert info["error"]["status"] in ("FAILED_PRECONDITION","ABORTED"), info
    print("conflict", info["error"]["status"])
assert request(book)["fields"]["left"]["integerValue"] == "0"
assert request(first)["fields"]["sku"]["stringValue"] == "A"
try:
    request(second)
    raise AssertionError("partial write")
except HTTPError as error:
    assert error.code == 404
print("stock=0, first order present, second order missing")
