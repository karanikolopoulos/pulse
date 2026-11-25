from pulse.domain.progress import Meter, Progress


def test_progress_reads_like_tqdm():
    progress = Progress(stage="Requesting API", done=640, total=1938, elapsed=19.3)
    assert str(progress) == "Requesting API 640/1938 [00:19<00:39, 33.16it/s]"
    assert progress.fraction == 640 / 1938


def test_a_meter_times_each_stage_from_its_start():
    reports, now = [], [5.0]
    meter = Meter(reports.append, clock=lambda: now[0])

    meter.start("Tokenizing inputs", total=2)
    now[0] = 6.0
    meter.advance("Tokenizing inputs")
    now[0] = 7.0
    meter.start("Requesting API", total=3)
    now[0] = 9.0
    meter.advance("Requesting API", n=3)

    assert [(p.stage, p.done, p.total, p.elapsed) for p in reports] == [
        ("Tokenizing inputs", 0, 2, 0.0),
        ("Tokenizing inputs", 1, 2, 1.0),
        ("Requesting API", 0, 3, 0.0),
        ("Requesting API", 3, 3, 2.0),
    ]


def test_a_meter_with_no_one_to_report_to_does_nothing():
    Meter().advance("never started")
