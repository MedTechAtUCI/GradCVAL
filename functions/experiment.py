"""
A user's state (saved on their row in the users table) looks like:
    {
        "trial_number": 0, # trials answered so far
        "active": ["a.jpg", ...], # unlearned images in rotation (max 3)
        "remaining": ["d.jpg", ...], # queue of unlearned images that refill `active`
        "learned": ["x.jpg", ...], # images that were learned
        "windows": {"a.jpg": [True, False, ...]},  # last 6 results per image
        "image_numbers": {"a.jpg": 1, ...},  # order each image was first shown
        "current_image": "a.jpg", # image the user is currently looking at
        "current_is_review": False, # Is current image from `learned`?
        "done": False,
    }
"""

import os
import random

import boto3
from botocore.config import Config

# Rules configuration
ACTIVE_SIZE = 3 # unlearned images in rotation at once
WINDOW_SIZE = 6 # sliding window length per image
LEARNED_THRESHOLD = 5 # correct answers in the window needed to count as learned
REVIEW_CHANCE = 0.2 # 20% of trials show a learned image
MAX_TRIALS = 200 # number of trials allowed
NUM_BUTTONS = 4 # number of answer choices (will be 4 animals)

# Answer key copied from imageNames in gradCVAL.html
ANSWER_KEY = {
    "kal_s_300_0.jpg": 0,   "kal_s_300_1.jpg": 1,   "kal_s_300_4.jpg": 2,   "kal_s_300_6.jpg": 3,
    "kal_s_300_8.jpg": 0,   "kal_s_300_10.jpg": 1,  "kal_s_300_12.jpg": 2,  "kal_s_300_13.jpg": 3,
    "kal_s_300_14.jpg": 1,  "kal_s_300_15.jpg": 2,  "kal_s_300_24.jpg": 3,  "kal_s_300_26.jpg": 0,
    "kal_s_300_29.jpg": 1,  "kal_s_300_31.jpg": 2,  "kal_s_300_33.jpg": 3,  "kal_s_300_35.jpg": 0,
    "kal_s_300_36.jpg": 1,  "kal_s_300_40.jpg": 2,  "kal_s_300_41.jpg": 3,  "kal_s_300_46.jpg": 0,
    "kal_s_300_47.jpg": 1,  "kal_s_300_51.jpg": 2,  "kal_s_300_55.jpg": 3,  "kal_s_300_57.jpg": 0,
    "kal_s_300_60.jpg": 1,  "kal_s_300_63.jpg": 2,  "kal_s_300_66.jpg": 3,  "kal_s_300_68.jpg": 0,
    "kal_s_300_69.jpg": 1,  "kal_s_300_71.jpg": 2,  "kal_s_300_77.jpg": 3,  "kal_s_300_80.jpg": 0,
    "kal_s_300_82.jpg": 1,  "kal_s_300_84.jpg": 2,  "kal_s_300_87.jpg": 3,  "kal_s_300_90.jpg": 0,
    "kal_s_300_91.jpg": 1,  "kal_s_300_95.jpg": 2,  "kal_s_300_96.jpg": 3,  "kal_s_300_99.jpg": 0,
    "kal_s_300_102.jpg": 1, "kal_s_300_104.jpg": 2, "kal_s_300_108.jpg": 3, "kal_s_300_110.jpg": 0,
    "kal_s_300_114.jpg": 1, "kal_s_300_117.jpg": 2, "kal_s_300_119.jpg": 3,
}


# Sets up game for new player
def new_state():

    names = list(ANSWER_KEY)
    random.shuffle(names)

    # Default state
    state = {
        "trial_number": 0,
        "active": names[:ACTIVE_SIZE], # First 3 in rotation
        "remaining": names[ACTIVE_SIZE:], # Rest in 'unlearned' pile
        "learned": [],
        "windows": {}, # Sliding windowww
        "image_numbers": {},
        "current_image": None,
        "current_is_review": False,
        "done": False,
    }
    _pick_next(state)
    return state

# Returns (image_name, is_review)
def select_image(active, learned):

    # Return random learned image (20% chance)
    if learned and (not active or random.random() < REVIEW_CHANCE):
        return random.choice(learned), True
    # else, return 1 unlearned image from the 3 in rotation (80% chance)
    if active:
        return random.choice(active), False
    return None, False


def record_response(state, image, correct):

    # Find image's window array, if not then create a blank one
    window = state["windows"].get(image, [])
    # Logs response correctness into window
    window = window + [bool(correct)]
    # Keeps window size at 6 (removes oldest if exceeds)
    window = window[-WINDOW_SIZE:]

    state["windows"][image] = window

    image_learned = False
    if image in state["active"] and sum(window) >= LEARNED_THRESHOLD:
        state["active"].remove(image)
        state["learned"].append(image)
        if state["remaining"]:
            # Add new image to learn in the 3-image rotation
            state["active"].append(state["remaining"].pop(0))
        image_learned = True

    state["trial_number"] += 1
    _pick_next(state)

    # Returns if the image was successfully learned or not
    return image_learned


# Gets the next trial for the user to answer
def _pick_next(state):
    # Game ends after MAX_TRIALS, or if every image was learned
    if state["trial_number"] >= MAX_TRIALS or not state["active"]:
        state["done"] = True
        state["current_image"] = None
        state["current_is_review"] = False

        return

    # else assign a new image
    image, is_review = select_image(state["active"], state["learned"])

    state["current_image"] = image
    state["current_is_review"] = is_review
    # assign image_number to image ("this is the xth image user has seen")
    if image not in state["image_numbers"]:
        state["image_numbers"][image] = len(state["image_numbers"]) + 1

# Convert DynamoDB value (Decimal) into Python (int)
def from_dynamo(item):
    state = dict(item)
    state["trial_number"] = int(state["trial_number"])
    state["image_numbers"] = {k: int(v) for k, v in state.get("image_numbers", {}).items()}
    return state


# ---- S3 stuff------

IMAGES_BUCKET = os.environ.get("IMAGES_BUCKET")
IMAGES_BUCKET_REGION = os.environ.get("IMAGES_BUCKET_REGION")
URL_EXPIRES_SECONDS = 3 * 3600 # 3 hours

_s3 = None

# Connect to s3
def _s3_client():
    global _s3
    if _s3 is None:
        _s3 = boto3.client(
            "s3",
            region_name=IMAGES_BUCKET_REGION,
            endpoint_url=f"https://s3.{IMAGES_BUCKET_REGION}.amazonaws.com",
            config=Config(signature_version="s3v4", s3={"addressing_style": "virtual"}),
        )
    return _s3 # return connection

# Generate temporary link for an image
def image_url(name):
    return _s3_client().generate_presigned_url(
        "get_object",
        Params={"Bucket": IMAGES_BUCKET, "Key": name},
        ExpiresIn=URL_EXPIRES_SECONDS,
    )

# Generate temporary link to access all images at once
def all_image_urls():
    return {name: image_url(name) for name in ANSWER_KEY}

# What the browser is shown
def public_view(state):
    return {
        "trial_number": state["trial_number"],
        "done": state["done"],
        "current_image": state["current_image"],   # filename, or None when done
    }
