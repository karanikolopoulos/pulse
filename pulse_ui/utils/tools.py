from enum import StrEnum


class Placeholder(StrEnum):
    persona = "You are a citizen of the U.S."
    question = "Who will you vote for in the 2024 U.S. presidential election?"
    answer = "I will vote for"


class Icon(StrEnum):
    polling = ":material/how_to_vote:"
    results = ":material/bar_chart:"
    save = ":material/save:"
    run = ":material/play_arrow:"
    delete = ":material/delete:"
    add = ":material/add:"
    edit = ":material/edit:"
    connect = ":material/power:"
    ping = ":material/network_ping:"
    success = ":material/check_circle:"
    debug = ":material/bug_report:"
    persona = ":material/badge:"
    guest = ":material/person:"
    sign_in = ":material/login:"
    hugging_face = "🤗"
    local = ":material/folder:"
    switch = ":material/swap_horiz:"
    pong = "🏓"
