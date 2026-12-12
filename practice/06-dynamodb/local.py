from uuid import uuid4
import boto3
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

# 只使用本地模拟服务，标识值不对应任何云账号。
target = "http://127.0.0.1:8426"
db = boto3.resource("dynamodb", region_name="us-east-1", endpoint_url=target,
                    aws_access_key_id="localdemo", aws_secret_access_key="localdemo")
table = db.create_table(
    TableName="practice_"+uuid4().hex[:12],
    KeySchema=[{"AttributeName":"buyer","KeyType":"HASH"},
               {"AttributeName":"day_order","KeyType":"RANGE"}],
    AttributeDefinitions=[
        {"AttributeName":"buyer","AttributeType":"S"},
        {"AttributeName":"day_order","AttributeType":"S"}
    ],
    BillingMode="PAY_PER_REQUEST"
)
table.wait_until_exists()

def create(buyer, order, cents):
    table.put_item(Item={"buyer":buyer,"day_order":order,"cents":cents},
                   ConditionExpression="attribute_not_exists(buyer)")

create("u7","2025-01-10#01",2200)
create("u7","2025-01-10#02",1200)
create("u7","2025-01-11#01",800)
create("u8","2025-01-10#01",300)
try:
    create("u7","2025-01-10#01",1)
    raise AssertionError("duplicate accepted")
except ClientError as e:
    assert e.response["Error"]["Code"] == "ConditionalCheckFailedException"

options = dict(KeyConditionExpression=Key("buyer").eq("u7") &
               Key("day_order").begins_with("2025-01-10#"),
               Limit=1, ConsistentRead=True)
amounts = []
while True:
    page = table.query(**options)
    amounts.extend(int(x["cents"]) for x in page["Items"])
    cursor = page.get("LastEvaluatedKey")
    if not cursor:
        break
    options["ExclusiveStartKey"] = cursor
assert amounts == [2200,1200]
print(table.name, amounts, sum(amounts))
