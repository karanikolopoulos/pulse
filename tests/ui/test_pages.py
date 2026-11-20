def load(at, poll: str) -> None:
    at.selectbox(key="PollForm.selected_task").select(poll).run()


def test_load_and_rank_a_poll(at):
    load(at, "single")
    at.button(key="rank_completions").click().run()

    side_a, side_b = at.session_state["Analysis.rankings"]
    assert list(side_a.index) == ["the Democrat", "Biden"]
    assert not at.exception


def test_form_round_trips_a_saved_poll(at):
    """fill() and draft_poll() map the same fields: saving a just-loaded poll finds nothing to save."""
    load(at, "batch")
    assert at.session_state["PollForm.personas_table"] == "groups"

    at.button(key="save_task").click().run()
    assert [toast.value for toast in at.toast] == ["No changes to save."]


def test_update_a_saved_poll(at, pulse):
    load(at, "single")
    at.text_input(key="PollForm.question").input("Who will you vote for in 2028?").run()
    at.button(key="save_task").click().run()

    poll, _ = pulse.polls.load("single")
    assert poll.question == "Who will you vote for in 2028?"


def test_results_page_shows_a_run(at):
    at.switch_page("app_pages/results.py").run()

    assert len(at.get("vega_lite_chart")) == 1
    assert not at.exception


def test_sample_next_tokens_without_a_persona(at):
    load(at, "single")
    at.text_input(key="PollForm.persona").input("").run()
    at.segmented_control(key="Analysis.view").set_value("Next token").run()
    next(b for b in at.button if b.label == "Sample").click().run()

    assert at.session_state["Explorer.sample_df"] is not None
    assert not at.exception


def test_rank_one_persona_of_a_batch_poll(at):
    load(at, "batch")
    at.toggle(key="Analysis.render_persona").set_value(True).run()
    at.text_input(key="Analysis.persona_value").input("a farmer").run()
    at.button(key="rank_completions").click().run()

    assert at.session_state["Analysis.rankings"] is not None
    assert not at.exception
