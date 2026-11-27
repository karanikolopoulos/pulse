from pulse.domain.poll import PulseConfig
from pulse.domain.templates import fill_persona
from pulse.adapters.vllm.completions import merge_system_message


def test_merge_system_message_does_not_modify_input():
    chat = PulseConfig(persona="You are a voter.", question="Who?", answer="I will vote for").chat
    original = [dict(message) for message in chat]

    merged = merge_system_message(chat)

    assert chat == original
    assert [message["role"] for message in merged] == ["user", "assistant"]


def test_chat_without_a_persona_has_no_system_message():
    chat = PulseConfig(question="Who?", answer="I will vote for").chat
    assert [message["role"] for message in chat] == ["user", "assistant"]


def test_fill_persona_from_a_table_row():
    assert fill_persona("You are {{ persona }}.", {"persona": "a farmer", "group": "Rural"}) == "You are a farmer."


def test_with_persona():
    poll = PulseConfig(persona="You are {{ persona }}.", question="Who?", answer="I will vote for")
    assert poll.with_persona(render=False, value="a farmer").persona is None
    assert poll.with_persona(render=True, value="a farmer").persona == "You are a farmer."
