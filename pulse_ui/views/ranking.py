import pandas as pd

from pandas.io.formats.style import Styler

from pulse_ui.views.style import Color, align


def position_table(rankings: pd.DataFrame) -> Styler:
    """Each completion's tokens by position, coloured by whether they rank inside the model's elbow, and its logprob."""

    def _cell_color(bg: str) -> str:
        color = "color: black"
        text_align = "text-align:center"
        return f"background-color: {bg}; {color}; {text_align}"

    max_len = max(len(r) for r in rankings["ranks"])

    token_data = {f"token {i}": [] for i in range(max_len)}
    style_data = {f"token {i}": [] for i in range(max_len)}

    for _, row in rankings.iterrows():
        tokens = row["token_strings"]
        in_elbow = row["in_elbow"]

        for i in range(max_len):
            col_name = f"token {i}"
            token = tokens[i] if i < len(tokens) else ""
            token_data[col_name].append(token)

            if i < len(in_elbow):
                style_data[col_name].append(_cell_color(Color.IN_ELBOW if in_elbow[i] else Color.OUT_OF_ELBOW))
            else:
                style_data[col_name].append("")

    token_data["logprob"] = rankings["logprob"].round(4).astype(str).tolist()
    style_data["logprob"] = [""] * len(rankings)

    comp_df = pd.DataFrame(token_data)
    style_df = pd.DataFrame(style_data)

    return align(comp_df.style.apply(lambda col: style_df[col.name], axis=0))
