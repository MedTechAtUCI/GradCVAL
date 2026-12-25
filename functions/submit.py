import json
import os
from datetime import datetime, timezone

import boto3

import experiment

dynamodb = boto3.resource("dynamodb")
users_table = dynamodb.Table(os.environ["USERS_TABLE"])
records_table = dynamodb.Table(os.environ["RECORDS_TABLE"])      # one row per trial

# Fields to update/save every response
STATE_FIELDS = ("trial_number", "active", "remaining", "learned", "windows",
                "image_numbers", "current_image", "current_is_review", "done")


def error(status, message):
    return {"statusCode": status, "body": json.dumps({"error": message})}


# called on every drag n' drop
def lambda_handler(event, context):
    # parse json
    try:
        body = json.loads(event.get("body") or "{}")
    except json.JSONDecodeError:
        body = None
    if not isinstance(body, dict):
        return error(400, "body must be a JSON object")
    user_id = str(body.get("user_id") or "").strip()            # same cleanup as start.py
    question_id = body.get("question_id")
    selected_bin = body.get("selected_bin")
    reaction_time_ms = body.get("reaction_time_ms")

    if not user_id or not question_id or selected_bin in (None, ""):
        return error(400, "user_id, question_id and selected_bin are required")
    try:
        selected_bin = int(selected_bin)                         # button 0-3
    except (TypeError, ValueError):
        selected_bin = -1

    # check if selected option is valid (buttons 0-3)
    if not 0 <= selected_bin < experiment.NUM_BUTTONS:
        return error(400, f"selected_bin must be 0-{experiment.NUM_BUTTONS - 1}")

    # check reaction time now, before anything is saved
    if reaction_time_ms is not None:
        try:
            reaction_time_ms = int(reaction_time_ms)
        except (TypeError, ValueError):
            return error(400, "reaction_time_ms must be a number")

    # find user_id in USERS table
    user = users_table.get_item(Key={"user_id": user_id}).get("Item")
    if user is None:                                             # start.py must run first
        return error(404, "unknown user")

    # get state after doing some Decimal to int conversions
    state = experiment.from_dynamo(user)

    if state["done"]:
        return error(409, "experiment already finished")
    if question_id != state["current_image"]:                   # only the image on screen can be answered
        return error(409, "question_id is not the current image")

    # fetch answer key, see if bin was correctly chosen
    correct_bin = experiment.ANSWER_KEY[question_id]             # the right button
    is_correct = selected_bin == correct_bin

    trial_number = state["trial_number"] # prev trial number          
    is_review = bool(state["current_is_review"]) # is this an already learned image?
    image_number = state["image_numbers"][question_id]

    # log response and also see if response was correct and learned
    became_learned = experiment.record_response(state, question_id, is_correct)


    # save updated progress to database
    try:
        users_table.update_item(
            Key={"user_id": user_id},
            UpdateExpression="SET " + ", ".join(f"#{f} = :{f}" for f in STATE_FIELDS),
            ConditionExpression="#trial_number = :expected",
            ExpressionAttributeNames={f"#{f}": f for f in STATE_FIELDS},
            ExpressionAttributeValues={
                **{f":{f}": state[f] for f in STATE_FIELDS},
                ":expected": trial_number,
            },
        )
    except users_table.meta.client.exceptions.ConditionalCheckFailedException:
        return error(409, "this trial was already answered")



    # building row for records table entry
    record = {
        "user_id": user_id,                                      # partition key
        "timestamp": datetime.now(timezone.utc).isoformat(),     # sort key
        "trial_number": trial_number + 1,                        # logicalTrial: 1-200
        "image": question_id,                                    # stimulus
        "image_number": image_number,                            # imageNumber: order first shown
        "response": selected_bin,                                # button chosen, 0-3
        "correct_answer": correct_bin,                           # truth
        "correct": is_correct,
        "trial_type": "learned" if is_review else "unlearned",   # trialType
        "became_learned": became_learned,
    }
    if reaction_time_ms is not None:
        record["reaction_time_ms"] = reaction_time_ms
    records_table.put_item(Item=record)

    return {
        "statusCode": 200,
        "body": json.dumps({"correct": is_correct, **experiment.public_view(state)}),
    }
