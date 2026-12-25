import json
import os

import boto3

import experiment

dynamodb = boto3.resource("dynamodb")
users_table = dynamodb.Table(os.environ["USERS_TABLE"])


# called once when the game page loads
def lambda_handler(event, context):
    # parse json
    try:
        body = json.loads(event.get("body") or "{}")
    except json.JSONDecodeError:
        body = None
    if not isinstance(body, dict):
        return {"statusCode": 400,
                "body": json.dumps({"error": "body must be a JSON object"})}
    user_id = str(body.get("user_id") or "").strip()

    if not user_id:
        return {"statusCode": 400,
                "body": json.dumps({"error": "user_id is required"})}

    # see if user_id exists in USERS table
    user = users_table.get_item(Key={"user_id": user_id}).get("Item")

    # if user is new (if can't find user_id)
    if user is None:
        # create user state profile for user
        user = {"user_id": user_id, **experiment.new_state()}
        try:
            # save new user's profile into database
            users_table.put_item(
                Item=user,
                ConditionExpression="attribute_not_exists(user_id)",  # two tabs can't both create
            )
        except users_table.meta.client.exceptions.ConditionalCheckFailedException:
            user = users_table.get_item(Key={"user_id": user_id})["Item"]

    # reply to browser
    state = experiment.from_dynamo(user)
    return {
        "statusCode": 200,
        "body": json.dumps({
            **experiment.public_view(state),
            "images": experiment.all_image_urls(),   # preload these; show images[current_image]
        }),
    }
