from uuid import uuid4
from pymongo import MongoClient, DESCENDING

def main():
    name = "orders_" + uuid4().hex[:12]
    with MongoClient("mongodb://127.0.0.1:8423/?directConnection=true",
                     serverSelectionTimeoutMS=3500) as client:
        orders = client.order_lab[name]
        orders.create_index([("buyer", 1), ("seq", DESCENDING)])
        orders.insert_many([
            {"_id":"o1","buyer":"u7","seq":1,"state":"pending",
             "lines":[{"sku":"A","qty":2,"cents":1100},{"sku":"B","qty":1,"cents":800}]},
            {"_id":"o2","buyer":"u7","seq":2,"state":"pending",
             "lines":[{"sku":"A","qty":1,"cents":1200}]}
        ])
        latest = list(orders.find({"buyer":"u7"},{"state":1,"seq":1})
                            .sort("seq", DESCENDING).limit(2))
        assert [d["_id"] for d in latest] == ["o2","o1"]
        for expected in [1, 0]:
            result = orders.update_one({"_id":"o1","state":"pending"},
                                        {"$set":{"state":"paid"}})
            assert result.matched_count == expected
        report = list(orders.aggregate([
            {"$match":{"state":"paid"}},
            {"$unwind":"$lines"},
            {"$group":{"_id":"$lines.sku",
                       "total":{"$sum":{"$multiply":["$lines.qty","$lines.cents"]}}}},
            {"$sort":{"_id":1}}
        ]))
        assert report == [{"_id":"A","total":2200},{"_id":"B","total":800}]
        print(name, latest, report)

if __name__ == "__main__":
    main()
