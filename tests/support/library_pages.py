"""Pages with the structure of ollama.com, reduced to what the application reads."""


def _model(name: str, description: str, badges: tuple[str, ...], pulls: str) -> str:
    spans = "".join(f"<span class='x'>{badge}</span>" for badge in badges)
    return f"""<li><a href="/library/{name}"><div title="{name}"><h2><span>{name}</span></h2>
      <p>{description}</p></div><div>{spans}</div>
      <p><span>{pulls}</span><span>&nbsp;Pulls</span><span>9</span><span>&nbsp;Tags</span></p></a></li>"""


def _variant(name: str, details: str) -> str:
    return f"""<a href="/library/{name}"><span>{name}</span>
      <span><span>500a1f067a9f</span> • {details} • <span>Text, Image input • 1 year ago</span></span></a>
      <div><a href="/library/{name}">{name}</a><p>repeated</p></div>"""


LIBRARY = "<html><a href='/pricing'>Pricing</a><ul>{}</ul></html>".format(
    "".join(
        (
            _model("tiny", "A small model &amp; fast.", ("tools", "1b", "8x7b"), "1,234"),
            _model("mimo-code", "Writes code.", ("thinking", "e4b"), "122.1M"),
            _model("sky", "Runs far away.", ("vision", "cloud"), "13.6K"),
        )
    )
)
TINY = _variant("tiny:latest", "5.2GB • 40K context window") + _variant("tiny:1b", "523MB")
TINY += '<a href="/library/tiny:7b-cloud"><span>tiny:7b-cloud</span> • 1M context window</a>'
SKY = '<a href="/library/sky:cloud"><span>sky:cloud</span> • 1M context window • Text input</a>'

BY_PATH = {"/library": LIBRARY, "/library/tiny/tags": TINY, "/library/sky/tags": SKY}
